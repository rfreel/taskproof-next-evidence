---
name: verify-change
description: Verify a code change end to end before reporting it done. Use after any edit, before committing, or when asked to prove that something works.
---

# Verify a change

1. Run `mise run check` from the repo root. If `mise` is missing, run `./scripts/bootstrap.sh` first.
2. If it fails, read the first error, fix the cause (not the test), and rerun. Do not lower lint
   levels, add ignores, or skip tests to get green unless the user asked for that.
3. If the change has user-visible behaviour, exercise it once for real (run the CLI, hit the
   endpoint, open the page) and note what you saw.
4. Report: the commands you ran, the last 10 lines of `mise run check` output, and anything you
   could not verify and why.
