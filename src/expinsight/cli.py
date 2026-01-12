from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import typer
from rich.console import Console

from expinsight.config import load_config
from expinsight.io import read_csv, write_csv
from expinsight.metrics import run_analysis
from expinsight.power import sample_size_two_means, sample_size_two_proportions
from expinsight.reporting import render_report
from expinsight.validate import validate_dataset

app = typer.Typer(add_completion=False, no_args_is_help=True)
console = Console()


def _generate_synthetic_abtest(
    n_users: int,
    sessions_per_user_mean: float,
    baseline_conv: float,
    lift_abs: float,
    baseline_revenue: float,
    revenue_lift_abs: float,
    seed: int,
) -> pd.DataFrame:
    """Generate a realistic synthetic user-randomized experiment dataset.

    Includes:
    - heavy-tailed revenue
    - common product segments
    - pre-period covariate (pre_revenue_30d) for CUPED
    """
    rng = np.random.default_rng(seed)

    devices = np.array(["mobile", "desktop"])
    channels = np.array(["seo", "email", "ads", "direct"])
    countries = np.array(["US", "CA", "GB", "FR", "DE"])

    user_ids = np.array([f"u_{i:07d}" for i in range(n_users)])
    variant = rng.choice(["control", "treatment"], size=n_users, replace=True, p=[0.5, 0.5])

    user_device = rng.choice(devices, size=n_users, p=[0.62, 0.38])
    user_channel = rng.choice(channels, size=n_users, p=[0.45, 0.12, 0.18, 0.25])
    user_country = rng.choice(countries, size=n_users, p=[0.55, 0.15, 0.10, 0.10, 0.10])

    # Segment-specific conversion modifiers
    device_uplift = np.where(user_device == "desktop", 0.010, 0.0)
    channel_uplift = np.select(
        [user_channel == "email", user_channel == "seo", user_channel == "ads", user_channel == "direct"],
        [0.008, 0.0, -0.004, 0.003],
        default=0.0,
    )
    country_uplift = np.select(
        [user_country == "US", user_country == "CA", user_country == "GB", user_country == "FR", user_country == "DE"],
        [0.0, 0.002, 0.001, -0.002, -0.001],
        default=0.0,
    )

    treat_lift = np.where(variant == "treatment", lift_abs, 0.0)

    # Pre-period spend covariate (correlated with later revenue)
    base_pre = rng.lognormal(mean=np.log(40.0), sigma=0.7, size=n_users)
    seg_pre = base_pre * np.where(user_channel == "email", 1.15, 1.0) * np.where(user_device == "desktop", 1.08, 1.0)
    pre_revenue_30d = np.clip(seg_pre, 0, 5000).astype(float)

    # Sessions per user
    lam = max(sessions_per_user_mean - 1.0, 0.1)
    sess_counts = rng.poisson(lam=lam, size=n_users) + 1

    rows = []
    session_id_counter = 0
    start = np.datetime64("2026-01-01")

    for uid, v, d, ch, ctry, sc, du, cu, cyu, tl, pre in zip(
        user_ids, variant, user_device, user_channel, user_country, sess_counts,
        device_uplift, channel_uplift, country_uplift, treat_lift, pre_revenue_30d
    ):
        p_conv = np.clip(baseline_conv + du + cu + cyu + tl, 0.0001, 0.50)

        for _ in range(int(sc)):
            session_id_counter += 1
            sid = f"s_{session_id_counter:09d}"

            day_offset = rng.integers(0, 7)
            ts = start + np.timedelta64(int(day_offset), "D") + np.timedelta64(int(rng.integers(0, 24 * 60)), "m")

            base_pv = 2.0 if d == "mobile" else 2.6
            pageviews = max(1, int(rng.poisson(lam=base_pv)))
            bounced = pageviews == 1
            time_on_site = float(np.clip(rng.normal(loc=35 + 18 * pageviews, scale=20), 2, 900))

            converted = bool(rng.random() < p_conv * (0.75 if bounced else 1.0))

            # Revenue correlated with pre-period spend
            aov = baseline_revenue + 0.02 * float(pre) + (revenue_lift_abs if v == "treatment" else 0.0)
            aov += 3.0 if ch == "email" else 0.0
            aov += -2.0 if ch == "ads" else 0.0
            revenue = float(np.clip(rng.lognormal(mean=np.log(max(aov, 1.0)), sigma=0.45), 0, 5000)) if converted else 0.0

            rows.append(
                dict(
                    session_id=sid,
                    user_id=uid,
                    variant=v,
                    device=d,
                    channel=ch,
                    country=ctry,
                    timestamp=str(ts),
                    pageviews=pageviews,
                    time_on_site_sec=time_on_site,
                    bounced=bool(bounced),
                    converted=bool(converted),
                    revenue=float(revenue),
                    pre_revenue_30d=float(pre),
                )
            )

    return pd.DataFrame(rows)


