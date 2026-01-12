from __future__ import annotations

import numpy as np
import pandas as pd

from expinsight.config import MetricCfg
from expinsight.cuped import cuped_adjust
from expinsight.fdr import bh_fdr
from expinsight.stats import TwoSampleResult, bootstrap_diff_means, diff_proportions_ci, _ztest_diff_proportions
from expinsight.utils import safe_div


def _user_aggregate(df: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby(["user_id", "variant", "device", "channel", "country"], as_index=False)
    out = g.agg(
        sessions=("session_id", "count"),
        converted_any=("converted", "max"),
        revenue_sum=("revenue", "sum"),
        pre_revenue_30d=("pre_revenue_30d", "max"),
    )
    out["users"] = 1
    return out


def _session_aggregate(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["sessions"] = 1
    return out


def build_unit_tables(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    return {"user": _user_aggregate(df), "session": _session_aggregate(df)}


def compute_metric(
    df_unit: pd.DataFrame,
    metric: MetricCfg,
    variant_control: str,
    variant_treatment: str,
    ci_level: float,
    bootstrap_iters: int,
    seed: int = 0,
) -> TwoSampleResult:
    if metric.kind == "proportion":
        assert metric.numerator and metric.denominator
        c = df_unit[df_unit["variant"] == variant_control]
        t = df_unit[df_unit["variant"] == variant_treatment]
        x1 = int(c[metric.numerator].sum())
        n1 = int(c[metric.denominator].sum())
        x2 = int(t[metric.numerator].sum())
        n2 = int(t[metric.denominator].sum())
        p1, p2, diff, pval = _ztest_diff_proportions(x1, n1, x2, n2)
        ci_lo, ci_hi = diff_proportions_ci(x1, n1, x2, n2, ci_level=ci_level)
        rel = safe_div(diff, p1)
        return TwoSampleResult(
            metric=metric.name,
            control=float(p1),
            treatment=float(p2),
            diff=float(diff),
            rel_uplift=float(rel),
            ci_low=float(ci_lo),
            ci_high=float(ci_hi),
            pvalue=float(pval),
            qvalue_bh=None,
            n_control=n1,
            n_treatment=n2,
            method="diff_in_proportions_ztest",
        )

    # mean metric
    assert metric.column
    c_df = df_unit[df_unit["variant"] == variant_control]
    t_df = df_unit[df_unit["variant"] == variant_treatment]
    y_c = c_df[metric.column].astype(float).to_numpy()
    y_t = t_df[metric.column].astype(float).to_numpy()

    method = "bootstrap_diff_means"
    theta: float | None = None
    cov_name: str | None = None

    # Optional CUPED
    if metric.cuped_covariate and metric.cuped_covariate in df_unit.columns and metric.unit == "user":
        cov_name = metric.cuped_covariate
        x_c = c_df[cov_name].astype(float).to_numpy()
        x_t = t_df[cov_name].astype(float).to_numpy()
        y_all = np.concatenate([y_c, y_t])
        x_all = np.concatenate([x_c, x_t])
        y_adj_all, theta_val = cuped_adjust(y_all, x_all)
        theta = float(theta_val)
        y_c = y_adj_all[: len(y_c)]
        y_t = y_adj_all[len(y_c) :]
        method = "cuped+bootstrap_diff_means"

    m1 = float(np.mean(y_c)) if len(y_c) else float("nan")
    m2 = float(np.mean(y_t)) if len(y_t) else float("nan")
    diff = m2 - m1
    ci_lo, ci_hi, pval = bootstrap_diff_means(y_c, y_t, iters=bootstrap_iters, ci_level=ci_level, seed=seed)
    rel = safe_div(diff, m1)

    return TwoSampleResult(
        metric=metric.name,
        control=m1,
        treatment=m2,
        diff=float(diff),
        rel_uplift=float(rel),
        ci_low=float(ci_lo),
        ci_high=float(ci_hi),
        pvalue=float(pval),
        qvalue_bh=None,
        n_control=int(len(y_c)),
        n_treatment=int(len(y_t)),
        method=method,
        cuped_theta=theta,
        cuped_covariate=cov_name,
    )


def run_analysis(
    df: pd.DataFrame,
    metrics: list[MetricCfg],
    segments: list[str],
    ci_level: float,
    bootstrap_iters: int,
    variant_control: str,
    variant_treatment: str,
    seed: int = 0,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    unit_tables = build_unit_tables(df)

    overall_rows = []
    for m in metrics:
        df_u = unit_tables[m.unit]
        res = compute_metric(
            df_u,
            metric=m,
            variant_control=variant_control,
            variant_treatment=variant_treatment,
            ci_level=ci_level,
            bootstrap_iters=bootstrap_iters,
            seed=seed,
        )
        overall_rows.append(res.__dict__)
    overall = pd.DataFrame(overall_rows)
    overall["qvalue_bh"] = bh_fdr(overall["pvalue"].to_numpy())

    seg_rows: list[dict] = []
    for seg in segments:
        if seg not in df.columns:
            continue
        for seg_value, df_seg in df.groupby(seg):
            unit_tables_seg = build_unit_tables(df_seg)
            for m in metrics:
                df_u = unit_tables_seg[m.unit]
                n_ctrl = (df_u["variant"] == variant_control).sum()
                n_trt = (df_u["variant"] == variant_treatment).sum()
                if n_ctrl < 100 or n_trt < 100:
                    continue
                res = compute_metric(
                    df_u,
                    metric=m,
                    variant_control=variant_control,
                    variant_treatment=variant_treatment,
                    ci_level=ci_level,
                    bootstrap_iters=bootstrap_iters,
                    seed=seed,
                )
                d = res.__dict__
                d["segment"] = seg
                d["segment_value"] = seg_value
                seg_rows.append(d)

    by_segment = pd.DataFrame(seg_rows) if seg_rows else pd.DataFrame(
        columns=["segment", "segment_value"] + list(overall.columns)
    )

    if len(by_segment):
        # q-values within each segment slice (segment, value)
        by_segment["qvalue_bh"] = by_segment.groupby(["segment", "segment_value"])["pvalue"].transform(
            lambda s: bh_fdr(s.to_numpy())
        )

    return overall, by_segment
