.PHONY: install lint test format precommit report

install:
	pip install -e ".[dev]"

format:
	ruff format .
	ruff check . --fix

lint:
	ruff format . --check
	ruff check .
	mypy .

test:
	pytest -q

precommit:
	pre-commit install

report:
	expinsight generate-data --out data/raw/abtest_sessions.csv --seed 7
	expinsight report --data data/raw/abtest_sessions.csv --config configs/example_experiment.yaml --out-dir artifacts
