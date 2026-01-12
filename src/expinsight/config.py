from __future__ import annotations

from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, Field


class ExperimentCfg(BaseModel):
    name: str
    start_date: str
    end_date: str
    variants: dict[str, float]
    assignment_unit: str = Field(..., description="Randomization unit column (e.g., user_id).")


class AnalysisCfg(BaseModel):
    alpha: float = 0.05
    ci_level: float = 0.95
    bootstrap_iters: int = 3000
    srm_alpha: float = 0.001
    segments: list[str] = []


class MetricCfg(BaseModel):
    name: str
    kind: Literal["proportion", "mean"]
    unit: Literal["user", "session"] = "user"
    numerator: str | None = None
    denominator: str | None = None
    column: str | None = None
    cuped_covariate: str | None = None
    direction: Literal["higher_is_better", "lower_is_better"] = "higher_is_better"
    description: str = ""


class RootCfg(BaseModel):
    experiment: ExperimentCfg
    analysis: AnalysisCfg
    metrics: dict[str, list[MetricCfg]]  # primary, secondary, ...
    guardrails: list[dict] = []


def load_config(path: Path) -> RootCfg:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    return RootCfg.model_validate(data)
