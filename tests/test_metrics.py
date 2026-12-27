import numpy as np
import pandas as pd

from quantedge.metrics.perf import block_bootstrap_sharpe_ci, max_drawdown, sharpe


def test_constant_positive_sharpe_is_zero():
    assert sharpe(np.ones(20)) == 0.0


def test_max_drawdown():
    net = pd.Series([0.10, -0.50])
    assert abs(max_drawdown(net) - (-0.50)) < 1e-12


def test_bootstrap_is_deterministic():
    x = np.array([0.01, -0.02, 0.03, 0.01, -0.01])
    assert block_bootstrap_sharpe_ci(
        x, n_boot=100, block=2, seed=42
    ) == block_bootstrap_sharpe_ci(x, n_boot=100, block=2, seed=42)
