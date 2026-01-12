from __future__ import annotations

from math import ceil, sqrt

from scipy.stats import norm


def sample_size_two_proportions(baseline_rate: float, mde_abs: float, alpha: float, power: float) -> int:
    """Approx sample size per group for a difference in proportions."""
    p1 = baseline_rate
    p2 = baseline_rate + mde_abs
    p_bar = (p1 + p2) / 2
    z_alpha = norm.ppf(1 - alpha / 2)
    z_beta = norm.ppf(power)
    num = z_alpha * sqrt(2 * p_bar * (1 - p_bar)) + z_beta * sqrt(p1 * (1 - p1) + p2 * (1 - p2))
    den = abs(p2 - p1)
    return int(ceil((num / den) ** 2))


def sample_size_two_means(std: float, mde_abs: float, alpha: float, power: float) -> int:
    """Approx sample size per group for a difference in means."""
    z_alpha = norm.ppf(1 - alpha / 2)
    z_beta = norm.ppf(power)
    return int(ceil(2 * ((z_alpha + z_beta) * std / mde_abs) ** 2))
