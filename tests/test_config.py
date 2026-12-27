from datetime import date

import pytest
from pydantic import ValidationError

from quantedge.config import CostComponent, CostConfig, DataWindow, GSTConfig


def test_unverified_costs_raise():
    with pytest.raises(ValidationError):
        CostConfig(
            as_of=None,
            slippage_bps=5,
            buy=[],
            sell=[],
            gst=GSTConfig(rate=0.18, applies_to=["brokerage"], source="test"),
        )


def test_extra_key_rejected():
    with pytest.raises(ValidationError):
        CostConfig.model_validate(
            {"slippage_bps": 5, "buy": [], "sell": [], "gst": {}, "unknown": True}
        )


def test_buy_and_sell_costs_are_asymmetric():
    cost = CostConfig(
        as_of=date(2026, 1, 1),
        slippage_bps=5,
        buy=[CostComponent(name="stamp_duty", rate_bps=10, source="test")],
        sell=[CostComponent(name="stt_delivery", rate_bps=0, source="test")],
        gst=GSTConfig(rate=0.18, applies_to=["brokerage"], source="test"),
    )
    assert cost.buy_cost_inr(100_000) == pytest.approx(100.0)
    assert cost.sell_cost_inr(100_000) == pytest.approx(0.0)


def test_gst_applies_only_to_configured_charges():
    cost = CostConfig(
        as_of=date(2026, 1, 1),
        slippage_bps=5,
        buy=[
            CostComponent(name="brokerage", rate_bps=10, source="test"),
            CostComponent(name="stamp_duty", rate_bps=10, source="test"),
        ],
        sell=[
            CostComponent(name="stt_delivery", rate_bps=10, source="test"),
        ],
        gst=GSTConfig(
            rate=0.18,
            applies_to=["brokerage"],
            source="test",
        ),
    )
    assert cost.buy_cost_inr(100_000) == pytest.approx(218.0)


def test_flat_brokerage_respects_minimum():
    cost = CostConfig(
        as_of=date(2026, 1, 1),
        slippage_bps=5,
        buy=[
            CostComponent(
                name="brokerage",
                flat_inr=10,
                minimum_inr=20,
                source="test",
            ),
        ],
        sell=[
            CostComponent(name="stt_delivery", rate_bps=0, source="test"),
        ],
        gst=GSTConfig(rate=0.18, applies_to=["brokerage"], source="test"),
    )
    assert cost.buy_cost_inr(1_000) == pytest.approx(23.6)


def test_placeholder_source_is_rejected():
    with pytest.raises(ValidationError):
        CostComponent(name="brokerage", rate_bps=10, source="TODO: official source")


def test_bad_date_order():
    with pytest.raises(ValidationError):
        DataWindow(
            start=date(2022, 1, 1),
            end=date(2025, 1, 1),
            validation_end=date(2026, 1, 1),
            benchmark_ticker="^NSEI",
        )
