import pandas as pd
import pytest

from quantedge.labels.triple_barrier import triple_barrier


def series(values):
    idx = pd.bdate_range("2020-01-01", periods=len(values))
    return pd.Series(values, index=idx, dtype=float)


def test_upper_barrier_hit_first():
    s = series([100, 101, 103, 99, 98])
    out = triple_barrier(s, s.index[:1], pt=0.02, sl=0.05, max_days=4)
    assert out.iloc[0]["label"] == 1
    assert out.iloc[0]["end_pos"] == 2


def test_lower_barrier_hit_first():
    s = series([100, 99, 94, 110, 120])
    out = triple_barrier(s, s.index[:1], pt=0.10, sl=0.05, max_days=4)
    assert out.iloc[0]["label"] == -1
    assert out.iloc[0]["end_pos"] == 2


def test_vertical_barrier_uses_sign():
    s = series([100, 100.5, 101, 101.5, 102])
    out = triple_barrier(s, s.index[:1], pt=0.05, sl=0.05, max_days=3)
    assert out.iloc[0]["label"] == 1
    assert out.iloc[0]["end_pos"] == 3


def test_invalid_barriers_rejected():
    s = series([100, 101])
    with pytest.raises(ValueError):
        triple_barrier(s, s.index[:1], pt=0.0, sl=0.05, max_days=2)
