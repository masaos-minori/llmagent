# Record an operator's per-call resolution as an audit event

## Priority
Low

## Summary
The documented per-call resolution step for a no-auto-retry outcome (`docs/41_db/db_10_audit_store.md`, "Per-call resolution after a Writer outage") records the operator's decision in the operator's own change record, because the audit store is append-only and no code path rewrites a stored outcome. The maintainer decided on 2026-12-12 that the decision also becomes an audit record: a new maintenance kind `resolve` appends one `maintenance_op` record that links to the original operation.

## Background
Verified against master at 9346491e3 (adversarial verification of 2026-12-12; labels per `skills/DESIGN.md`).

Confirmed as written:
- `EVENT_TYPES` in `scripts/audit_store/events.py` is a closed set with no operator-resolution member; `maintenance_op` records one query, export, or backup run and carries a closed `details_json` allow-list (`op`, `rows_returned`, `format`, `path_hash`, `backup_id`, `truncated`, plus the preview keys) (Explicit in code).
- The store is append-only with a hash chain; a resolution can only be a new record, never an edit of the original completion or intent record (Explicit in docs: `db_10_audit_store.md` "Append-only guarantees").
- Retention protects an intent record with no completion in the same stream and any row whose `write_outcome` is `outcome_unknown` (Explicit in code, `scripts/audit_store/retention.py` `protected_row`).

Added by verification:
- Retention decides "has a completion" by reading every record with outcome `ok` or `error` and matching its `idempotency_key_hash`, or its `operation_id` when the hash is empty, against the intent row (Explicit in code). A resolution record that carried the original `operation_id` or `idempotency_key_hash` with outcome `ok` would therefore be read as the completion and would remove the intent record's protection. The link must live in a field those lookups do not read.
- The maintenance kinds are a closed set (`purge`, `verify`, `hold`, `release`, `query`, `export`, `backup`), with closed argument names, required arguments, and reply fields in `scripts/audit_store/maintenance_protocol.py`. The Writer's `_execute` in `scripts/audit_store/writer_server.py` ends with an unconditional backup branch, so a kind added to the set without its own branch would run a backup. The CLI's `print_reply` ends with a release branch in the same way (Explicit in code).
- Each completed query, export, or backup run appends one `maintenance_op` record through the Writer's normal append path, and the maintenance socket accepts only allow-listed uids (Explicit in code).
- The documentation change of `issues/done/20261210-143551_audout001_audit-outage-evidence.md` is already in master.

## Problem
The resolution of an uncertain write is not part of the audit trail, so a later reader of the trail sees the unresolved state and has to find the operator's change record elsewhere.

## Reason for Change
Keeping the decision next to the evidence makes the trail self-explanatory. It needs a contract change, so it was a maintainer decision: decided on 2026-12-12.

## Implementation Intent
Maintainer decision of 2026-12-12: add the maintenance kind `resolve`, which appends exactly one `maintenance_op` record with `op` set to `resolve`. The record links to the original operation through a new allow-listed details key that holds the original `operation_id`. The record leaves the `operation_id` and `idempotency_key_hash` fields empty and does not add an outcome that retention reads as a completion, so retention and the audit-backed reconciler cannot mistake it for the completion record. Only the maintenance allow-list uids can append it. The record carries the link only; it does not carry a verdict or free text.

## Target Files or Areas
Confirmed likely areas: `scripts/audit_store/events.py` (allow-list), `scripts/audit_store/maintenance_protocol.py` (kind, argument, reply field), a new resolve module under `scripts/audit_store/`, `scripts/audit_store/writer_server.py` (dispatch), `scripts/audit_store/maintenance_cli.py` (command), the matching tests under `tests/audit_store/`, `docs/41_db/db_10_audit_store.md`, and `docs/22_mcp/mcp_06_05_reading-audit-logs.md`.

## Required Changes
- Add the allow-listed link key and the kind `resolve` with its required argument and reply field.
- Implement the append: check that the named operation exists in the store, then append one `maintenance_op` record that links to it.
- Dispatch the kind explicitly in the Writer and add the CLI command, each before the existing default branch.
- Update the runbook step 5 and the contract documentation.

## Constraints
- No rewrite of a stored record; the hash chain stays valid.
- Closed vocabularies and the `details_json` allow-list change only through the contract module.
- The resolution record MUST NOT be readable as a completion record by retention or by the audit-backed reconciler.
- The event shape is the one decided above; do not add fields to it.

## Acceptance Criteria
- A resolution appends exactly one record linked to the original operation, and the original records are unchanged.
- A purge after a resolution still protects an intent record that has no completion, and the hash chain verifies.
- A request for an operation that does not exist is refused and appends nothing.
- The runbook describes the recorded resolution and no longer says that the store holds none.

## Testing Expectations
Contract tests for the new kind, argument, reply field, and allow-list key; an append-only and hash-chain test; a retention interaction test; a dispatch test for the Writer; a CLI test; and the documentation checks.

## Documentation Impact
`docs/41_db/db_10_audit_store.md` (contract and runbook) and `docs/22_mcp/mcp_06_05_reading-audit-logs.md` (operator commands).

## Out of Scope
- The audit-backed reconciler (`issues/done/20261211-102349_audout002_audit-backed-reconciler.md`, planned).
- Rewriting or deleting any stored record.
- Recording the operator's verdict or reason.

## Dependencies
- None required. The documentation change of `issues/done/20261210-143551_audout001_audit-outage-evidence.md` is already in master. The audout002 Plan also edits the maintenance protocol module and two documents in different places; the two need no order.

## Unresolved Questions
- Whether a second resolution of the same operation should be refused or recorded as another record (`不明`; this issue records each request as its own record).
- Whether the record should later carry a verdict from a closed vocabulary (`不明`; out of scope here by the decision).

## AI Implementation Instruction
Implement only the decided shape. Keep the append path, the dispatch, and the CLI branches explicit so that no new kind reaches a default branch. Stop and report if a retention or reconciler interaction contradicts the constraints.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261211-102350
- **Related target files**: scripts/audit_store/events.py, scripts/audit_store/maintenance_protocol.py, scripts/audit_store/writer_server.py, scripts/audit_store/maintenance_cli.py, docs/41_db/db_10_audit_store.md, docs/22_mcp/mcp_06_05_reading-audit-logs.md
