import inspect

import numpy as np
import pandas as pd

from quantedge.features.price import compute_features


def synthetic(n: int, seed: int = 0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    close = 100 * np.exp(np.cumsum(rng.normal(0, 0.01, n)))
    idx = pd.bdate_range("2019-01-01", periods=n)
    return pd.DataFrame(
        {"close": close, "volume": rng.integers(1000, 5000, n)}, index=idx
    )


def test_features_do_not_depend_on_future_rows():
    df = synthetic(600)
    full = compute_features(df)
    rng = np.random.default_rng(1)
    for t in rng.integers(300, 590, size=25):
        truncated = compute_features(df.iloc[: t + 1])
        pd.testing.assert_frame_equal(
            full.iloc[: t + 1], truncated, check_exact=False, rtol=1e-12, atol=1e-12
        )


def test_feature_code_has_no_forward_shift():
    import quantedge.features.price as mod

    assert "shift(-" not in inspect.getsource(mod)
