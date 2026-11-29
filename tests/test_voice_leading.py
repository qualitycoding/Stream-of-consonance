# FROZEN (tranche R3) — do not modify; hashes in tests/FROZEN-R3.sha256 (see tests/FROZEN.md).
# API under test:
#   consonance.sampler.voice_leading_log_prior(cands, prev, weight, scale_cents) -> ndarray  (= -weight*|cands-prev|/scale)
#   generate_stream(..., voice_leading_weight=0.0, voice_leading_scale_cents=200.0)
#   ToneStreamGenerator(..., voice_leading_weight=0.0, voice_leading_scale_cents=200.0)
import numpy as np
import pytest
from consonance.checkpoint import Checkpoint
from consonance.sampler import generate_stream, voice_leading_log_prior

GRID = np.arange(0, 1201, 5, dtype=float)
FLAT = lambda state: (lambda c: np.full(np.asarray(c).shape, 5.0))          # every candidate hits the target
SLOPE = lambda state: (lambda c: np.asarray(c, dtype=float) / 100.0)


def mean_leap(notes, start):
    seq = [start] + list(notes)
    return float(np.mean(np.abs(np.diff(seq))))


def run(efs=FLAT, weight=0.0, seed=3, n=200, **kw):
    return generate_stream(efs, GRID, n_steps=n, target=5.0, sigma=0.1, rng_seed=seed, start=(600.0,),
                           voice_leading_weight=weight, **kw).notes


def test_log_prior_is_negative_scaled_distance():
    lp = voice_leading_log_prior(np.array([0.0, 100.0, 500.0]), prev=100.0, weight=2.0, scale_cents=200.0)
    assert np.allclose(lp, [-1.0, 0.0, -4.0])


def test_zero_weight_is_identical_to_not_passing_it():
    base = generate_stream(FLAT, GRID, n_steps=30, target=5.0, sigma=0.1, rng_seed=3, start=(600.0,)).notes
    assert run(weight=0.0, n=30) == base


def test_larger_weight_gives_smaller_leaps():
    leaps = [np.mean([mean_leap(run(weight=w, seed=s), 600.0) for s in (1, 2, 3)]) for w in (0.0, 1.0, 4.0)]
    assert leaps[0] > leaps[1] > leaps[2]
    assert leaps[2] < 0.5 * leaps[0]


def test_energy_still_controls_the_target_when_prior_is_moderate():
    notes = run(efs=SLOPE, weight=1.0, n=60)
    assert np.mean([abs(n / 100.0 - 5.0) < 0.5 for n in notes]) >= 0.9


def test_composes_with_novelty_and_window():
    plain = run(weight=2.0, n=60, novelty_weight=1.5, window=3)
    assert len(plain) == 60 and mean_leap(plain, 600.0) < mean_leap(run(weight=0.0, n=60, novelty_weight=1.5, window=3), 600.0)


@pytest.mark.parametrize("kw", [dict(voice_leading_weight=-1.0), dict(voice_leading_weight=1.0, voice_leading_scale_cents=0.0),
                                dict(voice_leading_weight=float("nan"))])
def test_invalid_parameters_rejected(kw):
    with pytest.raises(ValueError):
        generate_stream(FLAT, GRID, n_steps=3, target=5.0, sigma=0.1, rng_seed=1, start=(0.0,), **kw)


def test_resume_is_bit_identical_with_voice_leading(tmp_path):
    kw = dict(voice_leading_weight=2.0)
    full = run(weight=2.0, n=24)
    ck = Checkpoint(str(tmp_path / "s.json"))
    part = generate_stream(FLAT, GRID, n_steps=24, target=5.0, sigma=0.1, rng_seed=3, start=(600.0,), checkpoint=ck,
                           checkpoint_every=4, max_steps_this_run=10, **kw)
    assert part.complete is False
    done = generate_stream(FLAT, GRID, n_steps=24, target=5.0, sigma=0.1, rng_seed=3, start=(600.0,),
                           checkpoint=Checkpoint(str(tmp_path / "s.json")), checkpoint_every=4, **kw)
    assert done.notes == full


def test_checkpoint_for_other_voice_leading_setting_is_refused(tmp_path):
    ck = Checkpoint(str(tmp_path / "s.json"))
    generate_stream(FLAT, GRID, n_steps=6, target=5.0, sigma=0.1, rng_seed=3, start=(600.0,), checkpoint=ck,
                    voice_leading_weight=2.0, max_steps_this_run=3)
    with pytest.raises(ValueError):
        generate_stream(FLAT, GRID, n_steps=6, target=5.0, sigma=0.1, rng_seed=3, start=(600.0,),
                        checkpoint=Checkpoint(str(tmp_path / "s.json")), voice_leading_weight=0.0)


def test_default_checkpoint_config_is_unchanged(tmp_path):
    ck = Checkpoint(str(tmp_path / "s.json"))
    generate_stream(FLAT, GRID, n_steps=4, target=5.0, sigma=0.1, rng_seed=3, start=(600.0,), checkpoint=ck)
    assert "vl" not in ck.load()["config"]          # old checkpoints stay loadable


# --- real model, through the generator (thresholds set after a probe: leaps 953 -> 282 -> 202 cents at weights 0/1/2,
# --- mean |error| stayed 0.09; the bounds below leave wide margins) ---------------------------------------------------
def _gen_run(weight, seeds=(1, 2)):
    import warnings
    from consonance.generator import ToneStreamGenerator
    leaps, errs = [], []
    for seed in seeds:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            g = ToneStreamGenerator(pitch_mode="free", resolution_cents=20.0, window=3, voice_leading_weight=weight)
        res, scores = g.generate(target=1.2, n_steps=16, seed=seed, start=(0.0, 700.0))
        leaps.append(np.mean(np.abs(np.diff([700.0] + res.notes))))
        errs.append(np.mean(np.abs(np.array(scores) - 1.2)))
    return float(np.mean(leaps)), float(np.mean(errs))


def test_generator_voice_leading_shrinks_leaps_without_losing_the_target():
    leap0, err0 = _gen_run(0.0)
    leap1, err1 = _gen_run(1.5)
    assert leap1 < 0.5 * leap0
    assert err1 < 0.25 and err1 < err0 + 0.1
