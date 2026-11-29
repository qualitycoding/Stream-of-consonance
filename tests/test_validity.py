# NOT part of the frozen suite (added after the freeze).
import warnings
import pytest
from consonance.composite import CompositeModel, ValidityWarning
from consonance.generator import ToneStreamGenerator
from consonance.timbre import Timbre, harmonic_timbre


def test_calibration_setup_is_inside_the_domain():
    assert CompositeModel(harmonic_timbre(11, 1.0)).validity_notes() == []


def test_inharmonic_timbre_is_flagged():
    t = Timbre(ratios=(1.0, 2.76, 5.4, 8.9), amps=(1, .5, .3, .2))
    assert any("inharmonic" in n for n in CompositeModel(t).validity_notes())


def test_non_default_harmonic_timbre_is_flagged_differently():
    notes = CompositeModel(harmonic_timbre(6, 1.0)).validity_notes()
    assert len(notes) == 1 and "calibration timbre" in notes[0]


def test_non_12tet_flags_dropped_familiarity():
    m = CompositeModel(harmonic_timbre(11, 1.0))
    assert any("familiarity" in n for n in m.validity_notes(twelve_tet_only=False))
    assert not CompositeModel(harmonic_timbre(11, 1.0), familiarity_mode="strict").validity_notes(twelve_tet_only=False)


def test_generator_warns_in_free_mode_only():
    with pytest.warns(ValidityWarning, match="familiarity"):
        ToneStreamGenerator(pitch_mode="free", resolution_cents=50.0)
    with warnings.catch_warnings():
        warnings.simplefilter("error", ValidityWarning)
        ToneStreamGenerator(pitch_mode="standard")


def test_generator_warning_can_be_silenced_but_notes_remain():
    with warnings.catch_warnings():
        warnings.simplefilter("error", ValidityWarning)
        g = ToneStreamGenerator(pitch_mode="free", resolution_cents=50.0, warn_validity=False)
    assert g.validity_notes
