from __future__ import annotations

import numpy as np


def bh_fdr(pvalues: np.ndarray) -> np.ndarray:
    """Benjamini–Hochberg FDR q-values.

    Returns an array of q-values aligned with input p-values.
    NaNs remain NaN.
    """
    p = np.asarray(pvalues, dtype=float)
    q = np.full_like(p, np.nan, dtype=float)

    finite = np.isfinite(p)
    if not finite.any():
        return q

    pv = p[finite]
    n = len(pv)
    order = np.argsort(pv)
    ranked = pv[order]
    q_ranked = ranked * n / (np.arange(n) + 1)
    q_ranked = np.minimum.accumulate(q_ranked[::-1])[::-1]
    q_ranked = np.clip(q_ranked, 0.0, 1.0)

    inv = np.empty_like(order)
    inv[order] = np.arange(n)
    q[finite] = q_ranked[inv]
    return q
