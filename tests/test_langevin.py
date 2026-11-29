# FROZEN (tranche R3) — do not modify; hashes in tests/FROZEN-R3.sha256 (see tests/FROZEN.md).
# API under test (consonance.refine):
#   numerical_gradient(f, x, h) -> ndarray                       central differences
#   project_to_level_set(c_fn, x0, target, *, free=None, bounds=None, min_separation=0.0, max_iter=50,
#                        tol=1e-3, max_step=50.0, grad_h=1.0) -> RefineResult(x, value, converged, n_iter)
#   mala(c_fn, x0, target, sigma, *, n_steps, h, rng, free=None, bounds=None, min_separation=0.0, grad_h=1.0)
#        -> MalaResult(samples (n_steps, n), accept_rate)  Metropolis-adjusted Langevin for pi(x) ∝ exp(-(C(x)-target)^2/(2 sigma^2))
import numpy as np
import pytest
from consonance.refine import mala, numerical_gradient, project_to_level_set


def test_numerical_gradient_exact_on_quadratic():
    f = lambda x: 3 * x[0] ** 2 + 2 * x[0] * x[1] - x[1] ** 2
    x = np.array([1.5, -2.0])
    assert np.allclose(numerical_gradient(f, x, 0.5), [6 * 1.5 + 2 * -2.0, 2 * 1.5 - 2 * -2.0], atol=1e-9)


LINEAR = lambda x: 0.01 * x[0] + 0.02 * x[1]            # level sets are lines; C = 1.0 on 0.01x0 + 0.02x1 = 1


def test_projection_reaches_level_set_of_linear_function():
    r = project_to_level_set(LINEAR, np.array([10.0, 10.0]), 1.0, max_step=1e6)
    assert r.converged and abs(LINEAR(r.x) - 1.0) < 1e-3


def test_projection_is_the_minimum_norm_move_for_linear_c():
    x0 = np.array([10.0, 10.0])
    r = project_to_level_set(LINEAR, x0, 1.0, max_step=1e6)
    g = np.array([0.01, 0.02])
    expected = x0 - (LINEAR(x0) - 1.0) * g / (g @ g)
    assert np.allclose(r.x, expected, atol=1e-2)


def test_free_mask_leaves_other_coordinates_exactly_unchanged():
    x0 = np.array([10.0, 10.0])
    r = project_to_level_set(LINEAR, x0, 1.0, free=[1], max_step=1e6)
    assert r.x[0] == x0[0] and abs(LINEAR(r.x) - 1.0) < 1e-3


def test_bounds_are_respected_even_if_target_is_unreachable_inside_them():
    r = project_to_level_set(LINEAR, np.array([0.0, 0.0]), 1.0, bounds=(-5.0, 5.0), max_step=1e6)
    assert np.all(r.x >= -5.0) and np.all(r.x <= 5.0)
    assert r.converged is False


def test_min_separation_is_never_violated():
    c = lambda x: 0.01 * (x[1] - x[0])                  # C = 1 at separation 100; target 0.2 would need separation 20
    r = project_to_level_set(c, np.array([0.0, 100.0]), 0.2, min_separation=40.0, max_step=1e6)
    assert abs(r.x[0] - r.x[1]) >= 40.0 - 1e-9
    assert r.converged is False


def test_projection_is_deterministic():
    a = project_to_level_set(LINEAR, np.array([3.0, 4.0]), 1.0, max_step=1e6)
    b = project_to_level_set(LINEAR, np.array([3.0, 4.0]), 1.0, max_step=1e6)
    assert np.array_equal(a.x, b.x)


# --- MALA: exact target, checked on a case with a known answer ---------------------------------------------------
def test_mala_samples_the_gaussian_it_is_supposed_to():
    # C(x) = x, target 3, sigma 0.5  =>  pi = N(3, 0.5^2)
    res = mala(lambda x: float(x[0]), np.array([0.0]), 3.0, 0.5, n_steps=20000, h=0.6, rng=np.random.default_rng(11))
    s = res.samples[2000:, 0]
    assert abs(s.mean() - 3.0) < 0.06
    assert abs(s.std() - 0.5) < 0.06
    assert 0.3 < res.accept_rate < 0.99


def test_mala_hits_the_level_set_band_for_a_two_dimensional_c():
    c = lambda x: 0.01 * x[0] + 0.02 * x[1]
    res = mala(c, np.array([0.0, 0.0]), 1.0, 0.05, n_steps=4000, h=3.0, rng=np.random.default_rng(5))
    vals = np.array([c(x) for x in res.samples[1000:]])
    assert abs(vals.mean() - 1.0) < 0.02 and abs(vals.std() - 0.05) < 0.02


def test_mala_is_seeded_and_respects_free_mask_and_bounds():
    kw = dict(n_steps=200, h=5.0, free=[1], bounds=(-30.0, 30.0))
    a = mala(LINEAR, np.array([7.0, 0.0]), 0.5, 0.05, rng=np.random.default_rng(1), **kw)
    b = mala(LINEAR, np.array([7.0, 0.0]), 0.5, 0.05, rng=np.random.default_rng(1), **kw)
    assert np.array_equal(a.samples, b.samples)
    assert np.all(a.samples[:, 0] == 7.0) and np.all(np.abs(a.samples[:, 1]) <= 30.0)


@pytest.mark.parametrize("kw", [dict(sigma=0.0), dict(sigma=-1.0), dict(h=0.0)])
def test_mala_rejects_bad_parameters(kw):
    args = dict(sigma=0.5, h=1.0)
    args.update(kw)
    with pytest.raises(ValueError):
        mala(LINEAR, np.array([0.0, 0.0]), 1.0, args["sigma"], n_steps=3, h=args["h"], rng=np.random.default_rng(0))


