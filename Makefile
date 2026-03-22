PYTHON ?= python3

.PHONY: install lint typecheck test report

install:
	$(PYTHON) -m pip install -e .[dev]

lint:
	$(PYTHON) -m ruff check src tests

typecheck:
	$(PYTHON) -m mypy src

test:
	$(PYTHON) -m pytest

report:
	$(PYTHON) -m bav --workbook data/raw/BAV\ Project\ Sheet\ BeemaYojna.xlsx report --all-companies --output-dir results/latest
