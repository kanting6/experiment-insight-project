from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any


def ensure_dir(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    return path


def utc_now_iso() -> str:
    return datetime.utcnow().replace(microsecond=0).isoformat() + "Z"


def safe_div(n: float, d: float) -> float:
    return float("nan") if d == 0 else n / d


@dataclass(frozen=True)
class Table:
    headers: list[str]
    rows: list[list[Any]]


def to_markdown(table: Table) -> str:
    lines: list[str] = []
    lines.append("| " + " | ".join(map(str, table.headers)) + " |")
    lines.append("| " + " | ".join(["---"] * len(table.headers)) + " |")
    for r in table.rows:
        lines.append("| " + " | ".join(map(str, r)) + " |")
    return "\n".join(lines)


def to_html(table: Table) -> str:
    def esc(x: Any) -> str:
        s = "" if x is None else str(x)
        return (
            s.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
            .replace('"', "&quot;")
        )

    th = "".join(f"<th>{esc(h)}</th>" for h in table.headers)
    trs = []
    for r in table.rows:
        tds = "".join(f"<td>{esc(c)}</td>" for c in r)
        trs.append(f"<tr>{tds}</tr>")
    return f"<table><thead><tr>{th}</tr></thead><tbody>{''.join(trs)}</tbody></table>"


def compact_float(x: Any, digits: int = 4) -> str:
    try:
        if x is None:
            return ""
        xf = float(x)
        if xf != xf:
            return "NaN"
        if abs(xf) >= 1000:
            return f"{xf:,.0f}"
        if abs(xf) >= 100:
            return f"{xf:.1f}"
        if abs(xf) >= 10:
            return f"{xf:.2f}"
        return f"{xf:.{digits}f}"
    except Exception:
        return str(x)
