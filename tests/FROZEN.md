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