# --- real model through the generator (thresholds set after probes; with familiarity_mode='off' the sampler and refinement
# --- score the same quantity, so projection lowers the realised error; the bounds below leave wide margins) -------------------------------------------------
import warnings
from consonance.checkpoint import Checkpoint
from consonance.generator import ToneStreamGenerator


def _gen(refine, **kw):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return ToneStreamGenerator(pitch_mode="free", resolution_cents=20.0, window=3, voice_leading_weight=1.0,
                                   refine=refine, familiarity_mode="off", **kw)


def _smooth_err(g, notes, start=(0.0, 700.0), target=1.2):
    state, errs = list(start), []
    for n in notes:
        state = (state + [n])[-3:]
        errs.append(abs(g._smooth(state) - target))
    return float(np.mean(errs))


def test_projection_cuts_the_smooth_score_error_and_moves_notes_off_the_grid():
    base_e, proj_e, off = [], [], []
    for seed in (1, 2):
        gb, gp = _gen("none"), _gen("project")
        rb, _ = gb.generate(target=1.2, n_steps=14, seed=seed, start=(0.0, 700.0))
        rp, _ = gp.generate(target=1.2, n_steps=14, seed=seed, start=(0.0, 700.0))
        base_e.append(_smooth_err(gb, rb.notes))
        proj_e.append(_smooth_err(gp, rp.notes))
        off += [abs(n / 20 - round(n / 20)) * 20 for n in rp.notes]
    assert np.mean(proj_e) < 0.5 * np.mean(base_e)
    assert max(off) > 0.5                                    # at least some notes are genuinely off the 20-cent grid


def test_refined_notes_respect_bounds_and_min_separation_to_held_notes():
    g = _gen("project", min_separation_cents=30.0)
    res, _ = g.generate(target=1.2, n_steps=14, seed=2, start=(0.0, 700.0))
    seq = [0.0, 700.0] + res.notes
    for i in range(2, len(seq)):
        held, c = seq[max(0, i - 2):i], seq[i]                     # window 3: two held notes sound with the new one
        assert g.low_cents <= c <= g.high_cents
        assert all(abs(c - h) >= 30.0 - 1e-9 for h in held)


def test_refine_note_returns_a_float_that_stays_in_the_neighbourhood():
    g = _gen("project")
    c = g.refine_note([0.0, 700.0], 400.0, 1.2)
    assert isinstance(c, float) and abs(c - 400.0) <= 400.0


def test_refinement_is_refused_in_standard_mode():
    with pytest.raises(ValueError):
        ToneStreamGenerator(pitch_mode="standard", refine="project", familiarity_mode="off", warn_validity=False)


def test_unknown_refine_method_is_refused():
    with pytest.raises(ValueError):
        ToneStreamGenerator(pitch_mode="free", resolution_cents=50.0, refine="newton", familiarity_mode="off",
                            warn_validity=False)


def test_mala_refined_stream_resumes_bit_identically(tmp_path):
    full, _ = _gen("mala").generate(target=1.2, n_steps=8, seed=4, start=(0.0, 700.0))
    ck = Checkpoint(str(tmp_path / "s.json"))
    part, _ = _gen("mala").generate(target=1.2, n_steps=8, seed=4, start=(0.0, 700.0), checkpoint=ck,
                                    checkpoint_every=2, max_steps_this_run=3)
    assert part.complete is False
    done, _ = _gen("mala").generate(target=1.2, n_steps=8, seed=4, start=(0.0, 700.0),
                                    checkpoint=Checkpoint(str(tmp_path / "s.json")), checkpoint_every=2)
    assert done.notes == full.notes


def test_checkpoint_from_a_different_refinement_setting_is_refused(tmp_path):
    ck = Checkpoint(str(tmp_path / "s.json"))
    _gen("project").generate(target=1.2, n_steps=6, seed=4, start=(0.0, 700.0), checkpoint=ck, max_steps_this_run=2)
    with pytest.raises(ValueError):
        _gen("none").generate(target=1.2, n_steps=6, seed=4, start=(0.0, 700.0),
                              checkpoint=Checkpoint(str(tmp_path / "s.json")))


def test_off_mode_makes_score_equal_to_smooth_score_and_candidates_agree():
    from consonance.composite import CompositeModel
    from consonance.timbre import harmonic_timbre
    m = CompositeModel(harmonic_timbre(11, 1.0), familiarity_mode="off")
    hz = lambda c: 220.0 * 2.0 ** (np.asarray(c, float) / 1200.0)
    chord = hz([0.0, 400.0, 700.0])                                   # exactly 12-TET: 'drop' would add the corpus term
    assert m.score(chord) == pytest.approx(m.score_smooth(chord), abs=1e-12)
    cands = hz([100.0, 387.0, 950.0])
    vec = m.score_with_candidates(hz([0.0, 700.0]), cands)
    assert np.allclose(vec, [m.score(np.append(hz([0.0, 700.0]), c)) for c in cands], atol=1e-9)
    assert m.score(chord) != CompositeModel(harmonic_timbre(11, 1.0)).score(chord)


def test_refinement_requires_familiarity_off():
    with pytest.raises(ValueError, match="familiarity_mode='off'"):
        ToneStreamGenerator(pitch_mode="free", resolution_cents=50.0, refine="project", warn_validity=False)
