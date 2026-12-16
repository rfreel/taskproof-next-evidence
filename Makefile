# Thin, discoverable entry points. The real task graph lives in mise.toml + mise-tasks/.
# `make check` keeps its original meaning (the unittest suite); `make preflight` and `make repl` are unchanged.
SHELL := bash
export PATH := $(HOME)/.local/bin:$(HOME)/.local/share/mise/shims:$(PATH)
PYTHON ?= python3

.PHONY: setup fmt lint typecheck test check preflight repl
setup:
	./scripts/bootstrap.sh
fmt lint typecheck test:
	mise run $@
check:
	$(PYTHON) -B -m unittest discover -s tools -p 'test_*.py' -v

preflight: check
	$(PYTHON) -B tools/evidence.py check templates/verification-record.json
	@set -e; for f in commitments/*.json; do $(PYTHON) -B tools/evidence.py check "$$f"; done

repl:
	$(PYTHON) -B tools/evidence.py repl
