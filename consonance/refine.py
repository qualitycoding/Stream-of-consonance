"""Continuous refinement of pitches onto the consonance level set {x : C(x) = c*} (the plan's "Langevin refinement").

Two tools, both working on a vector of pitches in cents with an optional mask of free coordinates:

* `project_to_level_set`: deterministic. Moves the free pitches by the minimum-norm step that brings C to the target
  (a damped Gauss-Newton step on the residual C - c*), with backtracking, bounds and a minimum pitch separation.
* `mala`: stochastic. Metropolis-adjusted Langevin sampling of pi(x) ∝ exp(-(C(x)-c*)^2 / (2 sigma^2)) over the free
  pitches. This is the same energy as the discrete sampler's, on continuous pitches, but without the discrete sampler's
  priors (novelty, voice leading, spectral): inside `ToneStreamGenerator` the chain starts from the discrete draw and runs
  a few steps, so the emitted note follows neither distribution exactly. The Metropolis correction uses the true C, so finite-difference gradients only affect efficiency, never
  correctness.

Gradients are central finite differences. C must be reasonably smooth: use `CompositeModel.score_smooth`, which leaves
out the corpus-familiarity step function (that term jumps at the 12-TET detection boundary and has no gradient)."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Callable

import numpy as np


@dataclass
class RefineResult:
    x: np.ndarray
    value: float
    converged: bool
    n_iter: int


@dataclass
class MalaResult:
    samples: np.ndarray        # (n_steps, n) state after each step (repeats when a proposal is rejected)
    accept_rate: float


def numerical_gradient(f: Callable, x, h: float = 1.0, idx=None) -> np.ndarray:
    """Central-difference gradient of scalar f at x; only the coordinates in `idx` (default all) are differentiated."""
    x = np.asarray(x, dtype=float)
    g = np.zeros_like(x)
    for i in (range(x.size) if idx is None else idx):
        xp, xm = x.copy(), x.copy()
        xp[i] += h
        xm[i] -= h
        g[i] = (float(f(xp)) - float(f(xm))) / (2.0 * h)
    return g


def _free_idx(free, n):
    idx = np.arange(n) if free is None else np.asarray(sorted(set(int(i) for i in free)), dtype=int)
    if idx.size == 0 or idx.min() < 0 or idx.max() >= n:
        raise ValueError("free must be a non-empty set of valid coordinate indices")
    return idx


def _feasible(x, bounds, min_separation) -> bool:
    if bounds is not None and (np.any(x < bounds[0]) or np.any(x > bounds[1])):
        return False
    if min_separation > 0 and x.size > 1:
        d = np.abs(x[:, None] - x[None, :])
        d[np.diag_indices(x.size)] = np.inf
        if np.any(d < min_separation):
            return False
    return True


def project_to_level_set(c_fn: Callable, x0, target: float, *, free=None, bounds=None, min_separation: float = 0.0,
                         max_iter: int = 50, tol: float = 1e-3, max_step: float = 50.0, grad_h: float = 1.0) -> RefineResult:
    """Move the free pitches (cents) so that |C - target| <= tol, by damped minimum-norm steps with backtracking.
    max_step caps the Euclidean move per iteration (cents). Never returns an infeasible point: if the start is
    feasible the result is feasible; `converged` is False when the target is out of reach inside the constraints."""
    x = np.array(x0, dtype=float)
    idx = _free_idx(free, x.size)
    v = float(c_fn(x))
    for it in range(max_iter):
        r = v - target
        if abs(r) <= tol:
            return RefineResult(x, v, True, it)
        g = numerical_gradient(c_fn, x, grad_h, idx)
        gg = float(g @ g)
        if gg == 0.0 or not np.isfinite(gg):
            return RefineResult(x, v, False, it)
        step = -r * g / gg
        norm = float(np.linalg.norm(step))
        if norm > max_step:
            step *= max_step / norm
        improved = False
        for _ in range(10):                                   # backtracking
            trial = x + step
            if bounds is not None:
                trial = np.clip(trial, bounds[0], bounds[1])
            if _feasible(trial, bounds, min_separation) and not np.array_equal(trial, x):
                tv = float(c_fn(trial))
                if abs(tv - target) < abs(r):
                    x, v, improved = trial, tv, True
                    break
            step = step * 0.5
        if not improved:                                      # gradient unreliable (kink): try single-coordinate moves
            best = None
            for i in idx:
                for d in (1.0, 2.0, 5.0, 10.0, 20.0):
                    for sgn in (-1.0, 1.0):
                        trial = x.copy()
                        trial[i] += sgn * d
                        if _feasible(trial, bounds, min_separation):
                            tv = float(c_fn(trial))
                            if abs(tv - target) < abs(r) and (best is None or abs(tv - target) < abs(best[1] - target)):
                                best = (trial, tv)
            if best is None:
                return RefineResult(x, v, abs(v - target) <= tol, it)
            x, v = best
    return RefineResult(x, v, abs(v - target) <= tol, max_iter)


def mala(c_fn: Callable, x0, target: float, sigma: float, *, n_steps: int, h: float, rng, free=None, bounds=None,
         min_separation: float = 0.0, grad_h: float = 1.0) -> MalaResult:
    """Metropolis-adjusted Langevin chain for pi(x) ∝ exp(-U), U = (C(x)-target)^2 / (2 sigma^2), on the free pitches,
    restricted to the feasible region (bounds, minimum separation). Proposal: x' = x - (h^2/2) grad U + h xi.
    h (cents) sets the step: keep h^2 * |grad C|^2 / sigma^2 well below 4 or nearly every proposal is rejected."""
    if not (np.isfinite(sigma) and sigma > 0):
        raise ValueError("sigma must be finite and > 0")
    if not (np.isfinite(h) and h > 0):
        raise ValueError("h must be finite and > 0")
    x = np.array(x0, dtype=float)
    idx = _free_idx(free, x.size)
    if not _feasible(x, bounds, min_separation):
        raise ValueError("starting point violates bounds or minimum separation")

    def potential_and_grad(z):
        c = float(c_fn(z))
        grad = (c - target) / sigma ** 2 * numerical_gradient(c_fn, z, grad_h, idx)
        return 0.5 * ((c - target) / sigma) ** 2, grad

    u, g = potential_and_grad(x)
    out = np.empty((n_steps, x.size))
    accepted = 0
    for t in range(n_steps):
        prop = x.copy()
        prop[idx] = x[idx] - 0.5 * h * h * g[idx] + h * rng.standard_normal(idx.size)
        if _feasible(prop, bounds, min_separation):
            u2, g2 = potential_and_grad(prop)
            fwd = -np.sum((prop[idx] - x[idx] + 0.5 * h * h * g[idx]) ** 2) / (2 * h * h)
            rev = -np.sum((x[idx] - prop[idx] + 0.5 * h * h * g2[idx]) ** 2) / (2 * h * h)
            if np.log(rng.random()) < (u - u2) + (rev - fwd):
                x, u, g = prop, u2, g2
                accepted += 1
        else:
            rng.random()                                      # keep the RNG stream aligned with feasible proposals
        out[t] = x
    return MalaResult(out, accepted / max(n_steps, 1))
