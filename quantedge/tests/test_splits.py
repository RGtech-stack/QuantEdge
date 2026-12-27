import numpy as np

from quantedge.validation.splits import purged_walk_forward


def test_training_labels_finish_before_test_block():
    n = 500
    ends = np.arange(n) + 20
    for train, test in purged_walk_forward(ends, 5, 100, 5):
        assert len(train) > 0
        assert ends[train].max() < test.min() - 5
        assert set(train).isdisjoint(test)
