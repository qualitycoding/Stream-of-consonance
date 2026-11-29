"""Diversity metrics and the mode-collapse check (risk R7). Thresholds are fixed in docs/S6_DIVERSITY_DESIGN.md."""
from __future__ import annotations
import numpy as np

BINS = 24                   # quarter-tone pitch-class bins (50 cents)
MIN_DISTINCT_PCS = 8        # of 30 notes; below this the stream is judged collapsed
MAX_PC_SHARE = 0.35         # share of notes in the single most-used bin; above this the stream is judged collapsed


def diversity_metrics(notes_cents) -> dict:
    """distinct quarter-tone pitch classes and the share of the most-used one, over the given notes."""
    n = np.asarray(notes_cents, dtype=float)
    if n.size == 0:
        raise ValueError("need at least one note")
    pc = np.round(np.mod(n, 1200.0) / (1200.0 / BINS)).astype(int) % BINS
    counts = np.bincount(pc, minlength=BINS)
    return {"distinct_pcs": int((counts > 0).sum()), "max_pc_share": float(counts.max() / n.size)}


def is_collapsed(notes_cents, *, min_distinct: int = MIN_DISTINCT_PCS, max_share: float = MAX_PC_SHARE,
                 min_notes: int = 20) -> bool:
    """True when a stream of at least `min_notes` notes has too few distinct pitch classes or one that dominates.
    Shorter streams are never judged (too little evidence)."""
    if len(notes_cents) < min_notes:
        return False
    m = diversity_metrics(notes_cents)
    return m["distinct_pcs"] < min_distinct or m["max_pc_share"] > max_share