@app.command("generate-data")
def generate_data(
    out: Path = typer.Option(..., help="Output CSV path."),
    n_users: int = typer.Option(25000, help="Number of users in the experiment."),
    sessions_per_user_mean: float = typer.Option(1.7, help="Average sessions per user."),
    baseline_conv: float = typer.Option(0.085, help="Baseline conversion rate (control)."),
    lift_abs: float = typer.Option(0.006, help="Absolute conversion lift for treatment (e.g., 0.006 = +0.6pp)."),
    baseline_revenue: float = typer.Option(58.0, help="Baseline AOV-ish scale for conversions."),
    revenue_lift_abs: float = typer.Option(1.5, help="Absolute revenue lift on converted sessions (treatment)."),
    seed: int = typer.Option(7, help="Random seed."),
) -> None:
    df = _generate_synthetic_abtest(
        n_users=n_users,
        sessions_per_user_mean=sessions_per_user_mean,
        baseline_conv=baseline_conv,
        lift_abs=lift_abs,
        baseline_revenue=baseline_revenue,
        revenue_lift_abs=revenue_lift_abs,
        seed=seed,
    )
    write_csv(df, out)
    console.print(f"[green]Wrote[/green] {len(df):,} rows to {out}")


@app.command("validate")
def validate(
    data: Path = typer.Option(..., help="Input CSV."),
    config: Path = typer.Option(..., help="Experiment config YAML."),
) -> None:
    cfg = load_config(config)
    df = read_csv(data)
    res = validate_dataset(
        df=df,
        assignment_unit=cfg.experiment.assignment_unit,
        expected_alloc=cfg.experiment.variants,
        srm_alpha=cfg.analysis.srm_alpha,
    )
    console.print(f"Validation ok: {res.ok}")
    for m in res.messages:
        console.print(f"- {m}")


@app.command("analyze")
def analyze(
    data: Path = typer.Option(..., help="Input CSV."),
    config: Path = typer.Option(..., help="Experiment config YAML."),
    out_dir: Path = typer.Option(Path("artifacts"), help="Output directory."),
    seed: int = typer.Option(7, help="Seed for bootstrap."),
) -> None:
    cfg = load_config(config)
    df = read_csv(data)
    out_dir.mkdir(parents=True, exist_ok=True)

    v = validate_dataset(
        df=df,
        assignment_unit=cfg.experiment.assignment_unit,
        expected_alloc=cfg.experiment.variants,
        srm_alpha=cfg.analysis.srm_alpha,
    )

    metrics = cfg.metrics.get("primary", []) + cfg.metrics.get("secondary", [])
    variants = list(cfg.experiment.variants.keys())
    if len(variants) != 2:
        raise typer.BadParameter("This demo pipeline supports exactly 2 variants in config.")
    control, treatment = variants[0], variants[1]

    overall, by_segment = run_analysis(
        df=df,
        metrics=metrics,
        segments=cfg.analysis.segments,
        ci_level=cfg.analysis.ci_level,
        bootstrap_iters=cfg.analysis.bootstrap_iters,
        variant_control=control,
        variant_treatment=treatment,
        seed=seed,
    )

    overall.to_csv(out_dir / "results_overall.csv", index=False)
    by_segment.to_csv(out_dir / "results_by_segment.csv", index=False)
    console.print(f"[green]Wrote[/green] results to {out_dir}")
    console.print(f"SRM p-value={v.srm_pvalue:.6g} (alpha={cfg.analysis.srm_alpha})")


