# FROZEN (tranche R6) — do not modify.
# Regression and documentation tests written in response to the independent Opus review (reviews/OPUS_REVIEW.md).
import os

import numpy as np
import pytest

from consonance.checkpoint import Checkpoint
from consonance.composite import CompositeModel
from consonance.generator import ToneStreamGenerator
from consonance.sampler import generate_stream, sample_next
from consonance.timbre import harmonic_timbre

GRID = np.arange(0, 1201, dtype=float)


def hz(c):
    return 220.0 * 2.0 ** (np.asarray(c, dtype=float) / 1200.0)


def _lin(c):
    return np.asarray(c, dtype=float) / 100.0


# ---- review finding 5: the sampler distribution test was too loose to see a 15% sigma error ------------------------
@pytest.mark.parametrize("seed", [1, 2, 3])
def test_sampler_matches_the_analytic_gaussian_tightly(seed):
    r = np.random.default_rng(seed)
    x = np.array([sample_next(_lin, GRID, 5.0, 0.1, r).cents for _ in range(3000)])
    # theory: mean 500, std 10; standard errors 0.18 and 0.13 cents
    assert abs(x.mean() - 500.0) < 1.0
    assert 9.4 < x.std() < 10.6


# ---- review finding 1: a checkpoint must identify the model, not only the sampling parameters -----------------------
def _energy_for_state(state):
    s = float(sum(state))
    return lambda c: np.asarray(c, dtype=float) / 100.0 + 0.01 * s


def test_checkpoint_refuses_a_different_energy_tag(tmp_path):
    cp = Checkpoint(str(tmp_path / "s.json"))
    kw = dict(candidates_cents=GRID, n_steps=6, target=5.0, sigma=0.1, rng_seed=1, checkpoint=cp, checkpoint_every=1)
    generate_stream(_energy_for_state, max_steps_this_run=3, energy_tag="model-A", **kw)
    with pytest.raises(ValueError):
        generate_stream(_energy_for_state, energy_tag="model-B", **kw)


def test_checkpoint_refuses_a_reordered_candidate_set_with_the_same_sum(tmp_path):
    cp = Checkpoint(str(tmp_path / "s.json"))
    kw = dict(n_steps=6, target=5.0, sigma=0.1, rng_seed=1, checkpoint=cp, checkpoint_every=1)
    generate_stream(_energy_for_state, candidates_cents=GRID, max_steps_this_run=3, **kw)
    with pytest.raises(ValueError):
        generate_stream(_energy_for_state, candidates_cents=GRID[::-1].copy(), **kw)


def _gen(**kw):
    base = dict(pitch_mode="standard", window=3, novelty_weight=0.0, warn_validity=False, low_cents=0.0, high_cents=1200.0)
    base.update(kw)
    return ToneStreamGenerator(**base)


@pytest.mark.parametrize("change", [dict(ref_hz=330.0), dict(timbre=harmonic_timbre(5, 2.0)),
                                    dict(familiarity_mode="off")])
def test_generator_resume_with_a_different_model_is_refused(tmp_path, change):
    path = str(tmp_path / "g.json")
    _gen().generate(2.0, n_steps=6, seed=3, checkpoint=Checkpoint(path), checkpoint_every=1, max_steps_this_run=3)
    with pytest.raises(ValueError):
        _gen(**change).generate(2.0, n_steps=6, seed=3, checkpoint=Checkpoint(path), checkpoint_every=1)


def test_generator_resume_with_the_same_model_still_works(tmp_path):
    path = str(tmp_path / "g.json")
    full = _gen().generate(2.0, n_steps=6, seed=3)[0].notes
    _gen().generate(2.0, n_steps=6, seed=3, checkpoint=Checkpoint(path), checkpoint_every=1, max_steps_this_run=3)
    out = _gen().generate(2.0, n_steps=6, seed=3, checkpoint=Checkpoint(path), checkpoint_every=1)[0].notes
    assert out == full


# ---- review finding 11: resume must rebuild window, novelty and start state, not only the RNG ----------------------
def test_state_dependent_stream_resumes_identically_with_window_novelty_and_start(tmp_path):
    kw = dict(candidates_cents=GRID, n_steps=10, target=5.0, sigma=0.3, rng_seed=7, start=(0.0, 50.0), window=3,
              novelty_weight=1.0, novelty_memory=4, min_separation_cents=20.0, checkpoint_every=2)
    full = generate_stream(_energy_for_state, **kw).notes
    cp = Checkpoint(str(tmp_path / "s.json"))
    part = generate_stream(_energy_for_state, checkpoint=cp, max_steps_this_run=5, **kw)
    assert not part.complete
    assert generate_stream(_energy_for_state, checkpoint=cp, **kw).notes == full


