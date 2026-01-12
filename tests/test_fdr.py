import numpy as np

from expinsight.fdr import bh_fdr


def test_bh_fdr_monotone_on_sorted():
    p = np.array([0.001, 0.01, 0.02, 0.5])
    q = bh_fdr(p)
    assert np.all(np.diff(q) >= -1e-12)
    assert np.all((q >= 0) & (q <= 1))
