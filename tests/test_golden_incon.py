# FROZEN (tranche R4) — do not modify; hashes in tests/FROZEN-R4.sha256 (see tests/FROZEN.md).
# Golden values: tests/golden/incon_reference.csv, produced by scripts/make_golden_incon.R from the R packages incon
# 0.5.0 and hrep (MIT; see NOTICE). The oracle is external to this code base.
import csv
import os
import numpy as np
import pytest
from consonance.composite import CompositeModel
from consonance.harmonicity import harmonicity, harmonicity_with_candidates, unique_pitch_classes
from consonance.timbre import harmonic_timbre

HERE = os.path.dirname(__file__)
ROWS = list(csv.DictReader(open(os.path.join(HERE, "golden", "incon_reference.csv"))))
NUM = lambda s: float("nan") if s in ("NA", "") else float(s)
HZ = lambda midi: 440.0 * 2.0 ** ((np.asarray(midi, float) - 69.0) / 12.0)
TIMBRE = harmonic_timbre(11, 1.0)


def _cases():
    return [(r["midi"], [float(x) for x in r["midi"].split()], r) for r in ROWS]


def test_reference_file_is_complete():
    assert len(ROWS) == 36
    assert sum(not np.isnan(NUM(r["har_19_composite"])) for r in ROWS) == 29      # integer chords have a composite
    assert sum(np.isnan(NUM(r["har_19_composite"])) for r in ROWS) == 7           # microtonal chords do not


@pytest.mark.parametrize("label,midi,row", _cases())
def test_reproduces_incon_exactly_when_partials_are_snapped_like_hrep(label, midi, row):
    m = CompositeModel(TIMBRE, snap_partials=True)
    ft = m.features(HZ(midi))
    assert ft["interference"] == pytest.approx(NUM(row["hutch_78_roughness"]), abs=1e-6)
    assert ft["harmonicity"] == pytest.approx(NUM(row["har_18_harmonicity"]), abs=1e-9)
    if not np.isnan(NUM(row["har_19_corpus"])):
        assert ft["familiarity"] == pytest.approx(-NUM(row["har_19_corpus"]), abs=1e-9)   # incon reports -log P
        assert m.score(HZ(midi)) == pytest.approx(NUM(row["har_19_composite"]), abs=1e-6)


@pytest.mark.parametrize("label,midi,row", _cases())
def test_default_continuous_model_stays_within_the_snapping_error_of_incon(label, midi, row):
    m = CompositeModel(TIMBRE)
    ft = m.features(HZ(midi))
    assert ft["interference"] == pytest.approx(NUM(row["hutch_78_roughness"]), abs=1e-6)
    assert ft["harmonicity"] == pytest.approx(NUM(row["har_18_harmonicity"]), abs=0.01)
    if not np.isnan(NUM(row["har_19_composite"])):
        assert m.score(HZ(midi)) == pytest.approx(NUM(row["har_19_composite"]), abs=0.02)


def test_octave_doubling_does_not_change_harmonicity():
    assert harmonicity([0.0, 400.0, 700.0, 1200.0], TIMBRE) == pytest.approx(harmonicity([0.0, 400.0, 700.0], TIMBRE), abs=1e-12)


def test_unique_pitch_classes_handles_wraparound_and_float_noise():
    assert unique_pitch_classes([0.0, 1200.0, -1200.0, 700.0, 700.0 + 1e-9]).tolist() == [0.0, 700.0]
    assert unique_pitch_classes([1e-9, 1199.9999999]).size == 1                     # equal across the wrap


def test_candidate_path_agrees_with_scalar_path_when_a_candidate_repeats_a_pitch_class():
    held = [0.0, 400.0]
    cands = np.array([700.0, 1600.0, 386.0])                                       # 1600 repeats pitch class 400
    vec = harmonicity_with_candidates(held, cands, TIMBRE)
    assert np.allclose(vec, [harmonicity(held + [c], TIMBRE) for c in cands], atol=1e-12)
    assert vec[1] == pytest.approx(harmonicity(held, TIMBRE), abs=1e-12)
