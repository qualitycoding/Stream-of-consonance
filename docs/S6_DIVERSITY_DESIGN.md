# S6 design note: diversity thresholds and sequential terms

Closes the gap recorded in PLAN.md (risk R7: "diversity metric threshold unspecified"). Written retrospectively,
after S7 was implemented; that ordering departs from the plan and is recorded in `DEVIATIONS.md` (D-910).
Review status: same-author only. The plan's approval of this note (now an Opus review, D-911) has not happened.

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

Basis (calibration run, window 4, novelty weight 1.5, 30 notes, 3 seeds, 5-cent grid):

| target c* | distinct pcs | max share | collapsed |
|---|---|---|---|
| 0.4 to 1.6 | 15.3 to 20.0 | 10% to 14% | 0% |
| 2.0 | 13.0 | 17% | 0% |
| 2.4 | 4.3 | 43% | 100% |

The thresholds sit in the gap between the worst healthy row (13 pcs, 17%) and the collapsed row (4.3 pcs, 43%).
They are provisional: three seeds and one configuration cannot show where the boundary lies inside the gap.
Re-derive them if the window, timbre, grid or novelty weight changes.

## Usage rule
- Report `is_collapsed` in every calibration run. A target whose streams collapse is outside the usable range for that
  configuration, whatever its mean error.
- Four-note sonorities reach about 2.0 at best by random search (p95 1.29), so targets near 2.4 are unreachable
  as sustained sonorities. Prefer targets at or below 2.0, or a smaller window, for varied output.

## Sequential terms (voice-leading, spectral distance)
Not implemented. Each note is scored only against the sounding window, so nothing penalises large leaps or
abrupt timbral change between sonorities. Adding a sequential term would change the energy `C(S ∪ p)` used by the
frozen sampler tests' contract, so it needs a new design and a new freeze. Candidate form, untested:
`log_prior -= lambda * |p - previous note|` in cents, which the existing `log_prior` argument of `sample_next`
could carry without touching the sampler. Open.
