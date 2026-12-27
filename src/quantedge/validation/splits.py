from __future__ import annotations

from collections.abc import Iterator
from itertools import pairwise

import numpy as np


def purged_walk_forward(
    ends: np.ndarray,
    n_test_blocks: int,
    min_train: int,
    embargo: int,
) -> Iterator[tuple[np.ndarray, np.ndarray]]:
    n = len(ends)
    if n_test_blocks < 1:
        raise ValueError("n_test_blocks must be at least 1")
    if min_train >= n:
        raise ValueError("min_train must be smaller than the number of samples")
    edges = np.linspace(min_train, n, n_test_blocks + 1).astype(int)
    for a, b in pairwise(edges):
        train = np.where(ends < a - embargo)[0]
        test = np.arange(a, b)
        yield train, test
