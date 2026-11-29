#!/bin/sh
# Fails if any frozen test file was modified. Run from the repo root before pytest.
# FROZEN.sha256    = original tranche (generation-time freeze).
# FROZEN-R3.sha256 = voice-leading and Langevin-refinement tranche (written before the implementation; see FROZEN.md).
# FROZEN-R2.sha256 = regression tranche added for defects R-1 (window off-by-one) and R-2 (checkpoint rotation).
set -e
sha256sum -c tests/FROZEN.sha256
sha256sum -c tests/FROZEN-R2.sha256
sha256sum -c tests/FROZEN-R3.sha256
