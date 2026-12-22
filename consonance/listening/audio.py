"""Additive rendering of listening-test sonorities with the same Timbre objects the model scores.
Mono, 16-bit, 44.1 kHz, 2.5 s, equal RMS (-26 dBFS) so loudness does not drive the ratings. The inharmonic timbre decays
(percussive); the other two are sustained. The model scores a steady spectrum, so decay is a departure from it by design."""
from __future__ import annotations
import wave

import numpy as np

from .design import REF_HZ, timbre_for

SAMPLE_RATE = 44100
DURATION_S = 2.5
TARGET_RMS_DBFS = -26.0
MAX_HZ = 16000.0


def render_sonority(cents, timbre_name: str, path: str, ref_hz: float = REF_HZ) -> str:
    t = timbre_for(timbre_name)
    n = int(DURATION_S * SAMPLE_RATE)
    time = np.arange(n) / SAMPLE_RATE
    rng = np.random.default_rng(0)
    phases = rng.uniform(0, 2 * np.pi, size=len(t.ratios))      # fixed, so a given sonority always renders identically
    percussive = timbre_name == "inharmonic"
    y = np.zeros(n)
    for c in cents:
        f0 = ref_hz * 2.0 ** (float(c) / 1200.0)
        for k, (r, a) in enumerate(zip(t.ratios, t.amps)):
            f = f0 * r
            if f >= MAX_HZ:
                continue
            tone = a * np.sin(2 * np.pi * f * time + phases[k])
            if percussive:
                tone = tone * np.exp(-time / (0.9 / (1.0 + 0.5 * k)))
            y += tone
    att, rel = int((0.005 if percussive else 0.03) * SAMPLE_RATE), int(0.2 * SAMPLE_RATE)
    env = np.ones(n)
    env[:att] = np.linspace(0.0, 1.0, att)
    env[-rel:] = np.linspace(1.0, 0.0, rel)
    y *= env
    y *= 10 ** (TARGET_RMS_DBFS / 20.0) / np.sqrt(np.mean(y ** 2))
    if np.max(np.abs(y)) > 0.99:
        raise ValueError("clipping at the target level")
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SAMPLE_RATE)
        w.writeframes((y * 32767.0).astype("<i2").tobytes())
    return path
