# AGENTS.md

## Project

Public template for recording verification commitments and independently reviewed results: blank custody templates, digest-only commitments, and a read-only stdlib Python metadata checker with a JSON-lines REPL (`REPL.md`).
Stack: Python 3.10+ (stdlib only, no runtime deps), uv, ruff, ty, unittest; Markdown + JSON records.

## Commands (run from the repo root)

- Setup (idempotent, safe to re-run): `./scripts/bootstrap.sh`
- Everything CI runs: `mise run check` (= lint + typecheck + test)
- Format / autofix: `mise run fmt`
- One step only: `mise run lint` · `mise run typecheck` · `mise run test`
- List every task: `mise tasks` · `make <target>` works too where make is installed
- Original entry points kept: `make check` (unittest suite), `make preflight` (validate public records), `make repl`

## Definition of done

1. `mise run check` exits 0. Paste the last lines of its output in your report.
2. New behaviour has a test that fails without your change.
3. No new warnings, no skipped or deleted tests, no lowered lint levels.
4. Existing records and commitments are unchanged; new observations go in new files.

## Map

- `README.md` purpose, separation of duties (worker, custodian, owner reviewer) and use
- `templates/` blank records: `templates/verification-record.json`, `templates/owner-acceptance.md`, `templates/browser-observation.md`, `templates/workflow-origin.md`
- `commitments/` published digest-only commitments, one file per revision
- `tools/evidence.py` read-only metadata checker and REPL; `tools/test_evidence.py` its unittest suite
- `REPL.md` how to run the checker, preflight and REPL, and what their results prove
- `docs/` deeper design notes (read on demand, not up front)
- `mise.toml` pinned tool versions + task graph; `mise-tasks/` task scripts
- `.github/workflows/ci.yml` runs `mise run setup`, then `fmt`/`lint`/`typecheck`, then `test`; `gates` runs on PRs and a schedule

## Conventions that tools cannot discover

- Never overwrite a prior observation or decision. Add a new record that references the preceding commitment and exact revision.
- Use actual observed values only. Anything unavailable, absent or ambiguous stays "unverified", never a pass.
- No automatic acceptance, approval, protected action or release. `accepted` and `releasable` stay false unless the owner records otherwise.
- Publish only explicitly authorized, non-sensitive digests. Never commit private source, payloads, receipts, credentials, internal identifiers or deployment configuration.
- Do not change acceptance criteria to obtain a passing result.

## Stack notes

### Python

- Run Python only through uv: `uv run python ...`, `uv run python -B -m unittest discover -s tools -p "test_*.py"`.
- Add deps with `uv add pkg` (dev: `uv add --dev pkg`); never edit `uv.lock` by hand.
- Lint/format: ruff. Types: ty (`uv run ty check`). Config lives in `pyproject.toml`.
- Tests are stdlib `unittest`, not pytest: `mise run test` runs `unittest discover -s tools` plus the record preflight.
- The checker is stdlib-only. Do not add runtime dependencies.

<!-- STACK NOTES (apply.sh inserts overlay notes above this line) -->

## Also update (files that change together)

- When `mise.toml` tools change, nothing else needs editing (CI and the devcontainer read it).
- When a template in `templates/` gains or loses a field, check `README.md` (Use section) still describes it correctly.

## Boundaries

- Always: work on a branch; keep diffs focused; run `mise run check` before saying "done".
- Ask first: editing an existing commitment or record; changing CI; publishing any new digest.
- Never: commit secrets or `.env*`; edit generated files or lockfiles by hand; disable a failing
  test to make CI pass; push to `main` or force-push; sign, approve or accept on the owner's behalf.

## Git

- Conventional, imperative commit subjects ("fix: handle empty input").
- One logical change per commit; the repo must pass `mise run check` at each commit.

## Gotchas

- CI skips pushes to `main` that touch only `docs/**` or `**.md` files (see the `paths-ignore` in `.github/workflows/ci.yml`). Pull requests always run.
- The repo is public. Treat every added byte as published.
