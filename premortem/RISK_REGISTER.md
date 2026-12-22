
## v3.9 addendum risk round (2026-11-02)

| Risk | Severity | Mitigation | Status |
|---|---|---|---|
| No independent fresh-context review (D-906) | High | Recorded substitution; independent review scheduled before product execution resumes | Open |
| CI-dependent checks (mutation pricing/floor, matrix jobs) not locally executable (D-905) | Medium | CI is the authoritative venue; estimates labelled; post-conditions gate in CI | Open |
| Lesson/knowledge store push pending G-003 sign-off | Low | Bundle fallback documented; does not block amendment completion | Closed: pushed after sign-off (GATE-G-003.md) |

Pre-mortem rounds repeated to zero Critical risks; the High risk is retained
honestly with owner and mitigation.

## Update 2026-11-29 (after the Opus review)

R1 to R12 of PLAN.md were revisited. Status changes and new risks:

| Risk | Severity | Mitigation | Status |
|---|---|---|---|
| R5 (round 2): "familiarity handled by the discrete grid" | Medium | Not delivered as written: refinement requires `familiarity_mode="off"` and is free-mode only (D-912) | Open, disclosed |
| R10: precompute off-thread | Medium | Not delivered; offline only. About 0.53 s per note in free mode with a 1-cent grid after harmonicity was made to evaluate each pitch class once | Open |
| R13: checkpoint resumes under a different model | High | `energy_tag` and candidate SHA-256 in the checkpoint configuration; tests in R6 | Closed |
| R14: score discontinuities (familiarity step, pitch-class duplicates) mislead gradient or level-set methods | Medium | `familiarity_tolerance_cents`, `familiarity_mode="off"`, documentation, tests pinning the known jumps | Open, documented |
| R15: scripts and documents drift apart (calibration default) | Medium | Script default now equals the committed setting; README states it | Mitigated |
| R16: conclusions rest on 3 seeds and one configuration, and thresholds were set after probes | Medium | Disclosed in S6 note, D-910 and the derived documents; no re-derivation done | Open |
| R17: listening test not done, so no perceptual validity claim | High | Tooling built and tested (D-916); the test needs 30 or more human listeners and has not been run (`docs/LISTENING_PROTOCOL.md`); every document says model-consonance, not perceptual | Open |
| R18: the listening test is underpowered at the protocol's 20 listeners, so a failing condition could be noise | Medium | Power simulation in the protocol: recruit 30 or more | Open |
| R19: model scores for the inharmonic and stretched timbres are an extrapolation (weights fitted on harmonic tones), and the percussive stimulus decays while the model scores a steady spectrum | Medium | Disclosed in the protocol; the test is designed to find exactly this | Open |
