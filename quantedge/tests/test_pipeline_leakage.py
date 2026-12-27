import numpy as np
from sklearn.preprocessing import StandardScaler


def test_scaler_mean_is_training_only():
    train = np.array([[10.0], [12.0], [14.0]])
    test = np.array([[100.0], [110.0]])
    scaler = StandardScaler().fit(train)
    assert scaler.mean_[0] == 12.0
    assert scaler.mean_[0] != test.mean()
