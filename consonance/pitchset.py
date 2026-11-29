"""Pitch-mode switch: which frequencies the generator is allowed to choose from.

Two modes:
  PitchMode.STANDARD ("standard") — only notes of an equal-tempered chromatic scale (12-TET by default: A, C#, ...).
  PitchMode.FREE     ("free")     — any frequency on a fine cent grid, so just-intonation and arbitrary microtonal
                                    pitches are all reachable (5-limit JI intervals land within ~2 cents of a 1-cent grid).

Both produce a candidate array in cents relative to the generator's reference pitch, which is what the sampler
consumes; everything downstream (scoring, sampling, checkpointing) is unchanged."""
from __future__ import annotations
from enum import Enum

import numpy as np

NOTE_NAMES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")

# Common just intervals (5-limit + harmonic 7th), cents above the reference. Usable as a `snap_to` set in FREE mode.
JUST_INTERVALS_CENTS = tuple(1200.0 * np.log2(np.array([
    1 / 1, 16 / 15, 9 / 8, 6 / 5, 5 / 4, 4 / 3, 45 / 32, 3 / 2, 8 / 5, 5 / 3, 7 / 4, 15 / 8,
])))


class PitchMode(str, Enum):
    STANDARD = "standard"
    FREE = "free"

    @classmethod
    def coerce(cls, value) -> "PitchMode":
        if isinstance(value, cls):
            return value
        try:
            return cls(str(value).strip().lower())
        except ValueError:
            raise ValueError(f"pitch mode must be one of {[m.value for m in cls]}, got {value!r}") from None


def candidate_cents(mode, low_cents: float = -600.0, high_cents: float = 1800.0, *, edo: int = 12,
                    resolution_cents: float = 1.0, offset_cents: float = 0.0, snap_to=None,
                    include_just: bool = False) -> np.ndarray:
    """Allowed pitches, in cents relative to the reference pitch, over [low_cents, high_cents].

    STANDARD: steps of 1200/edo cents (edo=12 gives the usual chromatic notes), shifted by `offset_cents`.
    FREE:     steps of `resolution_cents` cents; or, if `snap_to` is given (e.g. JUST_INTERVALS_CENTS), exactly those
              intervals repeated in every octave — a just-intonation lattice rather than a uniform grid.
              With `include_just=True` (and no `snap_to`) the uniform grid also gains the exact JUST_INTERVALS_CENTS
              in every octave, so JI pitches are hit exactly rather than to the nearest cent."""
    mode = PitchMode.coerce(mode)
    if not (np.isfinite(low_cents) and np.isfinite(high_cents)) or high_cents <= low_cents:
        raise ValueError("low_cents and high_cents must be finite with high_cents > low_cents")

    if mode is PitchMode.STANDARD:
        if not isinstance(edo, (int, np.integer)) or edo < 1:
            raise ValueError("edo must be a positive integer")
        step = 1200.0 / edo
    elif snap_to is None:
        if not np.isfinite(resolution_cents) or resolution_cents <= 0:
            raise ValueError("resolution_cents must be finite and > 0")
        step = float(resolution_cents)
    else:
        return _lattice(snap_to, offset_cents, low_cents, high_cents)

    first = np.ceil((low_cents - offset_cents) / step)
    last = np.floor((high_cents - offset_cents) / step)
    if last < first:
        raise ValueError("no pitch falls inside the requested range")
    grid = offset_cents + step * np.arange(first, last + 1)
    if mode is PitchMode.FREE and include_just:
        grid = np.unique(np.round(np.concatenate(
            [grid, _lattice(JUST_INTERVALS_CENTS, offset_cents, low_cents, high_cents)]), 6))
    return grid


def _lattice(intervals, offset_cents, low_cents, high_cents) -> np.ndarray:
    base = np.mod(np.asarray(intervals, dtype=float) + offset_cents, 1200.0)
    octaves = np.arange(np.floor(low_cents / 1200.0), np.ceil(high_cents / 1200.0) + 1) * 1200.0
    cand = np.unique((octaves[:, None] + base[None, :]).ravel())
    return cand[(cand >= low_cents) & (cand <= high_cents)]


def note_name(cents: float, ref_hz: float = 220.0, *, show_deviation: bool = True) -> str:
    """Name a pitch (cents re ref_hz) by its nearest 12-TET note, e.g. 'C#4' or 'C#4 -14c' (just major third)."""
    midi = 69.0 + 12.0 * np.log2(ref_hz / 440.0) + cents / 100.0
    n = int(round(midi))
    dev = (midi - n) * 100.0
    name = f"{NOTE_NAMES[n % 12]}{n // 12 - 1}"
    if show_deviation and abs(dev) >= 0.5:
        name += f" {dev:+.0f}c"
    return name


def describe(mode, **kwargs) -> str:
    mode = PitchMode.coerce(mode)
    if mode is PitchMode.STANDARD:
        return f"standard notes ({kwargs.get('edo', 12)}-tone equal temperament)"
    if kwargs.get("snap_to") is not None:
        return "free pitch, snapped to a just-intonation lattice"
    return f"free pitch ({kwargs.get('resolution_cents', 1.0):g}-cent grid; JI and microtonal pitches reachable)"
