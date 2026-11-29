# S6 design note: diversity thresholds, sequential terms and refinement

Closes the gap recorded in PLAN.md (risk R7: "diversity metric threshold unspecified"). Written retrospectively,
after S7 was implemented; that ordering departs from the plan and is recorded in `DEVIATIONS.md` (D-910).
Review status: the Opus review (reviews/OPUS_REVIEW.md, D-915) read this note and found the thresholds used outside their derivation setting; caveats added where that happens. It did not independently re-derive the thresholds.

## Metrics
Over one stream of N generated notes, with pitch classes binned to quarter tones (24 bins of 50 cents):

| metric | definition |
|---|---|
| `distinct_pcs` | number of non-empty bins |
| `max_pc_share` | notes in the busiest bin / N |

Implemented in `consonance/diversity.py`; `scripts/calibration_report.py` uses the same code.

## Thresholds (numeric, fixed here)
A stream of at least 20 notes is **collapsed** if `distinct_pcs < 8` or `max_pc_share > 0.35`.
Shorter streams are never judged.

Basis (calibration run, re-measured on 2026-11-29 after the incon-parity fixes (D-913); window 4, novelty weight 1.5, 30 notes, 3 seeds, 5-cent grid):

| target c* | distinct pcs | max share | collapsed |
|---|---|---|---|
| 0.4 to 1.6 | 15.3 to 20.0 | 9% to 16% | 0% |
| 2.0 | 13.0 | 14% | 0% |
| 2.4 | 5.7 | 38% | 100% |

The thresholds sit in the gap between the worst healthy row (13 pcs, 16%) and the collapsed row (5.7 pcs, 38%). The share threshold is close to the collapsed row.
The share threshold was chosen after seeing that data (D-910). The first probe that motivated the note (error 0.079 to 0.135) is not backed by a stored artefact.
They are provisional: three seeds and one configuration cannot show where the boundary lies inside the gap.
Re-derive them if the window, timbre, grid or novelty weight changes.

## Usage rule
- Report `is_collapsed` in every calibration run. A target whose streams collapse is outside the usable range for that
  configuration, whatever its mean error.
- Four-note sonorities reach about 2.0 at best by random search (p95 1.29), so targets near 2.4 are unreachable
  as sustained sonorities. Prefer targets at or below 2.0, or a smaller window, for varied output.

## Sequential terms
**Voice leading: implemented.** A log-prior `-w * |p - previous note| / scale` (Laplace in cents, default scale 200)
added to the candidate weights through the sampler's existing `log_prior` path, so the energy contract of the original
frozen tests is untouched and `w = 0` reproduces the earlier streams exactly. Measured (free mode, 10-cent grid, three
seeds, 20 notes, `docs/VOICE_LEADING_REFINEMENT.md`): mean leap falls from about 820 to 200 cents at `w = 1` and 140
at `w = 2` for target 0.8, and from about 920 to 360 and 310 for target 1.6, with no collapsed streams. At `w = 1`
realised-score error is essentially unchanged (0.079 to 0.073 and 0.076 to 0.080). At `w = 2` it rises somewhat at
target 1.6 (0.076 to 0.114) and distinct pitch classes fall from 15.7 to 12.7. Default stays `w = 0`; about 1 is a
sensible choice when smooth melodic motion matters. Three seeds and one configuration, so these are indications.

**Spectral distance between successive sonorities: implemented** (`consonance/spectral.py`, `spectral_weight`). The distance is
1 minus the cosine similarity of the smoothed pitch-class spectra of the previous sonority (last `window` notes) and the new
one, so it is 0 when the pitch-class sets coincide, whatever the octaves. The prior is `-spectral_weight * distance`. It
complements voice leading: an octave jump is a large leap with zero spectral distance. Measured in `docs/SPECTRAL_DISTANCE.md`
(free mode, 3 seeds, 24 notes, window 3): weight 10 lowers the mean distance from about 0.29 to 0.23 and weight 20 to about 0.11,
with accuracy unchanged and distinct pitch classes falling from 17 to 9 to 11. **Weights of 40 and above collapse the stream**
(distance near 0, 3 distinct pitch classes, 100% collapsed): continuity beats variety. Default 0; useful range roughly 5 to 20,
and it needs watching with the collapse check. The sampler gains a generic `prior_fn` hook (with a checkpointed `prior_tag`) for
terms like this one.

## Langevin refinement
**Implemented** in `consonance/refine.py`, for free pitch mode only (it moves notes off any grid):
- `project_to_level_set`: deterministic damped minimum-norm Gauss-Newton step onto {C = c*}, with backtracking, a
  single-coordinate fallback at kinks, bounds and minimum separation. Reports `converged`; it can stall in a local
  minimum of C that lies above the target, which is a property of the landscape, not a bug.
- `mala`: Metropolis-adjusted Langevin sampler for the same distribution the discrete sampler approximates, with
  continuous pitches. The correction uses the true score, so finite-difference gradients cannot bias it.
- The generator applies it to each newly chosen note (`refine="project"` or `"mala"`), holding the other notes fixed.

Design consequence: refinement needs a score it can follow. The corpus-familiarity term is a step function (a chord
within 20 cents of a 12-TET type gets a corpus value, otherwise a constant), so refining against the smooth score while
the sampler targets the stepped one made the realised error *worse* in the first probe (full-score error 0.079 to 0.135
at target 0.8). The generator therefore refuses `refine` unless `familiarity_mode="off"`, which uses the constant for
every chord. With it, projection cuts realised error about 2 to 3 times (0.102 to 0.043 at 0.8; 0.088 to 0.027 at 1.6).
Cost: the familiarity term is gone from the score in that configuration, which `ValidityWarning` states.
