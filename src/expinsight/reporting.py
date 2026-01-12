from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import pandas as pd
from jinja2 import Environment, FileSystemLoader, select_autoescape

from expinsight.utils import Table, compact_float, ensure_dir, to_html, to_markdown, utc_now_iso


def _format_results(df: pd.DataFrame) -> Table:
    cols = ["metric", "control", "treatment", "diff", "rel_uplift", "ci_low", "ci_high", "pvalue", "qvalue_bh", "method"]
    headers = [
        "Metric",
        "Control",
        "Treatment",
        "Diff (T-C)",
        "Rel uplift",
        "CI low",
        "CI high",
        "p-value",
        "q (BH-FDR)",
        "Method",
    ]
    rows = []
    for _, r in df[cols].iterrows():
        rows.append([
            r["metric"],
            compact_float(r["control"]),
            compact_float(r["treatment"]),
            compact_float(r["diff"]),
            compact_float(r["rel_uplift"]),
            compact_float(r["ci_low"]),
            compact_float(r["ci_high"]),
            compact_float(r["pvalue"]),
            compact_float(r["qvalue_bh"]),
            r["method"],
        ])
    return Table(headers=headers, rows=rows)


def _format_segment_results(df: pd.DataFrame) -> Table:
    cols = ["segment", "segment_value", "metric", "diff", "rel_uplift", "pvalue", "qvalue_bh", "n_control", "n_treatment"]
    headers = [
        "Segment",
        "Value",
        "Metric",
        "Diff (T-C)",
        "Rel uplift",
        "p-value",
        "q (BH-FDR)",
        "N control",
        "N treatment",
    ]
    if len(df) == 0:
        return Table(headers=["(no segment results)"], rows=[["No segments met minimum sample size threshold."]])

    rows = []
    for _, r in df[cols].iterrows():
        rows.append([
            r["segment"],
            r["segment_value"],
            r["metric"],
            compact_float(r["diff"]),
            compact_float(r["rel_uplift"]),
            compact_float(r["pvalue"]),
            compact_float(r["qvalue_bh"]),
            int(r["n_control"]),
            int(r["n_treatment"]),
        ])
    return Table(headers=headers, rows=rows)


@dataclass(frozen=True)
class FigureRef:
    path: str
    caption: str


def make_figures(overall: pd.DataFrame, out_dir: Path) -> list[FigureRef]:
    figs_dir = ensure_dir(out_dir / "figures")
    figs: list[FigureRef] = []

    # Absolute lift by metric
    fig_path = figs_dir / "uplift_by_metric.png"
    plt.figure()
    s = overall.sort_values("metric")
    plt.bar(s["metric"], s["diff"])
    plt.xticks(rotation=30, ha="right")
    plt.ylabel("Diff (treatment - control)")
    plt.tight_layout()
    plt.savefig(fig_path, dpi=160)
    plt.close()
    figs.append(FigureRef(path="figures/uplift_by_metric.png", caption="Absolute lift by metric (overall)."))

    # p-values
    fig_path = figs_dir / "pvalues_by_metric.png"
    plt.figure()
    plt.bar(s["metric"], s["pvalue"])
    plt.xticks(rotation=30, ha="right")
    plt.axhline(0.05, linewidth=1)
    plt.ylabel("p-value")
    plt.tight_layout()
    plt.savefig(fig_path, dpi=160)
    plt.close()
    figs.append(FigureRef(path="figures/pvalues_by_metric.png", caption="p-values by metric (overall)."))

    return figs


def render_report(
    template_dir: Path,
    out_dir: Path,
    experiment: dict[str, Any],
    quality: dict[str, Any],
    overall: pd.DataFrame,
    by_segment: pd.DataFrame,
    srm_pvalue: float | None,
    srm_alpha: float,
) -> tuple[Path, Path]:
    out_dir = ensure_dir(out_dir)

    overall_table = _format_results(overall)
    segment_table = _format_segment_results(by_segment)

    # Markdown (portable)
    md = []
    md.append(f"# {experiment['name']}")
    md.append("")
    md.append(f"*Window:* {experiment['start_date']} → {experiment['end_date']}")
    md.append(f"*Assignment unit:* `{experiment['assignment_unit']}`")
    md.append("")
    md.append("## Data quality")
    md.append(f"- Rows: {quality['rows']}")
    md.append(f"- Users: {quality['users']}")
    md.append(f"- Sessions: {quality['sessions']}")
    md.append(f"- Assignment integrity: {quality['integrity_text']}")
    if srm_pvalue is not None:
        md.append(f"- SRM p-value: {srm_pvalue:.6g} (alpha={srm_alpha})")
    md.append("")
    md.append("## Overall results")
    md.append(to_markdown(overall_table))
    md.append("")
    md.append("## Results by segment")
    md.append(to_markdown(segment_table))
    md_text = "\n".join(md) + "\n"

    md_path = out_dir / "report.md"
    md_path.write_text(md_text, encoding="utf-8")

    figures = make_figures(overall, out_dir=out_dir)

    # Recommendation (baseline heuristic based on primary metric)
    primary = overall.iloc[0] if len(overall) else None
    srm_ok = (srm_pvalue is None) or (srm_pvalue > srm_alpha)
    recommendation = "Investigate" if not srm_ok else "Iterate"
    if primary is not None and srm_ok:
        if float(primary["pvalue"]) < 0.05 and float(primary["diff"]) > 0:
            recommendation = "Ship"
        elif float(primary["pvalue"]) < 0.05 and float(primary["diff"]) < 0:
            recommendation = "Stop"

    srm_badge = "ok" if srm_ok else "bad"
    srm_text = "PASS" if srm_ok else "FAIL (SRM detected)"
    summary_text = (
        "End-to-end experiment readout with SRM guardrails, variance reduction (CUPED), "
        "bootstrap inference for means, and BH-FDR q-values for multiple testing."
    )

    env = Environment(
        loader=FileSystemLoader(str(template_dir)),
        autoescape=select_autoescape(["html", "xml"]),
    )
    tpl = env.get_template("report.html.j2")

    html = tpl.render(
        experiment=experiment,
        quality=quality,
        overall_table_html=to_html(overall_table),
        segment_table_html=to_html(segment_table),
        figures=[f.__dict__ for f in figures],
        generated_at=utc_now_iso(),
        summary_text=summary_text,
        srm_badge=srm_badge,
        srm_text=srm_text,
        recommendation=recommendation,
    )

    html_path = out_dir / "report.html"
    html_path.write_text(html, encoding="utf-8")

    return html_path, md_path
