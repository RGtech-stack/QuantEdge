from __future__ import annotations

from collections.abc import Callable
from typing import Literal

import pandas as pd

TradeCost = Callable[[Literal["buy", "sell"], float, int], float]


def run_backtest(
    close: pd.DataFrame,
    target_weights: pd.DataFrame,
    trade_cost: TradeCost | None = None,
    slippage_bps: float = 0.0,
    portfolio_value_inr: float = 1.0,
) -> pd.DataFrame:
    if (target_weights < 0).any().any():
        raise ValueError("long-only backtester: weights must be non-negative")
    if (target_weights.sum(axis=1) > 1 + 1e-9).any():
        raise ValueError("weights must sum to at most 1")
    if (target_weights.gt(0) & close.isna()).any().any():
        raise ValueError("cannot hold a ticker with no price")

    rets = close.pct_change().fillna(0.0)
    held = target_weights.shift(1).fillna(0.0)
    gross = (held * rets).sum(axis=1)
    weight_changes = held.diff()
    weight_changes.iloc[0] = held.iloc[0]
    buy_fraction = weight_changes.clip(lower=0).sum(axis=1)
    sell_fraction = (-weight_changes.clip(upper=0)).sum(axis=1)
    turnover = buy_fraction + sell_fraction

    cost = pd.Series(0.0, index=close.index)
    nav = portfolio_value_inr
    net = gross.copy()
    for i, date in enumerate(close.index):
        buy_count = int((weight_changes.iloc[i] > 0).sum())
        sell_count = int((weight_changes.iloc[i] < 0).sum())
        buy_value = nav * buy_fraction.iloc[i]
        sell_value = nav * sell_fraction.iloc[i]
        cost_inr = 0.0
        if trade_cost is not None:
            if buy_count:
                cost_inr += trade_cost("buy", buy_value, buy_count)
            if sell_count:
                cost_inr += trade_cost("sell", sell_value, sell_count)
        slippage_inr = (
            nav
            * (buy_fraction.iloc[i] + sell_fraction.iloc[i])
            * slippage_bps
            / 10_000.0
        )
        cost.iloc[i] = (cost_inr + slippage_inr) / nav
        net.iloc[i] = gross.iloc[i] - cost.iloc[i]
        nav *= 1.0 + net.iloc[i]
    return pd.DataFrame(
        {"gross": gross, "cost": cost, "net": net, "turnover": turnover}
    )
