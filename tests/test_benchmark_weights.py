import numpy as np
import pandas as pd

from quantedge.benchmarks.weights import monthly_equal_weights


def test_missing_ticker_is_excluded_at_rebalance():
    idx = pd.bdate_range("2024-01-29", periods=5)
    close = pd.DataFrame(
        {
            "A": [100.0, 101.0, 102.0, 103.0, 104.0],
            "B": [100.0, 101.0, np.nan, 103.0, 104.0],
            "C": [100.0, 101.0, 102.0, 103.0, 104.0],
        },
        index=idx,
    )
    weights = monthly_equal_weights(close)
    rebalance = pd.Timestamp("2024-01-31")
    assert weights.loc[rebalance, "A"] == 0.5
    assert weights.loc[rebalance, "B"] == 0.0
    assert weights.loc[rebalance, "C"] == 0.5
