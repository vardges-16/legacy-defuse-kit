# Legacy Defuse Kit - local commands. Windows: run in Git Bash or WSL, or call the python lines directly.
PY ?= python
DATA ?= data/generated

.PHONY: help install data replay verify test test-unit lint format profile s2t catalog docs all

help:            ## list targets
	@grep -E '^[a-z-]+:.*##' $(MAKEFILE_LIST) | sed 's/:.*##/\t/'

install:         ## install the ldk package with test tools
	$(PY) -m pip install -e ".[dev]"

data:            ## generate the five legacy systems (seed 42, about 30 s)
	$(PY) generators/generate_zontique.py $(DATA)

replay:          ## Bronze -> Silver -> Gold -> 52 checks -> signed certificate
	ldk replay --data $(DATA) --out evidence/replay

verify:          ## recompute the certificate seal
	ldk verify evidence/replay/certificate.json

test:            ## all tests (data tests skip without `make data`)
	$(PY) -m pytest -q

test-unit:       ## tests that need no data
	$(PY) -m pytest -m "not data" -q

lint:            ## ruff lint and format check
	ruff check src tests && ruff format --check src tests

format:          ## apply ruff formatting
	ruff format src tests && ruff check --fix src tests

profile:         ## data profile of every source table -> docs/data/profiling
	ldk profile --data $(DATA)

s2t:             ## check mapping/source_to_target.yaml against the code; render the Markdown
	ldk s2t --render docs/data/source-to-target.md

catalog:         ## KPI catalogue + Gold data dictionary from the sm_finops TMDL
	ldk catalog

diagrams:        ## redraw docs/diagrams/01-04 (needs playwright + Chrome)
	python docs/diagrams/src/arch.py && python docs/diagrams/src/build.py

docs: s2t catalog  ## regenerate every generated doc

all: lint test replay verify s2t  ## everything CI runs
	ldk catalog --check
