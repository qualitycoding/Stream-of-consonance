# FROZEN (tranche R2) — do not modify; hashes in tests/FROZEN-R2.sha256 (see tests/FROZEN.md).
# Regression tests for two defects fixed after the first freeze:
#   R-1  generate_stream scored window+1 notes (off-by-one in the sliding sonority).
#   R-2  Checkpoint.save could rotate a corrupt current file over the good backup.
import json
import numpy as np
import pytest
from consonance.checkpoint import Checkpoint
from consonance.sampler import generate_stream

GRID = np.arange(0, 1201, dtype=float)


def _recording_efs(seen):
    def efs(state):
        seen.append(tuple(state))
        return lambda c: np.asarray(c, dtype=float) / 100.0
    return efs


@pytest.mark.parametrize("window", [1, 2, 3, 5])
def test_window_means_exactly_that_many_notes_sound(window):
    seen = []
    generate_stream(_recording_efs(seen), GRID, n_steps=12, target=5.0, sigma=0.1, rng_seed=7,
                    start=(0.0, 400.0, 700.0, 900.0), window=window)
    # candidate + remembered notes == window, so the remembered state never exceeds window-1 notes
    assert max(len(s) for s in seen) == window - 1
    assert all(len(s) == window - 1 for s in seen)          # start has 4 notes, so the state is always full


def test_window_state_is_the_most_recent_notes():
    seen = []
    res = generate_stream(_recording_efs(seen), GRID, n_steps=6, target=5.0, sigma=0.1, rng_seed=7,
                          start=(111.0,), window=3)
    history = [111.0] + res.notes
    for i, s in enumerate(seen):
        assert list(s) == history[max(0, i - 1): i + 1][-2:]


def test_without_window_all_notes_accumulate():
    seen = []
    generate_stream(_recording_efs(seen), GRID, n_steps=5, target=5.0, sigma=0.1, rng_seed=7, start=(0.0,))
    assert [len(s) for s in seen] == [1, 2, 3, 4, 5]


def test_save_over_corrupt_current_keeps_good_backup(tmp_path):
    p = tmp_path / "state.json"
    ck = Checkpoint(str(p))
    ck.save({"step": 1})
    ck.save({"step": 2})                                     # current = 2, backup = 1
    p.write_text("{not json")                                # current corrupted
    ck.save({"step": 3})                                     # must NOT rotate the corrupt file over backup
    bak = json.loads((tmp_path / "state.json.bak").read_text())
    assert bak["step"] == 1
    assert Checkpoint(str(p)).load()["step"] == 3


def test_save_over_corrupt_current_without_backup_still_writes(tmp_path):
    p = tmp_path / "state.json"
    p.write_text("garbage")
    ck = Checkpoint(str(p))
    ck.save({"step": 9})
    assert ck.load()["step"] == 9
