# FROZEN TEST SUITE
Status: FROZEN at generation time. Implementing agents must NOT modify, skip, xfail, deselect, or adapt any file listed in FROZEN.sha256.
Reset Rule: if a test is judged invalid, halt, reopen the protocol, and re-run from Phase 0 (new generation branch).
Verify integrity: `sha256sum -c tests/FROZEN.sha256` (run from repo root). Expected initial state is RED (ModuleNotFoundError: consonance) — that is TDD, not a defect.
Design rule used: assertions are literature orderings, exact linear/analytic identities, or seeded statistical bounds derived analytically — no unvalidated magic numbers except the one performance budget (test_operational.py, marked `perf`).

## Tranche R2 (regression tests, frozen 2026-11-29)
`tests/test_regressions.py` (hashes in `FROZEN-R2.sha256`) covers two post-freeze defects: R-1 `generate_stream` window
off-by-one and R-2 checkpoint rotation of a corrupt file over the good backup. Verified to fail against the pre-fix
code by mutation (restoring each bug turns it red) and pass on the fixed code. The original tranche and its hashes
are unchanged. `scripts/verify_frozen.sh` checks both manifests.

## Tranche R3 (voice leading and Langevin refinement, frozen 2026-11-29)
`tests/test_voice_leading.py` and `tests/test_langevin.py` (hashes in `FROZEN-R3.sha256`). The analytic and toy-model
tests were written before the implementation and failed first (ImportError). Three parameters in them were corrected
before the freeze because my own test setup was wrong, not the code: the minimum-separation case now uses a
reachable-in-principle but constraint-limited target, the 2-D chain step is h = 3 (h = 15 is outside the stability
limit h^2 |grad C|^2 / sigma^2 < 4), and the generator-level separation check reads the generated stream instead of
feeding infeasible starts. The real-model thresholds were set after probes and leave wide margins (see the comments
in the files). Mutation checks: dropping the Metropolis proposal correction or accepting every proposal fails the
Gaussian test; ignoring minimum separation fails the separation test.

## Tranche R4 (golden values from R incon, frozen 2026-11-29)
`tests/test_golden_incon.py` and `tests/golden/incon_reference.csv` (hashes in `FROZEN-R4.sha256`). The oracle is external:
real output of the R packages incon and hrep. The tests were written after the comparison had shown the two departures from
the published model (see D-913), so they pin the fixed behaviour. Mutation checks: turning off partial merging fails 10 tests;
turning off pitch-class de-duplication fails 9.

## Tranche R5 (spectral distance, frozen 2026-11-29)
`tests/test_spectral_distance.py` (hashes in `FROZEN-R5.sha256`). Unit tests were written first and failed (ImportError); the
generator-level thresholds were set after probes (see the comments in the file). Mutation check: replacing the spectral prior by
zeros fails the generator tests.

## Tranche R6 (answers to the Opus review, frozen 2026-11-29)
`tests/test_review_r6.py` (hash in `FROZEN-R6.sha256`). The tests were written after reading the review and failed against
the code before the fixes (11 of 20 red; the other 9 pin behaviour that was already correct, such as the tight sampler bound, state-dependent
resume, and continuity away from coincident pitch classes). Mutation checks: dropping the energy tag from the checkpoint configuration fails 4 tests;
widening the sampler sigma by 15% fails the 3 tight-distribution tests (the original loose test still passes it, which is review finding 5);
letting an unsupported-schema file rotate over the backup fails its test. Two tests deliberately pin documented limitations (a score jump of about 0.05 at an exact
octave in `score_smooth`; the familiarity step of about 0.8 at the detection tolerance, D-915) so that fixing them later forces the documentation to be updated.

## Tranche R7 (listening-test tooling, frozen 2026-11-29)
`tests/test_listening_design.py`, `test_listening_audio.py`, `test_listening_analysis.py`, `listening/manifest.json` and the 48 stimuli
(hashes in `FROZEN-R7.sha256`). The three test files were written before any of the code in `consonance/listening/` existed; the manifest
tests then ran against the manifest built by `scripts/build_listening_test.py`. One wording mismatch between a test and a message
("headphone" against "headphones") was fixed in the code, not the test. Before the freeze I added one test for a gap that a mutation
check exposed (acceptance by positive slope rather than by the interval excluding zero passed every test). Mutation checks: accepting on
the slope sign fails the new test; a 0.5 critical value in the interval fails the Type I error test; replacing the level normalisation
fails four audio tests. `tests/test_listening_page.py` (headless Chromium, skipped without playwright) is not frozen; flipping the rating
buttons to enabled-before-listening fails it. **No human has listened to any stimulus**; these tests establish that the tooling is correct,
not that the model matches perception.