# ---- review finding 12: a NaN or +inf prior must not silently pick the last candidate -----------------------------
@pytest.mark.parametrize("bad", [np.nan, np.inf])
def test_non_finite_log_prior_is_rejected(bad):
    lp = np.zeros(GRID.size)
    lp[10] = bad
    with pytest.raises(ValueError):
        sample_next(_lin, GRID, 5.0, 0.1, np.random.default_rng(0), log_prior=lp)


def test_minus_infinity_log_prior_excludes_a_candidate():
    lp = np.zeros(GRID.size)
    lp[500] = -np.inf
    r = np.random.default_rng(0)
    xs = {sample_next(_lin, GRID, 5.0, 0.1, r, log_prior=lp).cents for _ in range(400)}
    assert 500.0 not in xs


# ---- review finding 6: refinement with start notes closer than min_separation must fail up front ------------------
@pytest.mark.parametrize("mode", ["project", "mala"])
def test_refinement_rejects_start_notes_closer_than_min_separation(mode):
    g = ToneStreamGenerator(pitch_mode="free", familiarity_mode="off", refine=mode, resolution_cents=20.0,
                            low_cents=0.0, high_cents=800.0, min_separation_cents=30.0, warn_validity=False)
    with pytest.raises(ValueError):
        g.generate(1.5, n_steps=2, seed=0, start=(0.0, 10.0))


# ---- review finding 13: checkpoint file handling ----------------------------------------------------------------
def test_checkpoint_does_not_follow_a_planted_symlink_at_the_old_tmp_name(tmp_path):
    victim = tmp_path / "victim.txt"
    victim.write_text("precious")
    path = tmp_path / "s.json"
    os.symlink(victim, str(path) + ".tmp")
    Checkpoint(str(path)).save({"step": 1})
    assert victim.read_text() == "precious"
    assert Checkpoint(str(path)).load()["step"] == 1


def test_a_current_file_with_an_unsupported_schema_does_not_replace_the_good_backup(tmp_path):
    path = tmp_path / "s.json"
    cp = Checkpoint(str(path))
    cp.save({"step": 1})
    cp.save({"step": 2})                      # now path holds step 2 and .bak holds step 1
    path.write_text('{"schema_version": 99, "step": 3}')
    cp.save({"step": 4})
    assert Checkpoint._read(str(path) + ".bak")["step"] == 1


# ---- review findings 2 and 3: documented discontinuities --------------------------------------------------------
def test_score_smooth_is_continuous_away_from_coincident_pitch_classes():
    m = CompositeModel(harmonic_timbre(11, 1.0), familiarity_mode="off")
    a = m.score_smooth(hz([0, 700, 1300.0]))
    b = m.score_smooth(hz([0, 700, 1300.01]))
    assert abs(a - b) < 0.01


def test_score_smooth_has_a_documented_jump_when_two_notes_share_a_pitch_class():
    """Known limitation (D-915): exact octave duplicates are merged in the harmonicity term, which is a jump of
    about 0.05 for a 1e-5-cent displacement. If this test starts to fail the model was made continuous: update the docs."""
    m = CompositeModel(harmonic_timbre(11, 1.0), familiarity_mode="off")
    a = m.score_smooth(hz([0, 700, 1200.0]))
    b = m.score_smooth(hz([0, 700, 1200.00001]))
    assert 0.02 < abs(a - b) < 0.1


def test_familiarity_step_size_and_the_tolerance_parameter():
    """Known limitation (D-915): with the default 20-cent detection tolerance a 0.2-cent change can move the score by
    about 0.8. A 1-cent tolerance removes the jump at 20 cents."""
    t = harmonic_timbre(11, 1.0)
    inside, outside = hz([0, 100, 200, 319.9]), hz([0, 100, 200, 320.1])
    m = CompositeModel(t)
    assert abs(m.score(inside) - m.score(outside)) > 0.5
    tight = CompositeModel(t, familiarity_tolerance_cents=1.0)
    assert abs(tight.score(inside) - tight.score(outside)) < 0.05
    assert tight.score(hz([0, 100, 200, 300.0])) == pytest.approx(m.score(hz([0, 100, 200, 300.0])))
