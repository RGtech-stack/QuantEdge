from __future__ import annotations

import numpy as np
import pandas as pd


def triple_barrier(
    close: pd.Series,
    events: pd.DatetimeIndex,
    pt: float,
    sl: float,
    max_days: int,
) -> pd.DataFrame:
    if not (pt > 0 and sl > 0 and max_days >= 1):
        raise ValueError("pt and sl must be positive and max_days at least 1")
    idx = close.index
    rows = []
    for t0 in events:
        i0 = idx.get_loc(t0)
        p0 = close.iloc[i0]
        end = min(i0 + max_days, len(close) - 1)
        hit = None
        for j in range(i0 + 1, end + 1):
            r = close.iloc[j] / p0 - 1.0
            if r >= pt:
                hit = (1, j)
                break
            if r <= -sl:
                hit = (-1, j)
                break
        if hit is None:
            r_end = close.iloc[end] / p0 - 1.0
            label, j = int(np.sign(r_end)), end
        else:
            label, j = hit
        rows.append({"t0": t0, "t1": idx[j], "end_pos": j, "label": label})
    return pd.DataFrame(rows).set_index("t0")
