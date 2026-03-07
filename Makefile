PYTHON ?= python
VENV_DIR ?= .venv
PIP := $(VENV_DIR)/bin/pip
PY := $(VENV_DIR)/bin/python

.PHONY: setup security run test preflight llm-health dashboard mc-install mc-start mc-dist-win

setup:
	$(PYTHON) -m venv $(VENV_DIR)
	$(PIP) install -r requirements.txt
	$(PIP) install pytest

security:
	$(PY) runtime/setup_security.py

run:
	$(PY) runtime/main.py

test:
	$(PY) -m py_compile runtime/*.py
	$(PY) -m pytest -q

preflight:
	$(PY) runtime/mc_bridge.py preflight

llm-health:
	$(PY) runtime/mc_bridge.py llm_healthcheck

dashboard:
	$(PY) runtime/mc_bridge.py dashboard_summary

mc-install:
	npm --prefix mission_control install

mc-start:
	npm --prefix mission_control run start

mc-dist-win:
	npm --prefix mission_control run dist:win
