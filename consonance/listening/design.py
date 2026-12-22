"""Stimulus design for the listening test: 3 timbres x 3 tunings x 5 targets of 4-note sonorities, plus 3 anchors.

The protocol's fixed targets (0.4 to 2.0) cannot be reached in every condition (probe, D-916), so each condition keeps
the protocol targets it can reach and replaces the rest by lower steps (`adapt_targets`). The listener's rating is
regressed on the realised model score, so the analysis does not depend on the targets being equal across conditions."""
from __future__ import annotations
import math
from dataclasses import dataclass
from itertools import combinations

import numpy as np

from ..composite import CompositeModel
from ..pitchset import JUST_INTERVALS_CENTS, candidate_cents
from ..timbre import Timbre, harmonic_timbre

REF_HZ = 220.0
LOW_CENTS, HIGH_CENTS = -600.0, 1200.0
N_NOTES = 4
MIN_SEP_CENTS = 30.0
PROTOCOL_TARGETS = (0.4, 0.8, 1.2, 1.6, 2.0)
SEARCH_TOL = 0.05          # the search stops when within this of the target
REACH_TOL = 0.1            # a cell counts as reached when within this of the target
STRETCH_EXPONENT = 1.005   # partial h at ratio h**1.005: about +10 cents at partial 4, +18 at partial 8 (piano-like)
INHARMONIC_RATIOS = (1.0, 2.76, 5.40, 8.93, 13.34, 18.64)   # free-free bar
INHARMONIC_AMPS = (1.0, 0.8, 0.6, 0.4, 0.3, 0.2)


@dataclass(frozen=True)
class Condition:
    timbre: str
    tuning: str

    @property
    def name(self) -> str:
        return f"{self.timbre}/{self.tuning}"


TIMBRE_NAMES = ("harmonic", "stretched", "inharmonic")
TUNING_NAMES = ("12-TET", "31-EDO", "just")
CONDITIONS = tuple(Condition(t, u) for t in TIMBRE_NAMES for u in TUNING_NAMES)


def timbre_for(name: str) -> Timbre:
    if name == "harmonic":
        return harmonic_timbre(11, 1.0)
    if name == "stretched":
        h = range(1, 12)
        return Timbre(tuple(k ** STRETCH_EXPONENT for k in h), tuple(1.0 / k for k in h))
    if name == "inharmonic":
        return Timbre(INHARMONIC_RATIOS, INHARMONIC_AMPS)
    raise ValueError(f"unknown timbre {name!r}")


def candidates_for(tuning: str) -> np.ndarray:
    if tuning == "12-TET":
        return candidate_cents("standard", LOW_CENTS, HIGH_CENTS)
    if tuning == "31-EDO":
        return candidate_cents("standard", LOW_CENTS, HIGH_CENTS, edo=31)
    if tuning == "just":
        return candidate_cents("free", LOW_CENTS, HIGH_CENTS, snap_to=JUST_INTERVALS_CENTS)
    raise ValueError(f"unknown tuning {tuning!r}")


def hz(cents) -> np.ndarray:
    return REF_HZ * 2.0 ** (np.asarray(cents, dtype=float) / 1200.0)


def adapt_targets(lo: float, hi: float, protocol=PROTOCOL_TARGETS, margin: float = 0.1, step: float = 0.4) -> tuple:
    """Five ascending targets: the protocol targets at most hi - margin, then lower multiples of `step` to make five.
    Raises ValueError if the lowest would fall below `lo` (the range cannot hold five levels)."""
    kept = sorted(t for t in protocol if t <= hi - margin + 1e-12)
    out = list(kept)
    nxt = (min(kept) - step) if kept else math.floor((hi - margin) / step + 1e-9) * step
    while len(out) < len(protocol):
        out.append(round(nxt, 10))
        nxt -= step
    out = sorted(out)
    if out[0] < lo:
        raise ValueError(f"range [{lo:.2f}, {hi:.2f}] cannot hold {len(protocol)} targets")
    return tuple(out)


@dataclass(frozen=True)
class Sonority:
    cents: tuple
    score: float
    reached: bool


def _model(cond: Condition) -> CompositeModel:
    return CompositeModel(timbre_for(cond.timbre))


def score_sonority(cond: Condition, cents) -> float:
    return float(_model(cond).score(hz(cents)))


def _valid(chord, min_sep=MIN_SEP_CENTS) -> bool:
    c = np.sort(np.asarray(chord, dtype=float))
    return bool(np.all(np.diff(c) >= min_sep - 1e-9))


def _random_chord(cands, rng, n_notes=N_NOTES):
    while True:
        c = np.sort(rng.choice(cands, n_notes, replace=False))
        if _valid(c):
            return c


