# Experiment Insight — Product A/B Testing (SRM + CUPED + Reporting)

A **production-minded experimentation analysis toolkit** (Python) built in the style of Product Analytics / Data Science teams.

This repo demonstrates:
- **Experiment data quality** checks (SRM, assignment integrity)
- **CUPED variance reduction** (optional) for mean metrics using pre-experiment covariates
- Robust inference:
  - Proportions: difference-in-proportions z-test + CI
  - Means: bootstrap CI + bootstrap p-value (handles heavy-tailed revenue)
  - **Multiple testing control**: Benjamini–Hochberg FDR (`qvalue_bh`)
- A CLI that produces a **stakeholder-ready HTML report** (plus CSVs)

> Why this is portfolio-grade: it mirrors real workflows (config-driven pipelines, guardrails, and shareable reports)
> rather than “toy notebooks”.

---

## Quick start

### 1) Install

```bash
python -m venv .venv
source .venv/bin/activate
pip install -U pip
pip install -e ".[dev]"
```

### 2) Generate a realistic synthetic experiment dataset

```bash
expinsight generate-data --out data/raw/abtest_sessions.csv --seed 7
```

This generator creates:
- user-randomized variants (`control`, `treatment`)
- sessions with `conversion`, `revenue`, `bounce`, `time_on_site_sec`
- segments (`device`, `channel`, `country`)
- **pre-experiment covariate** `pre_revenue_30d` to enable CUPED

### 3) Validate + analyze + produce report

```bash
expinsight report   --data data/raw/abtest_sessions.csv   --config configs/example_experiment.yaml   --out-dir artifacts
```

Outputs:
- `artifacts/report.html` (stakeholder-ready)
- `artifacts/report.md`
- `artifacts/results_overall.csv`
- `artifacts/results_by_segment.csv`
- `artifacts/figures/*.png`

---

## Why DS/Product Analytics teams use these checks

### Data quality guardrails
- **SRM (Sample Ratio Mismatch):** detects broken randomization / logging issues.
- **Assignment integrity:** ensures the randomization unit (e.g., `user_id`) never appears in multiple variants.

### CUPED (variance reduction)
For mean metrics like revenue per user, CUPED uses a **pre-experiment covariate** (e.g., prior 30-day spend)
to reduce variance and improve sensitivity without changing type-I error rate.

In this repo, enable CUPED by setting `cuped_covariate` on a mean metric in YAML:
```yaml
- name: "revenue_per_user"
  kind: "mean"
  unit: "user"
  column: "revenue_sum"
  cuped_covariate: "pre_revenue_30d"
```

---

## Use this on real data

See:
- `docs/data_contract.md` for expected input columns & how to build the dataset from event logs
- `docs/methodology.md` for assumptions & best practices

Typical workflow in production:
1) Build an experiment dataset (one row per session or one row per user)
2) Run `expinsight validate` (SRM + integrity)
3) Run `expinsight report` to generate decision-ready outputs

---

## CLI reference

```bash
expinsight --help
expinsight generate-data --help
expinsight validate --help
expinsight analyze --help
expinsight report --help
expinsight power --help
```

---

## Development

```bash
make install
make lint
make test
```

---

## License
MIT (see `LICENSE`).
