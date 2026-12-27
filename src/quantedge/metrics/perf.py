from __future__ import annotations

import numpy as np
import pandas as pd

PERIODS = 252


def sharpe(x: np.ndarray | pd.Series) -> float:
    x = np.asarray(x, dtype=float)
    s = x.std(ddof=1)
    return float(np.sqrt(PERIODS) * x.mean() / s) if s > 0 else 0.0


def max_drawdown(net: pd.Series) -> float:
    equity = (1.0 + net).cumprod()
    return float((equity / equity.cummax() - 1.0).min())


def annual_turnover(turnover: pd.Series) -> float:
    return float(turnover.sum() / (len(turnover) / PERIODS))


def block_bootstrap_sharpe_ci(
    x: np.ndarray,
    n_boot: int = 2000,
    block: int = 21,
    seed: int = 0,
    alpha: float = 0.05,
) -> tuple[float, float]:
    rng = np.random.default_rng(seed)
    x = np.asarray(x, dtype=float)
    if x.size == 0:
        raise ValueError("cannot bootstrap an empty return series")
    if block < 1:
        raise ValueError("block must be at least 1")
    T = len(x)
    n_blocks = int(np.ceil(T / block))
    stats = np.empty(n_boot)
    for b in range(n_boot):
        starts = rng.integers(0, max(1, T - block + 1), size=n_blocks)
        sample = np.concatenate([x[s : s + block] for s in starts])[:T]
        stats[b] = sharpe(sample)
    return float(np.quantile(stats, alpha / 2)), float(
        np.quantile(stats, 1 - alpha / 2)
    )