def find_sonority(cond: Condition, target: float, seed: int, tol: float = SEARCH_TOL, n_notes: int = N_NOTES,
                  tries: int = 2000, restart_after: int = 400) -> Sonority:
    """Search the tuning's candidate set for an n_notes sonority whose model score is within `tol` of `target`.
    Random start, then greedy single-note replacement with restarts; deterministic per seed. Returns the closest found."""
    rng = np.random.default_rng(seed)
    cands = candidates_for(cond.tuning)
    model = _model(cond)
    f = lambda c: float(model.score(hz(c)))
    best_c, best_s = None, math.inf
    cur = _random_chord(cands, rng, n_notes)
    cur_s = f(cur)
    stale = 0
    for _ in range(tries):
        if abs(cur_s - target) < abs(best_s - target):
            best_c, best_s = cur.copy(), cur_s
        if abs(best_s - target) <= tol:
            break
        if stale >= restart_after:
            cur = _random_chord(cands, rng, n_notes)
            cur_s, stale = f(cur), 0
            continue
        prop = cur.copy()
        prop[int(rng.integers(n_notes))] = rng.choice(cands)
        prop = np.sort(prop)
        if len(set(prop.tolist())) < n_notes or not _valid(prop):
            stale += 1
            continue
        s = f(prop)
        if abs(s - target) < abs(cur_s - target):
            cur, cur_s, stale = prop, s, 0
        else:
            stale += 1
    if abs(cur_s - target) < abs(best_s - target):
        best_c, best_s = cur.copy(), cur_s
    return Sonority(tuple(float(x) for x in best_c), float(best_s), bool(abs(best_s - target) <= REACH_TOL))


def attainable_range(cond: Condition, seed: int = 0, n_random: int = 600) -> tuple:
    """(lo, hi): lowest score among random sonorities and the highest score found (exhaustive when there are at most
    6000 combinations, otherwise greedy climbs from random starts)."""
    rng = np.random.default_rng(seed)
    cands = candidates_for(cond.tuning)
    model = _model(cond)
    f = lambda c: float(model.score(hz(c)))
    lo = float(np.min([f(_random_chord(cands, rng)) for _ in range(n_random)]))
    if math.comb(cands.size, N_NOTES) <= 6000:
        hi = max(f(c) for c in combinations(cands, N_NOTES) if _valid(c))
    else:
        hi = -math.inf
        for _ in range(25):
            cur = _random_chord(cands, rng)
            cur_s = f(cur)
            improved = True
            while improved:
                improved = False
                for i in range(N_NOTES):
                    for x in cands:
                        prop = cur.copy()
                        prop[i] = x
                        prop = np.sort(prop)
                        if len(set(prop.tolist())) < N_NOTES or not _valid(prop):
                            continue
                        s = f(prop)
                        if s > cur_s + 1e-12:
                            cur, cur_s, improved = prop, s, True
            hi = max(hi, cur_s)
    return lo, float(hi)


ANCHORS = (("A1", "octave", (0.0, 1200.0)), ("A2", "major triad", (0.0, 400.0, 700.0)),
           ("A3", "cluster", (0.0, 100.0, 200.0)))


def build_manifest(seed: int = 2026) -> dict:
    """Full design: for each condition its attainable range, adapted targets and one sonority per target, plus anchors."""
    stimuli, ranges, k = [], {}, 0
    for ci, cond in enumerate(CONDITIONS):
        lo, hi = attainable_range(cond, seed=seed + ci)
        ranges[cond.name] = [lo, hi]
        for ti, t in enumerate(adapt_targets(lo, hi)):
            k += 1
            s = find_sonority(cond, t, seed=seed * 100 + ci * 10 + ti)
            stimuli.append({"id": f"S{k:02d}", "anchor": False, "timbre": cond.timbre, "tuning": cond.tuning, "target": float(t),
                            "cents": list(s.cents), "hz": [round(float(x), 4) for x in hz(s.cents)], "score": s.score,
                            "reached": s.reached, "file": f"S{k:02d}.wav"})
    base = Condition("harmonic", "12-TET")
    for sid, label, cents in ANCHORS:
        stimuli.append({"id": sid, "anchor": True, "label": label, "timbre": "harmonic", "tuning": "12-TET", "target": None,
                        "cents": list(cents), "hz": [round(float(x), 4) for x in hz(cents)],
                        "score": score_sonority(base, cents), "reached": True, "file": f"{sid}.wav"})
    return {"version": 1, "seed": seed, "ref_hz": REF_HZ, "min_sep_cents": MIN_SEP_CENTS, "attainable_ranges": ranges,
            "stimuli": stimuli}
