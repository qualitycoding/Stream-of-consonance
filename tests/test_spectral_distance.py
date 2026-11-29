# FROZEN (tranche R5) — do not modify; hashes in tests/FROZEN-R5.sha256 (see tests/FROZEN.md).
# API under test:
#   consonance.spectral.spectral_distance(a_cents, b_cents, timbre) -> float in [0, 1]   (1 - cosine similarity of the
#       smoothed pitch-class spectra of the two note sets; octave doublings count once)
#   consonance.spectral.spectral_distance_with_candidates(prev_cents, held_cents, cand_cents, timbre) -> ndarray
#       distance from the sonority `prev` to the sonority held ∪ {candidate}, for each candidate
#   generate_stream(..., prior_fn=None, prior_tag=None): prior_fn(state_tuple, history_tuple, cands) -> log-prior array
#   ToneStreamGenerator(..., spectral_weight=0.0): log-prior -spectral_weight * distance(previous sonority, new sonority)
import warnings
import numpy as np
import pytest
from consonance.checkpoint import Checkpoint
from consonance.sampler import generate_stream
from consonance.spectral import spectral_distance, spectral_distance_with_candidates
from consonance.timbre import harmonic_timbre

T = harmonic_timbre(11, 1.0)


def test_identical_sets_have_zero_distance_and_octave_doubling_is_ignored():
    assert spectral_distance([0, 400, 700], [0, 400, 700], T) == pytest.approx(0.0, abs=1e-12)
    assert spectral_distance([0, 400, 700], [1200, 400, 700 - 1200, 400 + 2400], T) == pytest.approx(0.0, abs=1e-12)


def test_distance_is_symmetric_and_bounded():
    a, b = [0, 400, 700], [100, 500, 900, 1000]
    d = spectral_distance(a, b, T)
    assert d == pytest.approx(spectral_distance(b, a, T), abs=1e-12)
    assert 0.0 < d <= 1.0


def test_transposing_both_sets_by_whole_cents_changes_nothing():
    a, b = [0, 400, 700], [0, 300, 700]
    assert spectral_distance([x + 250 for x in a], [x + 250 for x in b], T) == pytest.approx(spectral_distance(a, b, T), abs=1e-9)


def test_small_change_is_nearer_than_large_change():
    base = [0, 400, 700]
    one_note_by_semitone = spectral_distance(base, [0, 400, 800], T)
    all_notes_by_tritone = spectral_distance(base, [600, 1000, 1300], T)
    assert one_note_by_semitone < all_notes_by_tritone


def test_candidate_path_agrees_with_scalar_path():
    prev, held = [0.0, 400.0, 700.0], [0.0, 400.0]
    cands = np.array([700.0, 1900.0, 386.0, 150.0])
    vec = spectral_distance_with_candidates(prev, held, cands, T)
    assert np.allclose(vec, [spectral_distance(prev, held + [c], T) for c in cands], atol=1e-12)
    assert vec[0] == pytest.approx(0.0, abs=1e-12) and vec[1] == pytest.approx(0.0, abs=1e-12)   # same pitch-class set


# --- generic prior hook in the sampler ---------------------------------------------------------------------------
GRID = np.arange(0, 1201, 5, dtype=float)
FLAT = lambda state: (lambda c: np.full(np.asarray(c).shape, 5.0))
PULL_TO_ZERO = lambda state, history, cands: -np.abs(np.asarray(cands, float)) / 100.0


def test_prior_fn_shapes_the_stream_and_needs_a_tag():
    free = generate_stream(FLAT, GRID, n_steps=60, target=5.0, sigma=0.1, rng_seed=3, start=(600.0,)).notes
    pulled = generate_stream(FLAT, GRID, n_steps=60, target=5.0, sigma=0.1, rng_seed=3, start=(600.0,),
                             prior_fn=PULL_TO_ZERO, prior_tag="zero").notes
    assert np.mean(pulled) < 0.5 * np.mean(free)
    with pytest.raises(ValueError):
        generate_stream(FLAT, GRID, n_steps=3, target=5.0, sigma=0.1, rng_seed=3, prior_fn=PULL_TO_ZERO)


def test_prior_fn_receives_trimmed_state_and_full_history():
    seen = []
    def spy(state, history, cands):
        seen.append((tuple(state), tuple(history)))
        return np.zeros(len(cands))
    res = generate_stream(FLAT, GRID, n_steps=5, target=5.0, sigma=0.1, rng_seed=3, start=(10.0, 20.0), window=3,
                          prior_fn=spy, prior_tag="spy")
    assert seen[0] == ((10.0, 20.0), (10.0, 20.0))
    assert seen[3][1] == (10.0, 20.0, *res.notes[:3]) and len(seen[3][0]) == 2


