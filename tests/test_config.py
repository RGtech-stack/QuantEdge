from datetime import date

import pytest
from pydantic import ValidationError

from quantedge.config import (
    CostComponent,
    CostConfig,
    DataWindow,
    GSTConfig,
    PreRegistration,
)


def test_unverified_costs_raise():
    with pytest.raises(ValidationError):
        CostConfig(
            as_of=None,
            buy=[],
            sell=[],
            gst=GSTConfig(rate=0.18, applies_to=["brokerage"], source="test"),
        )


def test_extra_key_rejected():
    with pytest.raises(ValidationError):
        CostConfig.model_validate({"buy": [], "sell": [], "gst": {}, "unknown": True})


def test_buy_and_sell_costs_are_asymmetric():
    cost = CostConfig(
        as_of=date(2026, 1, 1),
        buy=[CostComponent(name="stamp_duty", rate_bps=10, source="test")],
        sell=[CostComponent(name="stt_delivery", rate_bps=0, source="test")],
        gst=GSTConfig(rate=0.18, applies_to=["brokerage"], source="test"),
    )
    assert cost.buy_cost_inr(100_000) == pytest.approx(100.0)
    assert cost.sell_cost_inr(100_000) == pytest.approx(0.0)


def test_gst_applies_only_to_configured_charges():
    cost = CostConfig(
        as_of=date(2026, 1, 1),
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


def test_flat_brokerage_is_per_order():
    cost = CostConfig(
        as_of=date(2026, 1, 1),
        buy=[
            CostComponent(
                name="brokerage",
                flat_inr=20,
                minimum_inr=2,
                maximum_inr=100,
                source="test",
            ),
        ],
        sell=[
            CostComponent(name="stt_delivery", rate_bps=0, source="test"),
        ],
        gst=GSTConfig(rate=0.18, applies_to=["brokerage"], source="test"),
    )
    assert cost.buy_cost_inr(1_000, order_count=2) == pytest.approx(47.2)


def test_placeholder_source_is_rejected():
    with pytest.raises(ValidationError):
        CostComponent(name="brokerage", rate_bps=10, source="TODO: official source")


def test_preregistration_blanks_allowed_but_numbers_must_be_positive():
    prereg = PreRegistration.model_validate(
        {
            "selection_date": None,
            "benchmark_basis": None,
            "slippage_bps": None,
            "stamp_duty_state": None,
            "portfolio_capital_inr": None,
            "trial_budget": {"benchmark": 3, "linear": 12, "lightgbm": 8},
            "grid_linear": [],
            "grid_lightgbm": [],
        }
    )
    assert prereg.selection_date is None
    with pytest.raises(ValidationError):
        PreRegistration.model_validate(
            {
                "slippage_bps": -1,
                "trial_budget": {},
                "grid_linear": [],
                "grid_lightgbm": [],
            }
        )


def test_bad_date_order():
    with pytest.raises(ValidationError):
        DataWindow(
            start=date(2022, 1, 1),
            end=date(2025, 1, 1),
            validation_end=date(2026, 1, 1),
            benchmark_ticker="^NSEI",
        )
