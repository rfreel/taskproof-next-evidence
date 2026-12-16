# Verification evidence custody template

This is a public, data-only template for recording verification commitments and independently reviewed results. It contains no private source, payloads, receipts, credentials, internal identifiers, or deployment configuration.

## Separation of duties

- **Worker:** implements and tests, records exact revision and evidence digests, and marks results as worker observations.
- **Custodian:** holds the frozen contract, oracle, and evidence independently of the worker, checks exact bytes, and records direct observations.
- **Owner reviewer:** examines the scope, controls, distinct failure cases, outstanding gaps, and custody evidence before recording a decision. A worker cannot sign or approve for the owner.

A public commit timestamps a commitment to bytes. It does not prove authenticity, execution, custody, or acceptance. A digest does not grant authority. A repository that the worker can write is not by itself independent custody.

## Use

1. Keep private artifact contents with the authorized custodian. Publish only explicitly authorized, non-sensitive digests.
2. Copy `templates/verification-record.json` into a new evidence record; use actual observed values only, leave unavailable properties as unverified.
3. Have the independent reviewer use `templates/owner-acceptance.md`. For device checks use `templates/browser-observation.md`; for workflow origin use `templates/workflow-origin.md`.
4. Never overwrite a prior observation or decision. Make a new record referencing the preceding commitment and exact revision. No automatic acceptance, approval, protected action or release.

CI here only checks the repository itself (`mise run check`); no automatic evidence runners or deployment keys are included. GitHub's repository history is not a substitute for separate administration or independent observation.
