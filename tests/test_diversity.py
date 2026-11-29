# NOT part of the frozen suite (added after the freeze).
import numpy as np
import pytest
from consonance.diversity import diversity_metrics, is_collapsed


def test_metrics_on_known_streams():
    assert diversity_metrics([0.0] * 10) == {"distinct_pcs": 1, "max_pc_share": 1.0}
    m = diversity_metrics(np.arange(0, 1200, 50.0))
    assert m["distinct_pcs"] == 24 and m["max_pc_share"] == pytest.approx(1 / 24)


def test_octave_equivalence():
    assert diversity_metrics([0.0, 1200.0, -1200.0])["distinct_pcs"] == 1


def test_collapse_detection_thresholds():
    assert is_collapsed([0.0, 700.0] * 15)                       # two pitch classes
    assert not is_collapsed(np.arange(30) * 100.0)               # 12 distinct, even share
    assert not is_collapsed([0.0] * 10)                          # too short to judge
    mostly_c = [0.0] * 12 + list(np.arange(18) * 100.0 + 50.0)   # one class holds 40%
    assert is_collapsed(mostly_c)


def test_empty_rejected():
    with pytest.raises(ValueError):
        diversity_metrics([])
