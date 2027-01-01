from __future__ import annotations

import pandas as pd

from quantedge.config import CostConfig


def run_backtest(
    close: pd.DataFrame,
    target_weights: pd.DataFrame,
    cost_bps_one_way: float = 0.0,
    slippage_bps: float = 0.0,
    cost_config: CostConfig | None = None,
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
        if cost_config is None:
            cost.iloc[i] = (
                turnover.iloc[i] * (cost_bps_one_way + slippage_bps) / 10_000.0
            )
        else:
            buy_count = int((weight_changes.iloc[i] > 0).sum())
            sell_count = int((weight_changes.iloc[i] < 0).sum())
            buy_value = nav * buy_fraction.iloc[i]
            sell_value = nav * sell_fraction.iloc[i]
            cost_inr = cost_config.buy_cost_inr(
                buy_value,
                capital_inr=portfolio_value_inr,
                order_count=buy_count,
            ) + cost_config.sell_cost_inr(
                sell_value,
                capital_inr=portfolio_value_inr,
                order_count=sell_count,
            )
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
