# Independent Opus review (fresh context, read-only)

Scope: plan, pre-mortem, code, tests and documentation at commit b8f8f66. The reviewer changed no file and ran the test suite
(200 passed) and `scripts/verify_frozen.sh` (all OK). Verdict: **accept with conditions**. The scoring core matches the R reference
(golden tests pass); the discrete sampler and the MALA kernel are correct Metropolis-Hastings samplers (mutation checks by the
reviewer: flipping the proposal correction fails the Gaussian test; removing the checkpoint configuration check fails 3 tests).

## Findings and dispositions

| # | Severity | Finding | Verified by | Disposition |
|---|---|---|---|---|
| 1 | High | Checkpoint resume accepted a different model (timbre, `ref_hz`, familiarity mode) and different candidate sets with the same sum | ran | **Fixed.** `energy_tag` in the checkpoint configuration (built by the generator from timbre, reference pitch, familiarity mode and tolerance, `max_hz`, `snap_partials`, weights); candidates fingerprinted by SHA-256. Tests in R6 |
| 2 | Medium | Familiarity step moves the score by up to 0.79 for a 0.2-cent change (20-cent tolerance) | ran | **Mitigated, default kept.** `familiarity_tolerance_cents` exposed; jump documented in README and pinned by a test; D-915 |
| 3 | Medium | `score_smooth` docstring claimed continuity; jump of about 0.05 at exact pitch-class duplicates | ran | **Docstring corrected**, README note, test pinning the limitation. Not made continuous |
| 4 | Medium | `calibration_report.py` defaulted to novelty 0, not the committed 1.5 | ran | **Fixed** (default 1.5; README states it). Noted: novelty costs some accuracy at high targets |
| 5 | Medium | Sampler distribution test too loose (15% sigma error passed) | ran | **Fixed by a new tight test** in R6 (the frozen original is untouched); verified to fail with the 15% mutation |
| 6 | Low | Refinement misbehaved when start notes were closer than `min_separation` | ran | **Fixed**: the generator refuses such a start when refining |
| 7 | Low | About 0.85 s per note in free mode; Python loop over candidates in the familiarity lookup | ran | **Diagnosis corrected, partly fixed**: profiling shows about 75% of the time is in the harmonicity pitch-class spectra, not the familiarity loop. Harmonicity now evaluates each distinct pitch class once (agrees to 1e-15), about 20% faster (0.67 to 0.53 s per note). Still offline-only |
| 8 | Medium | Collapse thresholds reused outside the setting they were derived for | read | **Caveat added** to both documents; the "useful range 5 to 20" narrowed to 5 to 15 |
| 9 | Medium | MALA claim overstated ("exactly the distribution the discrete sampler approximates") | read | **Rephrased** in `refine.py` and README |
| 10 | Medium | Risk register not updated for later changes | read | **Updated** (`premortem/RISK_REGISTER.md`) |
| 11 | Medium | Test gaps: state-dependent resume, different-model resume, score continuity | read | **Added** in R6 |
| 12 | Low | NaN from `log_prior` silently picks the last candidate | read | **Fixed**: NaN and +inf rejected, -inf excludes |
| 13 | Low | Fixed `.tmp` name in checkpoint save; old-schema file rotated over a good backup | read | **Fixed**: unique temporary file; backup preserved. Tests in R6 |

Stale documentation items found by the reviewer (report finding 5 and header count) are corrected. The S6 note's first probe
(error 0.079 to 0.135) has no stored artefact; the note now says so.

## Not done
The listening test; real-time speed; changing the default 20-cent tolerance. The reviewer's attribution of the slowness to the familiarity loop was a read-only inference and was wrong.
Findings 8 and 10 were taken from reading, not from running, and the dispositions for them are edits to text, not tests.
