# FROZEN (tranche R7) — do not modify.
import wave

import numpy as np
import pytest

from consonance.listening import design as D
from consonance.listening.audio import render_sonority, DURATION_S, SAMPLE_RATE, TARGET_RMS_DBFS


def read(path):
    with wave.open(path) as w:
        assert w.getnchannels() == 1 and w.getsampwidth() == 2
        sr, n = w.getframerate(), w.getnframes()
        y = np.frombuffer(w.readframes(n), dtype="<i2").astype(float) / 32768.0
    return sr, y


@pytest.mark.parametrize("timbre", ["harmonic", "stretched", "inharmonic"])
def test_rendered_files_have_the_specified_format_level_and_no_clipping(tmp_path, timbre):
    p = render_sonority([0.0, 400.0, 700.0, 1000.0], timbre, str(tmp_path / "x.wav"))
    sr, y = read(p)
    assert sr == SAMPLE_RATE == 44100
    assert abs(len(y) / sr - DURATION_S) < 0.01
    rms_db = 20 * np.log10(np.sqrt(np.mean(y ** 2)))
    assert abs(rms_db - TARGET_RMS_DBFS) < 0.2
    assert np.max(np.abs(y)) < 0.99


def test_level_is_the_same_for_a_dyad_and_a_four_note_sonority(tmp_path):
    a = read(render_sonority([0.0, 1200.0], "harmonic", str(tmp_path / "a.wav")))[1]
    b = read(render_sonority([0.0, 100.0, 400.0, 700.0], "harmonic", str(tmp_path / "b.wav")))[1]
    assert abs(20 * np.log10(np.sqrt(np.mean(a ** 2)) / np.sqrt(np.mean(b ** 2)))) < 0.2


def test_the_notes_are_present_at_the_requested_frequencies(tmp_path):
    sr, y = read(render_sonority([0.0, 700.0], "harmonic", str(tmp_path / "x.wav")))
    spec = np.abs(np.fft.rfft(y * np.hanning(len(y))))
    freqs = np.fft.rfftfreq(len(y), 1.0 / sr)
    for f in (220.0, 220.0 * 2 ** (700 / 1200)):
        k = np.argmin(np.abs(freqs - f))
        assert spec[k - 3:k + 4].max() > 20 * np.median(spec)


def test_percussive_timbre_decays_and_sustained_timbres_do_not(tmp_path):
    def ratio(timbre):
        _, y = read(render_sonority([0.0, 700.0], timbre, str(tmp_path / f"{timbre}.wav")))
        n = len(y)
        return np.sqrt(np.mean(y[int(.1 * n):int(.3 * n)] ** 2)) / np.sqrt(np.mean(y[int(.6 * n):int(.8 * n)] ** 2))
    assert ratio("inharmonic") > 1.5
    assert abs(20 * np.log10(ratio("harmonic"))) < 1.0


def test_onset_and_offset_are_ramped(tmp_path):
    _, y = read(render_sonority([0.0, 700.0], "harmonic", str(tmp_path / "x.wav")))
    assert abs(y[0]) < 0.01 and abs(y[-1]) < 0.01
