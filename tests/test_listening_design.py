# FROZEN (tranche R7) — do not modify.
# Stimulus design for the listening test (docs/LISTENING_PROTOCOL.md). Written before consonance/listening/design.py existed.
import json
import os

import numpy as np
import pytest

from consonance.composite import CompositeModel
from consonance.listening import design as D
from consonance.pitchset import JUST_INTERVALS_CENTS

HARM_12 = D.Condition("harmonic", "12-TET")


def hz(c):
    return 220.0 * 2.0 ** (np.asarray(c, dtype=float) / 1200.0)


def test_nine_conditions_three_timbres_by_three_tunings():
    assert len(D.CONDITIONS) == 9
    assert {c.timbre for c in D.CONDITIONS} == {"harmonic", "stretched", "inharmonic"}
    assert {c.tuning for c in D.CONDITIONS} == {"12-TET", "31-EDO", "just"}


def test_the_harmonic_timbre_is_the_models_calibration_timbre():
    t = D.timbre_for("harmonic")
    assert t.ratios == tuple(float(h) for h in range(1, 12))
    assert t.amps == pytest.approx(tuple(1.0 / h for h in range(1, 12)))


def test_stretched_partials_are_sharp_of_harmonic_by_a_small_amount():
    t = D.timbre_for("stretched")
    cents = 1200.0 * np.log2(np.array(t.ratios) / np.arange(1, 12))
    assert cents[0] == pytest.approx(0.0, abs=1e-9)
    assert np.all(np.diff(cents) > 0)                 # stretch grows with partial number
    assert 5.0 < cents[7] < 40.0                      # partial 8: a few tens of cents at most (piano-like)


def test_inharmonic_timbre_is_not_a_harmonic_series():
    t = D.timbre_for("inharmonic")
    assert t.ratios[0] == 1.0
    assert any(abs(r - round(r)) > 0.2 for r in t.ratios[1:])


def test_protocol_targets():
    assert D.PROTOCOL_TARGETS == (0.4, 0.8, 1.2, 1.6, 2.0)


# ---- target adaptation to the attainable range (probe: several conditions cannot reach the protocol targets) -------
def test_reachable_conditions_keep_the_protocol_targets():
    assert D.adapt_targets(lo=-1.0, hi=3.0) == D.PROTOCOL_TARGETS


def test_targets_above_the_attainable_maximum_are_replaced_by_lower_steps():
    assert D.adapt_targets(lo=-1.5, hi=1.89) == pytest.approx((0.0, 0.4, 0.8, 1.2, 1.6))


def test_a_condition_with_a_very_low_maximum_gets_five_lower_targets():
    assert D.adapt_targets(lo=-2.0, hi=0.58) == pytest.approx((-1.2, -0.8, -0.4, 0.0, 0.4))
    assert D.adapt_targets(lo=-3.0, hi=0.2) == pytest.approx((-1.6, -1.2, -0.8, -0.4, 0.0))


def test_adapt_targets_refuses_a_range_that_cannot_hold_five_levels():
    with pytest.raises(ValueError):
        D.adapt_targets(lo=-0.3, hi=0.2)


# ---- sonority search ---------------------------------------------------------------------------------------------
def test_find_sonority_hits_a_reachable_target_on_the_12tet_grid():
    s = D.find_sonority(HARM_12, 0.8, seed=3)
    assert s.reached and abs(s.score - 0.8) <= 0.05
    c = np.asarray(s.cents)
    assert c.size == 4 and np.all(np.diff(c) >= 30.0)
    assert np.allclose(c / 100.0, np.round(c / 100.0))


def test_find_sonority_is_deterministic_per_seed():
    assert D.find_sonority(HARM_12, 1.2, seed=5) == D.find_sonority(HARM_12, 1.2, seed=5)


def test_reported_score_is_the_models_score_of_the_notes():
    s = D.find_sonority(HARM_12, 0.4, seed=1)
    assert s.score == pytest.approx(CompositeModel(D.timbre_for("harmonic")).score(hz(s.cents)), abs=1e-12)


def test_an_unreachable_target_is_reported_as_not_reached():
    s = D.find_sonority(HARM_12, 5.0, seed=1)
    assert not s.reached and s.score < 5.0


def test_31edo_notes_lie_on_the_31edo_grid():
    s = D.find_sonority(D.Condition("harmonic", "31-EDO"), 0.8, seed=2)
    step = 1200.0 / 31.0
    c = np.asarray(s.cents)
    assert np.allclose(c / step, np.round(c / step), atol=1e-6)


def test_just_notes_lie_on_the_just_lattice():
    s = D.find_sonority(D.Condition("harmonic", "just"), 0.8, seed=2)
    lattice = np.asarray(JUST_INTERVALS_CENTS)
    for c in s.cents:
        pc = c % 1200.0
        assert np.min(np.abs(lattice - pc)) < 1e-6 or abs(pc - 1200.0) < 1e-6


# ---- the committed manifest -----------------------------------------------------------------------------------
ROOT = os.path.join(os.path.dirname(__file__), "..", "listening")
MANIFEST = os.path.join(ROOT, "manifest.json")


@pytest.fixture(scope="module")
def manifest():
    with open(MANIFEST) as fh:
        return json.load(fh)


def test_manifest_has_45_sonorities_and_3_anchors(manifest):
    st = manifest["stimuli"]
    assert len([s for s in st if not s["anchor"]]) == 45
    assert sorted(s["id"] for s in st if s["anchor"]) == ["A1", "A2", "A3"]
    assert len({s["id"] for s in st}) == len(st)


def test_every_condition_has_five_distinct_targets_spanning_a_usable_range(manifest):
    for c in D.CONDITIONS:
        rows = [s for s in manifest["stimuli"] if not s["anchor"] and s["timbre"] == c.timbre and s["tuning"] == c.tuning]
        assert len(rows) == 5, c
        assert len({s["target"] for s in rows}) == 5
        scores = [s["score"] for s in rows]
        assert max(scores) - min(scores) >= 1.0, c          # needed for the slope to be identifiable


def test_stored_scores_are_the_models_scores_and_reached_is_consistent(manifest):
    for s in manifest["stimuli"]:
        m = CompositeModel(D.timbre_for(s["timbre"]))
        assert s["score"] == pytest.approx(m.score(hz(s["cents"])), abs=1e-9)
        if not s["anchor"]:
            assert s["reached"] == (abs(s["score"] - s["target"]) <= 0.1)
            assert np.all(np.diff(s["cents"]) >= 30.0)


def test_anchors_are_octave_major_triad_and_cluster_in_harmonic_12tet(manifest):
    a = {s["id"]: s for s in manifest["stimuli"] if s["anchor"]}
    assert a["A1"]["cents"] == [0.0, 1200.0]
    assert a["A2"]["cents"] == [0.0, 400.0, 700.0]
    assert a["A3"]["cents"] == [0.0, 100.0, 200.0]
    assert a["A1"]["score"] > a["A2"]["score"] > a["A3"]["score"]


def test_every_stimulus_has_an_audio_file(manifest):
    for s in manifest["stimuli"]:
        assert os.path.exists(os.path.join(ROOT, "stimuli", s["file"])), s["file"]
