#!/usr/bin/env bash
# One command from a fresh clone (laptop, devcontainer, CI, cloud agent) to a working repo.
# User-local only: installs mise to ~/.local/bin, never uses sudo. Safe to re-run.
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="$HOME/.local/bin:$HOME/.local/share/mise/shims:$PATH"

if ! command -v mise >/dev/null 2>&1; then
  echo "bootstrap: installing mise to ~/.local/bin"
  curl -fsSL https://mise.run | sh
fi

mise trust --quiet 2>/dev/null || mise trust
mise install            # every tool pinned in mise.toml
mise run setup          # every language's deps (uv sync, pnpm install, cargo fetch, ...)
echo "bootstrap: ok. Next: mise run check"
