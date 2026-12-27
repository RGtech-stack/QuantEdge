from __future__ import annotations

import numpy as np
import pandas as pd

FEATURE_COLUMNS = [
    "ret_1",
    "ret_5",
    "ret_21",
    "vol_21",
    "vol_63",
    "mom_12_1",
    "volume_ratio",
]


def compute_features(df: pd.DataFrame) -> pd.DataFrame:
    c = df["close"]
    v = df["volume"]
    log_ret = np.log(c).diff()
    out = pd.DataFrame(index=df.index)
    out["ret_1"] = c.pct_change(1)
    out["ret_5"] = c.pct_change(5)
    out["ret_21"] = c.pct_change(21)
    out["vol_21"] = log_ret.rolling(21).std()
    out["vol_63"] = log_ret.rolling(63).std()
    out["mom_12_1"] = c.shift(21) / c.shift(252) - 1
    out["volume_ratio"] = v / v.rolling(20).mean()
    return out[FEATURE_COLUMNS]
