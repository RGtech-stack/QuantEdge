from __future__ import annotations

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
