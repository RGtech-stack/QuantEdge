import pytest

from quantedge.costs.india import (
    BrokerageRule,
    CostRates,
    buy_cost_inr,
    sell_cost_inr,
)

TEST = CostRates(
    brokerage=BrokerageRule(percent=0.001, flat_inr=20.0, combine="lower"),
    exchange=0.0001,
    sebi=0.000001,
    stt_buy=0.001,
    stt_sell=0.001,
    stamp_buy=0.00015,
    ipft=0.000001,
    gst=0.18,
    gst_applies_to_ipft=False,
    dp_flat_inr_per_sell=20.0,
    dp_gst_applies=True,
)


def test_buy_has_stamp_and_no_dp():
    notional = 100_000.0
    base = 20 + 10 + 0.1 + 0.1 + 0.18 * 30.1 + 100 + 15
    assert buy_cost_inr(notional, TEST) == pytest.approx(base)


def test_sell_has_dp_and_no_stamp():
    notional = 100_000.0
    base = 20 + 10 + 0.1 + 0.1 + 0.18 * 30.1 + 100 + 20 + 3.6
    assert sell_cost_inr(notional, TEST) == pytest.approx(base)


def test_unverified_rate_refuses():
    bad = CostRates(
        **{
            **TEST.__dict__,
            "exchange": None,
        }
    )
    with pytest.raises(ValueError, match="exchange"):
        buy_cost_inr(100_000.0, bad)


def test_small_order_pays_more_bps_on_flat_fee():
    small = buy_cost_inr(10_000.0, TEST) / 10_000.0
    large = buy_cost_inr(1_000_000.0, TEST) / 1_000_000.0
    assert small > large
