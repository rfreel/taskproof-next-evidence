# Thin, discoverable entry points. The real task graph lives in mise.toml + mise-tasks/.
SHELL := bash
export PATH := $(HOME)/.local/bin:$(HOME)/.local/share/mise/shims:$(PATH)

.PHONY: setup fmt lint typecheck test check
setup:
	./scripts/bootstrap.sh
fmt lint typecheck test check:
	mise run $@
