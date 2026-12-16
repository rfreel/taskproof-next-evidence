# Local evidence REPL

Requires Python 3.10+; no packages, credentials, network, cloud runner or CI required. Run in the repository root:

```sh
make check
make preflight
make repl
```

Without make, run `python3 -B -m unittest discover -s tools -p 'test_*.py'` and `python3 -B tools/evidence.py repl`.

The REPL reads one UTF-8 JSON command per line and prints exactly one JSON result. EOF ends the session. It is a command dispatcher, not a language evaluator.

Example commands (public metadata only, or private files on your local device):

```json
{"op":"help"}
{"op":"check-file","path":"templates/verification-record.json"}
{"op":"check-file","path":"commitments/revision-209ec067.json"}
```

Additional commands: `check` with an inline `record`; `digest` with a relative `path` and lowercase `expected_sha256`; `reconcile` with an `inventory` containing exact `expected` and `observed` arrays of objects `{"id":"synthetic","sha256":"<64 lowercase hex characters>"}`. The same check, digest and reconcile operations are available as one-shot CLI commands.

By default the file-read root is the present directory. To use a separately held evidence folder, supply `--root /path/to/authorized/folder` before the command. The checker reads bounded regular files, checks for ordinary concurrent file changes, and never emits file contents. Path restrictions are an application guard, not an OS sandbox.

## What the checks prove

- **VALID_METADATA_ONLY:** syntactically and semantically consistent worker record, not verified observations.
- **DIGEST_MATCH:** the observed local bytes match the supplied fingerprint, not authentic provenance.
- **COMMITMENTS_MATCH_ONLY:** nonempty expected and observed metadata inventories agree; this is not direct reconciliation of protected effects.
- **INVALID_RECORD, DIGEST_MISMATCH, COMMITMENT_FINDINGS, BLOCKED:** discrepancy or unsupported/unavailable input. No acceptance. Blank templates and local commitments can be valid metadata while all acceptance properties remain unverified.

All outcomes explicitly deny independent verification, acceptance and release authority. A worker-supplied origin or custody claim cannot certify independence. Independent custody, actual effect reconciliation, browser and device testing and owner review use the existing frozen private contract and evidence. This public validator is an auxiliary metadata tool; it does not change the private acceptance oracle, operate production, or count its tests as independent review.

CLI exit status: 0 for successful metadata validation/digest match/inventory match, 1 for comparison findings, 2 for invalid or blocked input. REPL returns a result per bounded line and does not automatically retry or submit anything. An incomplete or oversized input line ends the session with status 2.

No workflows are installed. The owner must separately administer and pin any authoritative checker; the public Git history alone is not independent custody. Do not put actual private payloads, keys, receipts, or raw dossier contents in public commits.
