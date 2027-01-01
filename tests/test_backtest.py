import pandas as pd
import pytest

from quantedge.backtest.engine import run_backtest


def test_hand_computed_round_trip():
    idx = pd.bdate_range("2020-01-01", periods=3)
    close = pd.DataFrame({"A": [100.0, 110.0, 99.0]}, index=idx)
    weights = pd.DataFrame({"A": [1.0, 0.0, 0.0]}, index=idx)
    out = run_backtest(
        close,
        weights,
        trade_cost=lambda side, notional, scrips: notional * 10 / 10_000,
        slippage_bps=0,
    )
    assert out["gross"].iloc[1] == pytest.approx(0.10)
    assert out["cost"].iloc[1] == pytest.approx(0.001)
    assert out["net"].iloc[1] == pytest.approx(0.099)
    assert out["gross"].iloc[2] == pytest.approx(0.0)
    assert out["net"].iloc[2] == pytest.approx(-0.001)


def test_rejects_negative_weights():
    idx = pd.bdate_range("2020-01-01", periods=2)
    close = pd.DataFrame({"A": [1.0, 1.0]}, index=idx)
    with pytest.raises(ValueError):
        run_backtest(close, pd.DataFrame({"A": [-0.5, 0.0]}, index=idx))


def test_stamp_duty_changes_buy_only():
    idx = pd.bdate_range("2020-01-01", periods=3)
    close = pd.DataFrame({"A": [100.0, 110.0, 99.0]}, index=idx)
    weights = pd.DataFrame({"A": [1.0, 0.0, 0.0]}, index=idx)

    def stamp_only(side, notional, scrips):
        return notional * 0.001 if side == "buy" else 0.0

    out = run_backtest(close, weights, trade_cost=stamp_only)
    assert out["cost"].iloc[1] == pytest.approx(0.001)
    assert out["cost"].iloc[2] == pytest.approx(0.0)
