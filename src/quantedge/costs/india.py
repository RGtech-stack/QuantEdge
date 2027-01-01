from __future__ import annotations

from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class BrokerageRule:
    percent: float | None = None
    flat_inr: float | None = None
    combine: Literal["lower", "higher"] = "lower"
    min_inr: float = 0.0
    max_inr: float | None = None


@dataclass(frozen=True)
class CostRates:
    brokerage: BrokerageRule
    exchange: float | None
    sebi: float | None
    stt_buy: float | None
    stt_sell: float | None
    stamp_buy: float | None
    ipft: float | None
    gst: float | None
    gst_applies_to_ipft: bool
    dp_flat_inr_per_sell: float | None
    dp_gst_applies: bool

    def assert_verified(self) -> None:
        for name, value in vars(self).items():
            if name not in ("gst_applies_to_ipft", "dp_gst_applies") and value is None:
                raise ValueError(f"cost field {name} is not verified")
            if name == "brokerage" and (
                value.percent is None and value.flat_inr is None
            ):
                raise ValueError("brokerage rule has neither percent nor flat fee")


def brokerage_inr(notional: float, rule: BrokerageRule) -> float:
    if notional < 0:
        raise ValueError("notional must be non-negative")
    candidates: list[float] = []
    if rule.flat_inr is not None:
        candidates.append(rule.flat_inr)
    if rule.percent is not None:
        candidates.append(rule.percent * notional)
    if not candidates:
        raise ValueError("brokerage rule has neither percent nor flat fee")
    fee = min(candidates) if rule.combine == "lower" else max(candidates)
    fee = max(fee, rule.min_inr)
    if rule.max_inr is not None:
        fee = min(fee, rule.max_inr)
    return fee


def _gst_base(
    brokerage: float,
    exchange: float,
    sebi: float,
    ipft: float,
    rates: CostRates,
) -> float:
    base = brokerage + exchange + sebi
    if rates.gst_applies_to_ipft:
        base += ipft
    return base


def buy_cost_inr(notional: float, rates: CostRates) -> float:
    if notional < 0:
        raise ValueError("notional must be non-negative")
    rates.assert_verified()
    brokerage = brokerage_inr(notional, rates.brokerage)
    exchange = (rates.exchange or 0.0) * notional
    sebi = (rates.sebi or 0.0) * notional
    ipft = (rates.ipft or 0.0) * notional
    gst = (rates.gst or 0.0) * _gst_base(brokerage, exchange, sebi, ipft, rates)
    stt = (rates.stt_buy or 0.0) * notional
    stamp = (rates.stamp_buy or 0.0) * notional
    return brokerage + exchange + sebi + ipft + gst + stt + stamp


def sell_cost_inr(
    notional: float,
    rates: CostRates,
    scrips: int = 1,
) -> float:
    if notional < 0:
        raise ValueError("notional must be non-negative")
    if scrips < 1:
        raise ValueError("scrips must be at least 1")
    rates.assert_verified()
    brokerage = brokerage_inr(notional, rates.brokerage)
    exchange = (rates.exchange or 0.0) * notional
    sebi = (rates.sebi or 0.0) * notional
    ipft = (rates.ipft or 0.0) * notional
    gst = (rates.gst or 0.0) * _gst_base(brokerage, exchange, sebi, ipft, rates)
    stt = (rates.stt_sell or 0.0) * notional
    dp = (rates.dp_flat_inr_per_sell or 0.0) * scrips
    dp_gst = (rates.gst or 0.0) * dp if rates.dp_gst_applies else 0.0
    return brokerage + exchange + sebi + ipft + gst + stt + dp + dp_gst
