from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class TwoSampleResult:
    metric: str
    control: float
    treatment: float
    diff: float
    rel_uplift: float
    ci_low: float
    ci_high: float
    pvalue: float
    qvalue_bh: float | None
    n_control: int
    n_treatment: int
    method: str
    cuped_theta: float | None = None
    cuped_covariate: str | None = None


def _ztest_diff_proportions(x1: int, n1: int, x2: int, n2: int) -> tuple[float, float, float, float]:
    if n1 <= 0 or n2 <= 0:
        return float("nan"), float("nan"), float("nan"), float("nan")
    p1 = x1 / n1
    p2 = x2 / n2
    diff = p2 - p1
    p_pool = (x1 + x2) / (n1 + n2)
    se = np.sqrt(p_pool * (1 - p_pool) * (1 / n1 + 1 / n2))
    if se == 0:
        return p1, p2, diff, 1.0
    z = diff / se
    pvalue = 2 * (1 - 0.5 * (1 + np.math.erf(abs(z) / np.sqrt(2))))
    return p1, p2, diff, float(pvalue)


def diff_proportions_ci(x1: int, n1: int, x2: int, n2: int, ci_level: float) -> tuple[float, float]:
    if n1 <= 0 or n2 <= 0:
        return float("nan"), float("nan")
    p1 = x1 / n1
    p2 = x2 / n2
    diff = p2 - p1
    se = np.sqrt(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2)
    z = _z_for_ci(ci_level)
    return float(diff - z * se), float(diff + z * se)


def bootstrap_diff_means(
    x_control: np.ndarray,
    x_treatment: np.ndarray,
    iters: int,
    ci_level: float,
    seed: int = 0,
) -> tuple[float, float, float]:
    rng = np.random.default_rng(seed)
    x_c = np.asarray(x_control, dtype=float)
    x_t = np.asarray(x_treatment, dtype=float)
    n1, n2 = len(x_c), len(x_t)
    if n1 == 0 or n2 == 0:
        return float("nan"), float("nan"), float("nan")

    diffs = np.empty(iters, dtype=float)
    for i in range(iters):
        s1 = rng.choice(x_c, size=n1, replace=True)
        s2 = rng.choice(x_t, size=n2, replace=True)
        diffs[i] = s2.mean() - s1.mean()

    alpha = 1 - ci_level
    lo = np.quantile(diffs, alpha / 2)
    hi = np.quantile(diffs, 1 - alpha / 2)

    p_le = (diffs <= 0).mean()
    p_ge = (diffs >= 0).mean()
    pvalue = float(2 * min(p_le, p_ge))
    return float(lo), float(hi), min(pvalue, 1.0)


def _z_for_ci(ci_level: float) -> float:
    from math import sqrt
    from scipy.special import erfinv

    p = (1 + ci_level) / 2
    return sqrt(2) * float(erfinv(2 * p - 1))
