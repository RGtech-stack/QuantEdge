from __future__ import annotations

import numpy as np
import pandas as pd


def cash_weights(index: pd.DatetimeIndex) -> pd.DataFrame:
    return pd.DataFrame(index=index, data={})


def equal_weight_monthly(close: pd.DataFrame) -> pd.DataFrame:
    month_end = close.resample("ME").last().index
    weights = pd.DataFrame(0.0, index=close.index, columns=close.columns)
    for date in month_end:
        available = month_end[month_end <= date]
        if len(available) == 0:
            continue
        i = close.index.get_indexer([date], method="pad")[0]
        if i >= 0:
            present = close.iloc[i].notna().to_numpy()
            n = int(present.sum())
            if n:
                weights.iloc[i, present] = 1.0 / n
    weights = weights.replace(0.0, float("nan")).ffill().fillna(0.0)
    return weights


def monthly_equal_weights(close: pd.DataFrame) -> pd.DataFrame:
    """Set equal weights on month-end dates among tickers with a price that day."""
    month_ends = close.index.to_series().groupby(close.index.to_period("M")).max()
    weights = pd.DataFrame(np.nan, index=close.index, columns=close.columns)
    for date in month_ends:
        live = close.loc[date].notna().astype(float)
        count = live.sum()
        weights.loc[date] = live / count if count > 0 else 0.0
    return weights.ffill().fillna(0.0)
