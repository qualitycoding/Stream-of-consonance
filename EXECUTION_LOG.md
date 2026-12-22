
# v3.9 addendum execution (2026-11-02)

| Step | Attempt | Result | Commit / evidence |
|---|---|---|---|
| S-ADD-000 | 1 | pass | see commits on `impl-v39-addendum-20261102` |
| S-ADD-001 | 1 | pass | see commits on `impl-v39-addendum-20261102` |
| S-ADD-010 | 1 | pass | see commits on `impl-v39-addendum-20261102` |
| S-ADD-020 | 1 | pass | see commits on `impl-v39-addendum-20261102` |
| S-ADD-030 | 1 | pass | see commits on `impl-v39-addendum-20261102` |
| S-ADD-040 | 1 | pass | see commits on `impl-v39-addendum-20261102` |
| S-ADD-050 | 1 | pass | see commits on `impl-v39-addendum-20261102` |
| S-ADD-060 | 1 | pass | see commits on `impl-v39-addendum-20261102` |
| S-ADD-070 | 1 | pass | see commits on `impl-v39-addendum-20261102` |
| S-ADD-080 | 1 | pass | see commits on `impl-v39-addendum-20261102` |
| S-ADD-090 | 1 | pass | see commits on `impl-v39-addendum-20261102` |
| S-ADD-100 | 1 | pass | see commits on `impl-v39-addendum-20261102` |
| S-ADD-090 | 1 | pass | verifier exit 0 |
| S-ADD-100 | 1 | pass | remote SHA verified |

## Outstanding-issues pass (2026-11-29, branch `fix/outstanding-20261129`)
Packaging fixed; `pitchgrid.py` merged into `pitchset.py`; frozen regression tranche R2 added; `ValidityWarning`;
`consonance/diversity.py` and `docs/S6_DIVERSITY_DESIGN.md` (D-910); CI workflow (not yet run on GitHub); run-branch
lessons and knowledge brought onto this branch (a British-English lesson already existed in the store, so none was added); G-003 wording reconciled; README and report counts corrected.

## Voice leading and Langevin refinement (2026-11-29, branch `feat/voice-leading-langevin`)
Voice-leading prior and post-step hook in the sampler; `consonance/refine.py`; generator `refine`; `familiarity_mode="off"`;
frozen tranche R3 (34 tests); comparison script and `docs/VOICE_LEADING_REFINEMENT.md`; S6 note, README and report updated.

## Golden-value comparison with R incon (2026-11-29, branch `feat/golden-spectral-review`)
Real R model run; two departures found and fixed (D-913); frozen tranche R4; calibration documents regenerated.

Spectral-distance term (2026-11-29): `consonance/spectral.py`, `prior_fn` hook, tranche R5, `docs/SPECTRAL_DISTANCE.md`.

Opus review (2026-11-29): `reviews/OPUS_REVIEW.md`; fixes and tranche R6 (20 tests), D-915, risk register updated, gate closed.

Listening-test tooling (2026-11-29): stimuli, page, analysis, power simulation, tranche R7, D-916. The test itself awaits human listeners.

## Listening study run and closed with exceptions (2026-12-22, branch `feat/listening-test`)
Five listeners (no more candidates; protocol minimum 20 unreachable, D-917). 7 of 9 conditions pass the pre-registered
slope rule; inharmonic/31-EDO and inharmonic/just fail and stay outside the validated domain. Verdict NOT ACCEPTED
per the registered rule; study closed complete-with-exceptions (D-917), validated-domain claim scoped to the seven
passing conditions, treated as preliminary. Results recorded in `listening/results-2026-12-22.md`; protocol status
updated. Listener JSONs not committed (anonymous, held locally).

## Familiarity tolerance numerical margin (2026-12-22, branch `feat/familiarity-tolerance-margin`)
`consonance/familiarity.py`: `TOLERANCE_MARGIN_CENTS = 1e-9` added to the detection cutoff (D-918) so exact-boundary
chords are classified identically by vectorised numpy and scalar C++ log2 (needed for VST port T-011 cross-language
stream identity). No test files changed; frozen manifests verify OK; R incon golden comparisons 36/36 pass.
