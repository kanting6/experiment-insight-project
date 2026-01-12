# Contributing

This is a portfolio repo, but it is structured like an internal analytics tool.

## Dev setup
```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pre-commit install
```

## Checks
```bash
ruff format . --check
ruff check .
mypy .
pytest -q
```

## Design principles
- Config-driven, reproducible runs
- Guardrails (SRM, assignment integrity) before inference
- Clear separation between I/O, metrics, stats, and reporting
