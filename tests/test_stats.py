import numpy as np

from expinsight.stats import bootstrap_diff_means, diff_proportions_ci


def test_diff_proportions_ci_shapes():
    lo, hi = diff_proportions_ci(50, 1000, 60, 1000, ci_level=0.95)
    assert lo < hi


def test_bootstrap_diff_means_reasonable():
    rng = np.random.default_rng(0)
    c = rng.normal(0, 1, size=500)
    t = rng.normal(0.2, 1, size=500)
    lo, hi, p = bootstrap_diff_means(c, t, iters=800, ci_level=0.95, seed=1)
    assert lo < hi
    assert 0 <= p <= 1
