# DEVIATIONS — v3.9 addendum amendment

**Repository:** `qualitycoding/Stream-of-consonance` — 2026-11-02.

1. **Source-tip drift (D-901).** Planning source branch tip `352f41790a91648dba17a50a8f4584731338ae4a` is the
   rollout phase's addendum publication commit, a direct child of audited
   `9c8e5e10f467d695c31914034f4b6c4e265a6179`. The implementation branch descends from the tip; nothing newer
   was overwritten.
2. **Git transport unavailable (D-905).** `github.com:443` git transport is
   blocked from this sandbox; all reads used `codeload` tarballs and all
   commits/pushes used the authenticated GitHub Git database API. Remote SHAs
   were verified after every push via the refs API. The addendum's
   push-and-verify cadence is preserved in substance.
3. **No local build/test/mutation execution (D-905).** Estimates in
   `reviews/MUTATION.md` and the CI matrix are marked as estimates pending the
   first CI run; no unrun check is reported as passed.
4. **No fresh-context reviewer (D-906).** Cold read and adversarial review
   recorded as same-author substitutions with High risk, per S-ADD-090.
5. **Learning-store push deferred (superseded).** The v3.9 round left G-003 pending. It was signed off afterwards:
   lessons went to `qualitycoding/Lessons` (`e937197`) and knowledge to `qualitycoding/knowledge` (`16e9227`); see
   `GATE-G-003.md`. The `Lessons` repository has since gained entries from other work, so this repository's `lessons/` folder is a snapshot of the 11 lessons from this run, not the live store.

6. **D-910 — S6 design note written after S7 (2026-11-29).** `docs/S6_DIVERSITY_DESIGN.md` fixes the diversity thresholds
   the plan required before S7. It was written afterwards, from calibration data, and has no review yet (the reviewer is now Opus, D-911).
   Thresholds are provisional.
7. **D-911 — Review model changed to Opus (2026-11-29).** The owner set the GATE and design-note review tier to Opus,
   replacing the Mythos/Fable review the plan required. The plan's tier hierarchy (PLAN.md line 10) is unchanged; Opus
   sits below Fable and Mythos in it, so the plan's reasons for reserving those tiers (architecture and pre-mortem
   review) are knowingly set aside by this decision. The review itself has not been performed.
8. **D-912 — voice leading and refinement added after the plan's S7 (2026-11-29).** Written test-first: the analytic tests
   failed before the code. Real-model thresholds were set after probes, three test parameters of mine were corrected
   before the freeze (listed in `tests/FROZEN.md`), and one design change followed a probe: refinement requires
   `familiarity_mode="off"` because the familiarity step function made refinement raise the realised error. The
   spectral-distance term in the plan's S6 row is still not implemented. No review has happened (the reviewer is Opus, D-911).
9. **D-913 — scoring corrected to match the published implementation (2026-11-29).** A comparison with the real R
   incon/hrep code (golden values, `tests/golden/`) showed two departures: coincident partials unmerged in the roughness, and
   octave doublings counted twice in harmonicity. Fixed in `consonance/interference.py` and `consonance/harmonicity.py`. This
   changes scores for chords with octave relations (up to 0.08), so the calibration tables were regenerated. The frozen tests
   were not contradicted (all still pass); they simply did not cover it. R was installed from apt, incon/hrep/abcR built from
   source, and two unused CRAN packages (`hht`, `numbers`) replaced by empty stand-ins because CRAN is unreachable here.
10. **D-914 — spectral-distance term added (2026-11-29).** Test-first for the unit tests; generator thresholds from probes. It closes the last
   unimplemented part of the plan's S6 row. Its useful range is narrow (collapse at weights of 40 and above), recorded in
   `docs/SPECTRAL_DISTANCE.md`. Reviewed by Opus: see D-915.
11. **D-915 — Opus review answered (2026-11-29).** The review (`reviews/OPUS_REVIEW.md`) found a checkpoint-identity defect (fixed), a calibration-script
   default that did not reproduce the committed table (fixed), a sampler test too loose to see a 15% error (new tight test in tranche R6; the original frozen
   test is unchanged), and two score discontinuities. The default 12-TET detection tolerance of 20 cents is **kept**, because changing it alters every calibration
   table and no golden test covers it; instead `familiarity_tolerance_cents` is exposed and the jump (about 0.8) and the 0.05 jump in `score_smooth`
   are documented and pinned by tests that must be updated if the model is made continuous. Speed (review finding 7): the reviewer blamed the familiarity loop; profiling shows the harmonicity spectra dominate, now evaluated once per distinct pitch class (about 20% faster). Tranche R6 was written after reading the review, which is a departure from writing tests before the review; recorded here.
12. **D-916 — listening-test tooling built; the test itself not run (2026-11-29).** It needs 20 or more human listeners, which I cannot supply.
   Built and tested: stimulus design, audio, a browser page, the pre-registered analysis and a power simulation (tranche R7). Deviations from the
   original protocol, all made from model scores before any listener existed: per-condition targets adapted to each condition's attainable range
   (the fixed targets are unreachable in several conditions); the stretch of the stretched timbre set at h^1.005 after 1.03 proved to leave almost
   nothing above a score of 0.6; anchors rated as well as shown; a headphone check, volume step and optional training question added. The protocol's
   20 listeners gives a joint chance of about 0.6 of passing the nine-condition rule even if every slope were 0.8, so 30 or more are advised. The
   tests of tranche R7 were written before the code; the manifest tests were run against a manifest built afterwards, and one test was added after a
   mutation check showed a gap.

13. **D-917 — listening study run and closed with exceptions (2026-12-22).** Only five listeners could be recruited
    (protocol minimum 20, advised 30+), so the power premise of the pre-registered acceptance rule is void; no further
    candidates exist. Result (`listening/results-2026-12-22.md`): 7 of 9 conditions pass the slope rule — all harmonic
    and stretched conditions across all three tunings; inharmonic/31-EDO (slope 0.472, 95% CI −0.378..1.323) and
    inharmonic/just (slope 0.321, CI −0.196..0.839) fail, as the analysis report marks them, outside the validated domain.
    Pooled within-condition slope 1.511 (1.173..1.849); anchors ordered as expected. Owner decision: the study is
    closed as complete-with-exceptions. The acceptance gate is NOT marked passed; the validated-domain claim is scoped
    to the seven passing conditions and treated as preliminary (n=5 is under the protocol minimum); downstream
    documentation must not claim validation in the two failing conditions.

14. **D-918 — numerical margin on the familiarity 20-cent detection cutoff (2026-12-22).** `familiarity.py` now tests
    `deviation > tolerance_cents + TOLERANCE_MARGIN_CENTS` with `TOLERANCE_MARGIN_CENTS = 1e-9` instead of a bare
    `> tolerance_cents`. Reason: intervals at mathematically exact 20.0 cents deviate by ~1e-13 cents depending on
    vectorised-numpy versus scalar-libm `log2` rounding, so the discrete boundary flipped between the Python oracle and
    the C++ VST port (and between CPUs), breaking VST test T-011's exact stream reproduction. A 1e-9-cent margin is
    far below perception and ~7,000 times above the rounding noise; tested over all 29,337 candidate evaluations of
    the VST stream fixtures it gave 0 disagreements between vectorised numpy and scalar `math.log2`. Behaviour is
    unchanged for every chord more than 1e-9 cents from the boundary (D-915's pinned step-size test at 19.9/20.1 cents
    is unaffected; R incon golden tests 36/36 pass; frozen manifests verify unchanged).
