"""Spectral distance between successive sonorities: a sequential term that penalises abrupt change of harmonic content.

Each sonority is reduced to its set of pitch classes (as in the harmonicity model), expanded into the timbre's partials on the
circular pitch-class axis and smoothed with the same Gaussian (sigma 6.83 cents). The distance is 1 - cosine similarity of the
two spectra: 0 when the pitch-class sets coincide, near 1 when they share nothing. It differs from the melodic-leap term
(voice leading): an octave jump has a large leap and zero spectral distance, a semitone shift of every note has a small leap
and a large spectral distance."""
from __future__ import annotations
import numpy as np

from .harmonicity import PC_TOLERANCE_CENTS, RHO_EXPONENT, SIGMA_CENTS, _note_spectra, unique_pitch_classes

_BINS = 1200


def _spectrum(cents, timbre) -> np.ndarray:
    pcs = unique_pitch_classes(cents)
    if pcs.size == 0:
        return np.zeros(_BINS)
    return _note_spectra(pcs, timbre, _BINS, 1.0, SIGMA_CENTS, RHO_EXPONENT).sum(axis=0)


def _cosine_distance(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """1 - cos(a, b); a is (B,), b is (B,) or (N, B)."""
    b2 = np.atleast_2d(b)
    den = np.linalg.norm(a) * np.linalg.norm(b2, axis=1)
    cos = np.where(den > 0, (b2 @ a) / np.where(den > 0, den, 1.0), 0.0)
    return np.clip(1.0 - cos, 0.0, 1.0)


def spectral_distance(a_cents, b_cents, timbre) -> float:
    """Spectral distance in [0, 1] between two note sets given in cents (any octave)."""
    return float(_cosine_distance(_spectrum(a_cents, timbre), _spectrum(b_cents, timbre))[0])


def spectral_distance_with_candidates(prev_cents, held_cents, cand_cents, timbre) -> np.ndarray:
    """Distance from the sonority `prev` to the sonority held ∪ {candidate}, for each candidate (vectorised)."""
    prev = _spectrum(prev_cents, timbre)
    held = unique_pitch_classes(held_cents)
    base = _note_spectra(held, timbre, _BINS, 1.0, SIGMA_CENTS, RHO_EXPONENT).sum(axis=0) if held.size else np.zeros(_BINS)
    cand = np.asarray(cand_cents, dtype=float).ravel()
    add = _note_spectra(cand, timbre, _BINS, 1.0, SIGMA_CENTS, RHO_EXPONENT)
    if held.size:                                       # a candidate repeating a sounding pitch class adds nothing
        d = np.abs(np.mod(cand, 1200.0)[:, None] - held[None, :])
        d = np.minimum(d, 1200.0 - d)
        add = add * (~(d <= PC_TOLERANCE_CENTS).any(axis=1))[:, None]
    return _cosine_distance(prev, base[None, :] + add)
