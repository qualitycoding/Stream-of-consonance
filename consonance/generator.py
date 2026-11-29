"""One-call front end: pick a pitch mode, a target consonance, and generate a stream of tones."""
from __future__ import annotations
from dataclasses import dataclass, field

import numpy as np

from .composite import CompositeModel, ValidityWarning  # noqa: F401  (re-exported for filters)
from .pitchset import PitchMode, candidate_cents, describe
from .refine import mala, project_to_level_set
from .spectral import spectral_distance_with_candidates
from .sampler import generate_stream
from .timbre import Timbre, harmonic_timbre


@dataclass
class ToneStreamGenerator:
    """Generate tones whose sounding sonority tracks a target consonance value.

    pitch_mode: "standard" (only 12-TET notes: A, C#, ...) or "free" (any frequency on a fine cent grid — just
    intonation, microtonal, anything). Pass `edo` to change the standard scale, or `snap_to` (e.g.
    pitchset.JUST_INTERVALS_CENTS) to restrict free mode to a just-intonation lattice."""
    pitch_mode: str = PitchMode.STANDARD
    timbre: Timbre = field(default_factory=lambda: harmonic_timbre(11, 1.0))
    ref_hz: float = 220.0
    low_cents: float = -600.0
    high_cents: float = 1800.0
    edo: int = 12
    resolution_cents: float = 1.0
    offset_cents: float = 0.0
    snap_to: object = None
    window: int = 4
    sigma: float = 0.1
    min_separation_cents: float = 30.0
    novelty_weight: float = 1.5
    voice_leading_weight: float = 0.0          # >0 favours small leaps between successive notes (nats per leap_scale)
    voice_leading_scale_cents: float = 200.0
    spectral_weight: float = 0.0               # >0 favours candidates that keep the pitch-class spectrum close to the previous sonority
    refine: str = "none"                       # "none" | "project" | "mala": continuous refinement of each chosen note (free mode only)
    refine_tol: float = 0.01                   # project: stop when |C - target| <= tol (smooth score)
    refine_max_step: float = 20.0              # project: largest move per iteration, cents
    refine_mala_steps: int = 20                # mala: chain length per note
    refine_h: float = 2.0                      # mala: step scale, cents
    familiarity_mode: str = "drop"
    familiarity_tolerance_cents: float = 20.0  # 12-TET detection window of the familiarity step (D-915); smaller = less jagged
    warn_validity: bool = True   # emit ValidityWarning when the setup is outside the model's fitted domain

    def __post_init__(self):
        self.pitch_mode = PitchMode.coerce(self.pitch_mode)
        self.model = CompositeModel(self.timbre, familiarity_mode=self.familiarity_mode,
                                    familiarity_tolerance_cents=self.familiarity_tolerance_cents)
        self.candidates = candidate_cents(self.pitch_mode, self.low_cents, self.high_cents, edo=self.edo,
                                          resolution_cents=self.resolution_cents, offset_cents=self.offset_cents,
                                          snap_to=self.snap_to)
        if self.candidates.size == 0:
            raise ValueError("no candidate pitches in the requested range")
        if not (np.isfinite(self.spectral_weight) and self.spectral_weight >= 0):
            raise ValueError("spectral_weight must be finite and >= 0")
        if self.refine not in ("none", "project", "mala"):
            raise ValueError("refine must be 'none', 'project' or 'mala'")
        if self.refine != "none" and self.familiarity_mode != "off":
            raise ValueError("refinement targets the smooth score; set familiarity_mode='off' so the sampler scores "
                             "the same quantity (the familiarity term is a step function that refinement cannot follow)")
        if self.refine != "none" and self.pitch_mode is PitchMode.STANDARD:
            raise ValueError("refinement moves notes off the standard note set; use pitch_mode='free'")
        self.validity_notes = self.model.validity_notes(twelve_tet_only=self._twelve_tet_only())
        if self.warn_validity:
            self.model.warn_if_outside_domain(twelve_tet_only=self._twelve_tet_only())

    def _twelve_tet_only(self) -> bool:
        """True when every candidate is a 12-TET note (relative to a reference that is itself 12-TET)."""
        return bool(np.allclose(np.mod(self.candidates, 100.0), 0.0, atol=1e-6))

    # -- helpers --------------------------------------------------------------------------------------------
    def hz(self, cents) -> np.ndarray:
        return self.ref_hz * 2.0 ** (np.asarray(cents, dtype=float) / 1200.0)

    def description(self) -> str:
        return f"{describe(self.pitch_mode, edo=self.edo, resolution_cents=self.resolution_cents, snap_to=self.snap_to)}, {self.candidates.size} candidates"

    def score(self, cents) -> float:
        return self.model.score(self.hz(cents))

    def _energy_for_state(self, state):
        held = self.hz(list(state)) if len(state) else np.empty(0)
        return lambda c: self.model.score_with_candidates(held, self.hz(c))

    def _smooth(self, cents_vec) -> float:
        return self.model.score_smooth(self.hz(cents_vec))

    def refine_note(self, held_cents, cents: float, target: float, rng=None) -> float:
        """Refine one note (the last coordinate) against the notes already sounding, using the smooth score.
        Returns the refined pitch in cents; the held notes never move."""
        if self.refine == "none":
            return float(cents)
        x0 = np.array([float(c) for c in held_cents] + [float(cents)])
        free = [x0.size - 1]
        bounds = (self.low_cents, self.high_cents)
        if self.refine == "project":
            r = project_to_level_set(self._smooth, x0, target, free=free, bounds=bounds,
                                     min_separation=self.min_separation_cents, tol=self.refine_tol,
                                     max_step=self.refine_max_step)
            return float(r.x[-1])
        if rng is None:
            raise ValueError("refine='mala' needs an rng")
        res = mala(self._smooth, x0, target, self.sigma, n_steps=self.refine_mala_steps, h=self.refine_h, rng=rng,
                   free=free, bounds=bounds, min_separation=self.min_separation_cents)
        return float(res.samples[-1, -1])

    def _spectral_prior(self, state, history, cands):
        """-spectral_weight * distance(previous sonority, state + candidate); sonorities are the last `window` notes."""
        if not history:
            return np.zeros(len(cands))
        prev = list(history)[-self.window:]
        return -self.spectral_weight * spectral_distance_with_candidates(prev, list(state), cands, self.timbre)

    def _energy_tag(self) -> str:
        """Identity of everything that defines the energy function; part of the checkpoint configuration."""
        import hashlib
        import json
        m = self.model
        spec = {"ratios": [float(x) for x in self.timbre.ratios], "amps": [float(x) for x in self.timbre.amps],
                "ref_hz": self.ref_hz, "mode": m.familiarity_mode, "tol": m.familiarity_tolerance_cents,
                "max_hz": m.max_hz, "snap": m.snap_partials, "weights": sorted(vars(m.weights).items())}
        return "E:" + hashlib.sha256(json.dumps(spec, sort_keys=True).encode()).hexdigest()[:16]

    def _post_step_for(self, target: float):
        if self.refine == "none":
            return None, None
        tag = f"{self.refine}:{self.refine_tol}:{self.refine_max_step}:{self.refine_mala_steps}:{self.refine_h}"
        return (lambda state, cents, rng: self.refine_note(state, cents, target, rng)), tag

    # -- generation -----------------------------------------------------------------------------------------
    def generate(self, target: float, n_steps: int = 24, seed: int = 0, start=(0.0,), checkpoint=None,
                 checkpoint_every: int = 5, max_steps_this_run: int | None = None, tolerance: float = 0.25):
        """Returns (StreamResult, realised score after each note)."""
        if self.refine != "none":
            near = [(a, b) for i, a in enumerate(start) for b in list(start)[i + 1:]
                    if abs(float(a) - float(b)) < self.min_separation_cents]
            if near:
                raise ValueError(f"start notes {near[0]} are closer than min_separation_cents="
                                 f"{self.min_separation_cents}; refinement cannot keep them apart")
        post_step, post_tag = self._post_step_for(target)
        res = generate_stream(self._energy_for_state, self.candidates, n_steps, target, self.sigma, seed,
                              start=start, checkpoint=checkpoint, checkpoint_every=checkpoint_every,
                              max_steps_this_run=max_steps_this_run, window=self.window,
                              min_separation_cents=self.min_separation_cents, tolerance=tolerance,
                              novelty_weight=self.novelty_weight,
                              voice_leading_weight=self.voice_leading_weight,
                              voice_leading_scale_cents=self.voice_leading_scale_cents,
                              post_step=post_step, post_step_tag=post_tag, energy_tag=self._energy_tag(),
                              prior_fn=self._spectral_prior if self.spectral_weight > 0 else None,
                              prior_tag=f"spectral:{self.spectral_weight}:{self.window}" if self.spectral_weight > 0 else None)
        state, scores = [float(x) for x in start], []
        for n in res.notes:
            state = (state + [n])[-self.window:]
            scores.append(self.score(state))
        return res, scores