def test_prior_fn_stream_resumes_bit_identically_and_checkpoint_is_tagged(tmp_path):
    kw = dict(prior_fn=PULL_TO_ZERO, prior_tag="zero")
    full = generate_stream(FLAT, GRID, n_steps=20, target=5.0, sigma=0.1, rng_seed=3, start=(600.0,), **kw).notes
    ck = Checkpoint(str(tmp_path / "s.json"))
    generate_stream(FLAT, GRID, n_steps=20, target=5.0, sigma=0.1, rng_seed=3, start=(600.0,), checkpoint=ck,
                    checkpoint_every=3, max_steps_this_run=8, **kw)
    done = generate_stream(FLAT, GRID, n_steps=20, target=5.0, sigma=0.1, rng_seed=3, start=(600.0,),
                           checkpoint=Checkpoint(str(tmp_path / "s.json")), checkpoint_every=3, **kw)
    assert done.notes == full
    with pytest.raises(ValueError):
        generate_stream(FLAT, GRID, n_steps=20, target=5.0, sigma=0.1, rng_seed=3, start=(600.0,),
                        checkpoint=Checkpoint(str(tmp_path / "s.json")))


def test_default_checkpoint_config_has_no_prior_key(tmp_path):
    ck = Checkpoint(str(tmp_path / "s.json"))
    generate_stream(FLAT, GRID, n_steps=4, target=5.0, sigma=0.1, rng_seed=3, start=(600.0,), checkpoint=ck)
    assert "prior" not in ck.load()["config"]


def test_negative_spectral_weight_is_refused():
    from consonance.generator import ToneStreamGenerator
    with pytest.raises(ValueError):
        ToneStreamGenerator(pitch_mode="free", resolution_cents=50.0, spectral_weight=-1.0, warn_validity=False)


# --- real model, through the generator (thresholds set after probes: mean distance 0.296 -> 0.144 at weight 20 with
# --- accuracy unchanged and 12 distinct pitch classes; weights of 40 and above freeze the pitch-class set) -------------
def _gen(weight, **kw):
    from consonance.generator import ToneStreamGenerator
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return ToneStreamGenerator(pitch_mode="free", resolution_cents=10.0, window=3, spectral_weight=weight, **kw)


def _run(weight, seeds=(1, 2), n=22):
    from consonance.diversity import diversity_metrics
    dists, errs, pcs = [], [], []
    for seed in seeds:
        g = _gen(weight)
        res, scores = g.generate(target=1.2, n_steps=n, seed=seed, start=(0.0, 700.0))
        hist = [0.0, 700.0] + res.notes
        dists.append(np.mean([spectral_distance(hist[i - 3:i], hist[i - 2:i + 1], T) for i in range(3, len(hist))]))
        errs.append(np.mean(np.abs(np.array(scores) - 1.2)))
        pcs.append(diversity_metrics(res.notes)["distinct_pcs"])
    return float(np.mean(dists)), float(np.mean(errs)), float(np.mean(pcs))


def test_generator_spectral_weight_keeps_successive_sonorities_closer_without_losing_the_target():
    d0, e0, _ = _run(0.0)
    d20, e20, p20 = _run(20.0)
    assert d20 < 0.7 * d0
    assert e20 < 0.2 and e20 < e0 + 0.08
    assert p20 >= 8                                   # still varied


def test_very_large_spectral_weight_freezes_the_pitch_class_set():
    d60, _, p60 = _run(60.0)
    assert d60 < 0.02 and p60 < 8                     # the documented failure mode: spectral continuity versus diversity


def test_generator_stream_with_spectral_prior_resumes_bit_identically(tmp_path):
    full, _ = _gen(20.0).generate(target=1.2, n_steps=8, seed=4, start=(0.0, 700.0))
    ck = Checkpoint(str(tmp_path / "s.json"))
    part, _ = _gen(20.0).generate(target=1.2, n_steps=8, seed=4, start=(0.0, 700.0), checkpoint=ck, checkpoint_every=2,
                                  max_steps_this_run=3)
    assert part.complete is False
    done, _ = _gen(20.0).generate(target=1.2, n_steps=8, seed=4, start=(0.0, 700.0),
                                  checkpoint=Checkpoint(str(tmp_path / "s.json")), checkpoint_every=2)
    assert done.notes == full.notes
