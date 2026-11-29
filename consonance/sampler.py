"""Inversion of a consonance model by conditional sampling.

Target distribution over candidate pitches p given the current sonority S:
    pi(p) ∝ exp( -(C(S ∪ {p}) - c*)^2 / (2 sigma^2) ) * prior(p)
sigma controls how tightly the level set {C = c*} is enforced (sigma -> 0 gives the exact argmin). This is this
project's own design (no published inversion of the composite model was found); it uses the same exponential-family
energy form as Harrison & Pearce (2018, ISMIR)."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Callable

import hashlib

import numpy as np

from .checkpoint import Checkpoint


@dataclass(frozen=True)
class SampleResult:
    cents: float
    value: float
    reached: bool


@dataclass
class StreamResult:
    notes: list
    complete: bool


def _log_weights(values, target, sigma, log_prior=None):
    if sigma <= 0 or not np.isfinite(sigma):
        raise ValueError("sigma must be finite and > 0")
    z = (np.asarray(values, dtype=float) - target) / sigma
    lw = -0.5 * z * z
    if log_prior is not None:
        lw = lw + log_prior
    return lw


def sample_next(energy_fn: Callable, candidates_cents, target: float, sigma: float, rng, exclude=(),
                tolerance: float = 0.05, log_prior=None) -> SampleResult:
    cands = np.asarray(candidates_cents, dtype=float)
    vals = np.asarray(energy_fn(cands), dtype=float)
    if vals.shape != cands.shape:
        raise ValueError("energy_fn must return one value per candidate")
    if log_prior is not None:
        lp = np.asarray(log_prior, dtype=float)
        if np.isnan(lp).any() or np.isposinf(lp).any():
            raise ValueError("log_prior must not contain NaN or +inf (use -inf to exclude a candidate)")
    lw = _log_weights(np.where(np.isfinite(vals), vals, np.inf), target, sigma, log_prior)
    excl = np.asarray(list(exclude) if not isinstance(exclude, np.ndarray) else exclude, dtype=float)
    if excl.size:
        lw = np.where(np.isin(cands, excl), -np.inf, lw)
    if not np.isfinite(lw).any():
        raise ValueError("no admissible candidate")
    lw = lw - np.max(lw[np.isfinite(lw)])                 # log-sum-exp stabilisation
    w = np.exp(lw)
    cdf = np.cumsum(w)
    i = int(np.searchsorted(cdf, rng.random() * cdf[-1], side="right"))
    i = min(i, cands.size - 1)
    return SampleResult(float(cands[i]), float(vals[i]), bool(abs(vals[i] - target) <= tolerance))


def voice_leading_log_prior(cands, prev: float, weight: float, scale_cents: float) -> np.ndarray:
    """Log-prior that favours small melodic leaps: -weight * |candidate - prev| / scale_cents (Laplace in cents).
    With weight 1 and scale 200, a whole-tone step costs 1 nat and an octave costs 6."""
    return -weight * np.abs(np.asarray(cands, dtype=float) - prev) / scale_cents


def generate_stream(energy_for_state: Callable, candidates_cents, n_steps: int, target: float, sigma: float,
                    rng_seed: int, start=(), checkpoint: Checkpoint | None = None, checkpoint_every: int = 5,
                    max_steps_this_run: int | None = None, window: int | None = None,
                    min_separation_cents: float = 0.0, tolerance: float = 0.05,
                    novelty_weight: float = 0.0, novelty_memory: int = 8, novelty_width_cents: float = 25.0,
                    voice_leading_weight: float = 0.0, voice_leading_scale_cents: float = 200.0,
                    post_step: Callable | None = None, post_step_tag: str | None = None,
                    prior_fn: Callable | None = None, prior_tag: str | None = None,
                    energy_tag: str | None = None) -> StreamResult:
    """Generate n_steps notes, each chosen so that the consonance of the sounding notes stays near `target`.

    window: size of the sliding sonority. The chosen note is scored together with the last `window - 1` notes
    (incl. `start`), so exactly `window` notes sound at once; None = all notes accumulate.
    novelty_weight: >0 adds log-prior -novelty_weight * (#recent generated notes with the same pitch class within
    novelty_width_cents, among the last `novelty_memory` notes) to fight repetitive output (mode collapse).
    voice_leading_weight: >0 adds log-prior -w * |p - previous note| / voice_leading_scale_cents, so successive notes
    move by small intervals (the previous note is the last generated note, or the last `start` note at the first step).
    prior_fn: optional callable (state_tuple, history_tuple, candidates) -> log-prior array added to the candidate
    weights; `state` is the sliding window (last window-1 notes) and `history` all notes so far, start included. It
    must be deterministic. `prior_tag` must describe it (part of the checkpoint configuration).
    post_step: optional callable (state_tuple, cents, rng) -> cents applied to each chosen note before it is kept
    (for example Langevin refinement onto the level set). `post_step_tag` must describe it, because it is part of the
    checkpoint configuration; a post_step without a tag is refused. It must draw randomness only from `rng`.
    energy_tag: optional string identifying the energy function (model, timbre, reference pitch ...). It is part of the
    checkpoint configuration, so a checkpoint written under one model is refused under another. The candidates are
    fingerprinted by a SHA-256 of their bytes, so a reordered or altered candidate set is refused too.
    Resumable: with a Checkpoint, state (step, notes, RNG state, config) is saved every `checkpoint_every` steps and on
    interruption, and an identical call resumes bit-identically."""
    cands = np.asarray(candidates_cents, dtype=float)
    if not (np.isfinite(voice_leading_weight) and voice_leading_weight >= 0):
        raise ValueError("voice_leading_weight must be finite and >= 0")
    if not (np.isfinite(voice_leading_scale_cents) and voice_leading_scale_cents > 0):
        raise ValueError("voice_leading_scale_cents must be finite and > 0")
    if prior_fn is not None and not prior_tag:
        raise ValueError("prior_fn needs a prior_tag describing it (it is part of the checkpoint configuration)")
    if post_step is not None and not post_step_tag:
        raise ValueError("post_step needs a post_step_tag describing it (it is part of the checkpoint configuration)")
    config = {"n_steps": n_steps, "target": target, "sigma": sigma, "rng_seed": rng_seed, "start": [float(x) for x in start],
              "window": window, "min_sep": min_separation_cents, "nov": [novelty_weight, novelty_memory, novelty_width_cents], "n_cand": int(cands.size), "cand_sum": float(cands.sum()),
              "cand_sha": hashlib.sha256(np.ascontiguousarray(cands).tobytes()).hexdigest()}
    if voice_leading_weight > 0:
        config["vl"] = [voice_leading_weight, voice_leading_scale_cents]       # absent when off: old checkpoints stay valid
    if post_step is not None:
        config["post"] = post_step_tag
    if prior_fn is not None:
        config["prior"] = prior_tag
    if energy_tag is not None:
        config["energy"] = energy_tag
    rng = np.random.default_rng(rng_seed)
    notes: list = []
    step = 0
    if checkpoint is not None:
        saved = checkpoint.load()
        if saved is not None:
            if saved.get("config") != config:
                raise ValueError("checkpoint was written for a different configuration")
            notes, step = list(saved["notes"]), int(saved["step"])
            rng.bit_generator.state = saved["rng_state"]

    def save():
        if checkpoint is not None:
            checkpoint.save({"config": config, "step": step, "notes": notes, "rng_state": rng.bit_generator.state})

    done_this_run = 0
    while step < n_steps:
        if max_steps_this_run is not None and done_this_run >= max_steps_this_run:
            save()
            return StreamResult(notes, False)
        state = [float(x) for x in start] + notes
        if window is not None:
            state = state[-(window - 1):] if window > 1 else []
        excl = ()
        if min_separation_cents > 0 and state:
            near = np.any(np.abs(cands[:, None] - np.asarray(state)[None, :]) < min_separation_cents, axis=1)
            excl = cands[near]
        prior = None
        if novelty_weight > 0 and notes:
            recent = np.asarray(notes[-novelty_memory:])
            d = np.abs(np.mod(cands[:, None] - recent[None, :] + 600.0, 1200.0) - 600.0)
            prior = -novelty_weight * (d <= novelty_width_cents).sum(axis=1)
        if voice_leading_weight > 0:
            history = [float(x) for x in start] + notes
            if history:
                vl = voice_leading_log_prior(cands, history[-1], voice_leading_weight, voice_leading_scale_cents)
                prior = vl if prior is None else prior + vl
        if prior_fn is not None:
            extra = np.asarray(prior_fn(tuple(state), tuple([float(x) for x in start] + notes), cands), dtype=float)
            if extra.shape != cands.shape:
                raise ValueError("prior_fn must return one value per candidate")
            prior = extra if prior is None else prior + extra
        res = sample_next(energy_for_state(tuple(state)), cands, target, sigma, rng, exclude=excl, tolerance=tolerance,
                          log_prior=prior)
        cents = res.cents
        if post_step is not None:
            cents = float(post_step(tuple(state), cents, rng))
        notes.append(cents)
        step += 1
        done_this_run += 1
        if checkpoint is not None and step % checkpoint_every == 0:
            save()
    save()
    return StreamResult(notes, True)


def metropolis_chord(energy_fn: Callable, n_notes: int, grid_cents, target: float, sigma: float, n_steps: int, rng,
                     burn_in: int = 0) -> np.ndarray:
    """Metropolis sampler over whole chords (single-note independence proposals) targeting
    pi(chord) ∝ exp(-(C(chord) - target)^2 / (2 sigma^2)). Returns (n_steps, n_notes)."""
    grid = np.asarray(grid_cents, dtype=float)
    chord = rng.choice(grid, size=n_notes)
    logp = float(_log_weights([energy_fn(chord)], target, sigma)[0])
    out = np.empty((n_steps, n_notes))
    for t in range(burn_in + n_steps):
        i = int(rng.integers(n_notes))
        prop = chord.copy()
        prop[i] = grid[int(rng.integers(grid.size))]
        lp = float(_log_weights([energy_fn(prop)], target, sigma)[0])
        if np.log(rng.random()) < lp - logp:
            chord, logp = prop, lp
        if t >= burn_in:
            out[t - burn_in] = chord
    return out


def dyad_level_set(dyad_energy_fn: Callable, grid_cents, target: float, tol: float) -> np.ndarray:
    """Exact level set {interval on grid : |C - target| <= tol} (dyads: invert by lookup)."""
    grid = np.asarray(grid_cents, dtype=float)
    vals = np.asarray(dyad_energy_fn(grid), dtype=float)
    return grid[np.abs(vals - target) <= tol]
