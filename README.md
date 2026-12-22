# Stream-of-consonance

Reversible consonance model & consonance-targeted tone streams (Python package `consonance`).

Scores chords with the Harrison & Pearce (2020) composite model (Hutchinson-Knopoff roughness + pitch-class harmonicity
+ corpus familiarity) and *inverts* it by conditional sampling: given a target consonance c*, pick each new tone so the
sounding sonority stays near c*.

```python
from consonance.generator import ToneStreamGenerator

g = ToneStreamGenerator(pitch_mode="standard")     # 1 — only standard notes (A, C#, ...)
g = ToneStreamGenerator(pitch_mode="free")         # 2 — any frequency that fits (JI, microtonal, 1-cent grid)
res, scores = g.generate(target=1.6, n_steps=24, seed=7, start=(0.0, 700.0))
notes_hz = g.hz(res.notes)
```

## Pitch mode (the switch)
| `pitch_mode` | what it allows | tuning knobs |
|---|---|---|
| `"standard"` | only equal-tempered scale notes | `edo` (12 by default; 31, 19, ... work), `offset_cents` |
| `"free"` | any frequency on a fine cent grid — just intonation and arbitrary microtonal pitches | `resolution_cents` (1.0), or `snap_to=JUST_INTERVALS_CENTS` for a JI lattice |

Both modes feed the same sampler, so accuracy is comparable (docs/PITCH_MODES.md); standard mode with 25 candidates
per 2 octaves is coarser but still lands within ±0.25 of the target 92–100% of the time. Low-level use:
`pitchset.candidate_cents(mode, low, high, ...)` builds the candidate array, `sampler.generate_stream` consumes it.
- `sigma` = how tightly the level set {C = c*} is enforced (score units). `window` = notes sounding together.
- Whole-chord sampling: `sampler.metropolis_chord`; dyads: exact lookup `sampler.dyad_level_set`.
- Resumable runs: pass `Checkpoint(path)`; interrupted runs resume bit-identically.
- Demo audio: `python examples/generate_demo.py` (rendered in `examples/out/`: standard vs free vs JI at several targets).

## Voice leading and refinement
- `voice_leading_weight` (default 0; try 1; above 2 accuracy starts to suffer) favours small leaps between successive notes. `voice_leading_scale_cents` (200) sets the cost scale.
- `refine="project"` (or `"mala"`) moves each newly chosen note off the grid onto the target consonance. It needs
  `pitch_mode="free"` and `familiarity_mode="off"`; see docs/S6_DIVERSITY_DESIGN.md and docs/VOICE_LEADING_REFINEMENT.md.
  `"mala"` samples the model's energy on continuous pitches but ignores the novelty, voice-leading and spectral priors, so inside the
  generator it is a short refinement chain started from the discrete draw, not a sample from the discrete sampler's distribution.
  Start notes closer than `min_separation_cents` are refused when refining.
- `spectral_weight` (default 0; collapse at 40 and above; 20 is already near the collapse threshold, so treat 5 to 15 as the safe range) favours keeping the pitch-class content close to the previous sonority; see docs/SPECTRAL_DISTANCE.md.
- Low level: `consonance.refine.project_to_level_set` and `consonance.refine.mala`.

## Setup

Needs Python 3.10 or later and `numpy`. Install with `pip install .` (add `[dev]` for the test tools), or run from the
repository root with `pip install numpy pytest`.

Run tests: `sh scripts/verify_frozen.sh && python -m pytest`. There are 200 tests. 173 are frozen: the original 42, listed in
`tests/FROZEN.sha256`, 8 regression tests in `tests/FROZEN-R2.sha256`, 34 voice-leading and refinement tests in
`tests/FROZEN-R3.sha256`, and 76 golden-value tests against R incon in `tests/FROZEN-R4.sha256`, and 13 spectral-distance tests in `tests/FROZEN-R5.sha256`. The other 27 (pitch modes, validity warnings, diversity) are ordinary tests that may change. See tests/FROZEN.md.
Calibration: `python scripts/calibration_report.py docs` -> docs/CALIBRATION.md (novelty 1.5; set `NOVELTY=0` to see the effect of no novelty prior); `python scripts/compare_pitch_modes.py docs` -> docs/PITCH_MODES.md.
Diversity thresholds for judging mode collapse: docs/S6_DIVERSITY_DESIGN.md.

Outside the model's fitted domain (inharmonic or non-default timbres, non-12-TET pitches) the generator emits a
`ValidityWarning`; scores there are an extrapolation. Pass `warn_validity=False` to silence it, and read
`generator.validity_notes` for the reasons.

**Scale:** score = the published regression output (about -0.7 to 3.1; higher = more consonant). It is *model*-consonance
fitted to Western listeners' ratings of 12-TET chords, not a guarantee of perceived consonance for other tunings or
timbres (see IMPLEMENTATION_REPORT.md, docs/LISTENING_PROTOCOL.md). Attribution: NOTICE.

Licence: Apache-2.0 (see LICENSE). Third-party attribution for the incon/hrep formulas and Billboard chord counts (MIT): NOTICE.

## Known discontinuities and model identity
- The corpus-familiarity term is a step: a chord within `familiarity_tolerance_cents` (default 20) of a 12-TET chord type takes that
  type's corpus log-probability, otherwise the neutral value. The score can jump by up to about 0.8 for a 0.2-cent change at the
  boundary. Use a smaller tolerance (for example 1) for a less jagged free-mode landscape, or `familiarity_mode="off"`. The R
  reference returns NA for non-integer pitches, so the 20-cent window is this package's own choice.
- `score_smooth` (used by refinement) jumps by about 0.05 where two notes share a pitch class exactly (an octave), because the
  harmonicity term de-duplicates pitch classes, and by a smaller amount in roughness where partials coincide.
- A checkpoint records the model (timbre, reference pitch, familiarity mode and tolerance, weights, candidate set); resuming
  under a different model is refused.

## Listening test (tooling only)
`listening/` holds a browser page, 48 stimuli and a manifest; `scripts/analyse_listening.py` applies the pre-registered analysis (install
with `pip install .[listening]`). The test has **not** been run: it needs 30 or more listeners. See docs/LISTENING_PROTOCOL.md.
