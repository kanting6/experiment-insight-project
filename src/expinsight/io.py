from __future__ import annotations

from pathlib import Path

import pandas as pd


def read_csv(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path)
    for c in ["bounced", "converted"]:
        if c in df.columns and df[c].dtype != bool:
            df[c] = df[c].astype(int).astype(bool)
    return df


def write_csv(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)
