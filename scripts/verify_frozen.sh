#!/bin/sh
# Fails if any frozen test file was modified. Run from the repo root before pytest.
# FROZEN.sha256    = original tranche (generation-time freeze).
# FROZEN-R7.sha256 = listening-test design, audio and analysis tests, plus the manifest and stimuli they check.
# FROZEN-R6.sha256 = regression and documentation tests answering the Opus review (reviews/OPUS_REVIEW.md).
# FROZEN-R5.sha256 = spectral-distance tranche.
# FROZEN-R4.sha256 = golden values from R incon and the tests that use them.
# FROZEN-R3.sha256 = voice-leading and Langevin-refinement tranche (written before the implementation; see FROZEN.md).
# FROZEN-R2.sha256 = regression tranche added for defects R-1 (window off-by-one) and R-2 (checkpoint rotation).
set -e
sha256sum -c tests/FROZEN.sha256
sha256sum -c tests/FROZEN-R2.sha256
sha256sum -c tests/FROZEN-R3.sha256
sha256sum -c tests/FROZEN-R4.sha256
sha256sum -c tests/FROZEN-R5.sha256
sha256sum -c tests/FROZEN-R6.sha256
sha256sum -c tests/FROZEN-R7.sha256
