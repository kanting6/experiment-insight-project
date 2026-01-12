from __future__ import annotations

import numpy as np


def cuped_adjust(y: np.ndarray, x: np.ndarray) -> tuple[np.ndarray, float]:
    """Return CUPED-adjusted outcome and theta.

    y_adj = y - theta * (x - mean(x))
    theta = cov(y, x) / var(x)

    If var(x) == 0, returns y unchanged and theta=0.
    """
    y = np.asarray(y, dtype=float)
    x = np.asarray(x, dtype=float)
    x_var = float(np.var(x, ddof=1)) if len(x) > 1 else 0.0
    if x_var <= 0 or not np.isfinite(x_var):
        return y.copy(), 0.0
    cov = float(np.cov(y, x, ddof=1)[0, 1])
    theta = cov / x_var
    x_mean = float(np.mean(x))
    y_adj = y - theta * (x - x_mean)
    return y_adj, float(theta)
