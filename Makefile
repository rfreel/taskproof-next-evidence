PYTHON ?= python3

.PHONY: check preflight repl
check:
	$(PYTHON) -B -m unittest discover -s tools -p 'test_*.py' -v

preflight: check
	$(PYTHON) -B tools/evidence.py check templates/verification-record.json
	@set -e; for f in commitments/*.json; do $(PYTHON) -B tools/evidence.py check "$$f"; done

repl:
	$(PYTHON) -B tools/evidence.py repl
