.PHONY: help install test lint run demo fmt
VENV ?= .venv
PY := $(VENV)/bin/python

help:
	@echo "make install  - create venv and install with dev extras"
	@echo "make test     - run pytest (offline, tofu is mocked)"
	@echo "make lint     - ruff check"
	@echo "make run      - serve the PWA dashboard on http://127.0.0.1:8000"
	@echo "make demo     - dry-run plan/apply/status/destroy and list modules"
	@echo "make fmt      - tofu fmt -recursive (needs tofu or terraform)"

install:
	python3 -m venv $(VENV)
	$(PY) -m pip install -q -e ".[dev]"

test:
	$(PY) -m pytest -q

lint:
	$(VENV)/bin/ruff check .

run:
	$(VENV)/bin/infrakit dashboard --port 8000

demo:
	$(VENV)/bin/infrakit modules | head -20
	$(VENV)/bin/infrakit plan examples/aws --dry-run --var offline_plan=true
	$(VENV)/bin/infrakit apply examples/aws --dry-run
	$(VENV)/bin/infrakit status examples/aws --dry-run
	$(VENV)/bin/infrakit destroy examples/aws --dry-run

fmt:
	$$(command -v tofu || command -v terraform) fmt -recursive
