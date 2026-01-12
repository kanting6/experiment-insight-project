from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.stats import chisquare

REQUIRED_COLUMNS = [
    "session_id",
    "user_id",
    "variant",
    "device",
    "channel",
    "country",
    "pageviews",
    "time_on_site_sec",
    "bounced",
    "converted",
    "revenue",
]


@dataclass(frozen=True)
class ValidationResult:
    ok: bool
    messages: list[str]
    srm_pvalue: float | None = None
    integrity_ok: bool | None = None


def check_required_columns(df: pd.DataFrame) -> list[str]:
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    return [f"Missing required column: {c}" for c in missing]


def check_assignment_integrity(df: pd.DataFrame, assignment_unit: str) -> tuple[bool, str]:
    if assignment_unit not in df.columns:
        return False, f"assignment_unit '{assignment_unit}' not found in columns."
    grp = df.groupby(assignment_unit)["variant"].nunique(dropna=False)
    bad = grp[grp > 1]
    if len(bad) > 0:
        return False, f"Detected {len(bad)} {assignment_unit}(s) assigned to multiple variants (cross-over)."
    return True, "Assignment integrity OK (no cross-over)."


def srm_check(df: pd.DataFrame, assignment_unit: str, expected: dict[str, float]) -> tuple[float, str]:
    counts = (
        df.drop_duplicates(subset=[assignment_unit])[["variant"]]
        .value_counts()
        .rename("n")
        .reset_index()
    )
    observed_map = dict(zip(counts["variant"], counts["n"]))
    variants = list(expected.keys())
    observed = np.array([observed_map.get(v, 0) for v in variants], dtype=float)
    total = observed.sum()
    exp = np.array([expected[v] for v in variants], dtype=float)
    exp = exp / exp.sum()
    expected_counts = total * exp
    _, pvalue = chisquare(f_obs=observed, f_exp=expected_counts)
    msg = (
        f"SRM chi-square p-value={pvalue:.6g} (lower => more suspicious). "
        f"Observed={observed_map}, Expected={expected}"
    )
    return float(pvalue), msg


def validate_dataset(
    df: pd.DataFrame,
    assignment_unit: str,
    expected_alloc: dict[str, float],
    srm_alpha: float,
) -> ValidationResult:
    messages: list[str] = []
    messages.extend(check_required_columns(df))
    if messages:
        return ValidationResult(ok=False, messages=messages)

    integrity_ok, integrity_msg = check_assignment_integrity(df, assignment_unit=assignment_unit)
    messages.append(integrity_msg)

    srm_p, srm_msg = srm_check(df, assignment_unit=assignment_unit, expected=expected_alloc)
    messages.append(srm_msg)

    if (df["pageviews"] < 1).any():
        messages.append("Found pageviews < 1; instrumentation issue likely.")
    if (df["time_on_site_sec"] < 0).any():
        messages.append("Found time_on_site_sec < 0; instrumentation issue likely.")
    if (df["revenue"] < 0).any():
        messages.append("Found revenue < 0; data issue likely.")

    ok = integrity_ok and (srm_p > srm_alpha)
    return ValidationResult(ok=ok, messages=messages, srm_pvalue=srm_p, integrity_ok=integrity_ok)