@app.command("report")
def report(
    data: Path = typer.Option(..., help="Input CSV."),
    config: Path = typer.Option(..., help="Experiment config YAML."),
    out_dir: Path = typer.Option(Path("artifacts"), help="Output directory."),
    seed: int = typer.Option(7, help="Seed for bootstrap."),
) -> None:
    cfg = load_config(config)
    df = read_csv(data)
    out_dir.mkdir(parents=True, exist_ok=True)

    v = validate_dataset(
        df=df,
        assignment_unit=cfg.experiment.assignment_unit,
        expected_alloc=cfg.experiment.variants,
        srm_alpha=cfg.analysis.srm_alpha,
    )

    metrics = cfg.metrics.get("primary", []) + cfg.metrics.get("secondary", [])
    variants = list(cfg.experiment.variants.keys())
    if len(variants) != 2:
        raise typer.BadParameter("This demo pipeline supports exactly 2 variants in config.")
    control, treatment = variants[0], variants[1]

    overall, by_segment = run_analysis(
        df=df,
        metrics=metrics,
        segments=cfg.analysis.segments,
        ci_level=cfg.analysis.ci_level,
        bootstrap_iters=cfg.analysis.bootstrap_iters,
        variant_control=control,
        variant_treatment=treatment,
        seed=seed,
    )

    overall.to_csv(out_dir / "results_overall.csv", index=False)
    by_segment.to_csv(out_dir / "results_by_segment.csv", index=False)

    quality = dict(
        rows=int(len(df)),
        users=int(df["user_id"].nunique()),
        sessions=int(df["session_id"].nunique()),
        integrity_text="PASS" if v.integrity_ok else "FAIL",
        integrity_badge="ok" if v.integrity_ok else "bad",
    )

    html_path, md_path = render_report(
        template_dir=Path(__file__).resolve().parents[2] / "templates",
        out_dir=out_dir,
        experiment=cfg.experiment.model_dump(),
        quality=quality,
        overall=overall,
        by_segment=by_segment,
        srm_pvalue=v.srm_pvalue,
        srm_alpha=cfg.analysis.srm_alpha,
    )

    console.print(f"[green]Report created[/green]: {html_path}")
    console.print(f"Markdown copy: {md_path}")
    if not v.ok:
        console.print("[yellow]Warning:[/yellow] validation did not fully pass. Interpret results cautiously.")


@app.command("power")
def power(
    kind: str = typer.Option("proportion", help="Metric kind: proportion|mean"),
    alpha: float = typer.Option(0.05, help="Type I error rate."),
    target_power: float = typer.Option(0.8, help="Desired power (1 - beta)."),
    baseline: float = typer.Option(0.085, help="Baseline rate (proportion) or mean (mean)."),
    mde: float = typer.Option(0.006, help="Minimum detectable effect (absolute)."),
    std: float = typer.Option(35.0, help="Std dev for mean metrics."),
) -> None:
    if kind == "proportion":
        n = sample_size_two_proportions(baseline_rate=baseline, mde_abs=mde, alpha=alpha, power=target_power)
        console.print(f"Sample size per variant (approx): {n:,}")
        return
    if kind == "mean":
        n = sample_size_two_means(std=std, mde_abs=mde, alpha=alpha, power=target_power)
        console.print(f"Sample size per variant (approx): {n:,}")
        return
    raise typer.BadParameter("kind must be 'proportion' or 'mean'")
