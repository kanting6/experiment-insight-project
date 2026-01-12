import numpy as np

from expinsight.cuped import cuped_adjust


def test_cuped_theta_zero_when_no_variance():
    y = np.array([1.0, 2.0, 3.0])
    x = np.array([5.0, 5.0, 5.0])
    y_adj, theta = cuped_adjust(y, x)
    assert np.allclose(y_adj, y)
    assert theta == 0.0


def test_cuped_reduces_variance_when_correlated():
    rng = np.random.default_rng(0)
    x = rng.normal(0, 1, size=2000)
    y = 3.0 * x + rng.normal(0, 2, size=2000)
    y_adj, _ = cuped_adjust(y, x)
    assert np.var(y_adj) < np.var(y)
