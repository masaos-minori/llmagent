# Record an operator's per-call resolution as an audit event

## Priority
Low

## Summary
The documented per-call resolution step for a no-auto-retry outcome (`docs/41_db/db_10_audit_store.md`, "Per-call resolution after a Writer outage") records the operator's decision in the operator's own change record, because the audit store is append-only and no code path rewrites a stored outcome. Decide whether the decision should also become an audit record, and if so define it.

## Background
- `EVENT_TYPES` in `scripts/audit_store/events.py` is a closed set with no operator-resolution member; `maintenance_op` records one query, export, or backup run and carries a closed `details_json` allow-list (Explicit in code).
- The store is append-only with a hash chain; a resolution can only be a new record, never an edit of the original completion or intent record (Explicit in docs: `db_10_audit_store.md` "Append-only guarantees").
- Retention protects an intent record with no completion in the same stream and any `outcome_unknown` row; a resolution record would change what is protected only if it is linked to them (Explicit in docs).

## Problem
The resolution of an uncertain write is not part of the audit trail, so a later reader of the trail sees the unresolved state and has to find the operator's change record elsewhere.

## Reason for Change
Keeping the decision next to the evidence would make the trail self-explanatory. It needs a contract change, so it is a maintainer decision, not an implicit extension of the documentation change.

## Implementation Intent
Obtain the maintainer's decision first (add an event type or a `maintenance_op` operation, its fields, who may append it, and how it links to the original operation). Only then plan the contract, writer, and documentation changes.

## Target Files or Areas
Unknown (to be confirmed by the plan). Likely areas: `scripts/audit_store/events.py`, `scripts/audit_store/maintenance_cli.py`, `docs/41_db/db_10_audit_store.md`.

## Required Changes
- Record the maintainer's decision on the event shape and the append path.
- Implement and test the append path and the link to the original operation.
- Update the runbook step 5 and the contract documentation.

## Constraints
- No rewrite of a stored record; the hash chain stays valid.
- Closed vocabularies and the `details_json` allow-list change only through the contract module.
- Do not invent the event shape: stop and ask the maintainer.

## Acceptance Criteria
- A resolution appends exactly one record linked to the original operation, and the original records are unchanged.
- The runbook describes the recorded resolution and no longer says that the store holds none.

## Testing Expectations
Contract tests for the new event, an append-only and hash-chain test, and the documentation checks.

## Documentation Impact
`docs/41_db/db_10_audit_store.md` (contract and runbook).

## Out of Scope
- The audit-backed reconciler (`issues/20261211-102349_audout002_audit-backed-reconciler.md`).
- Rewriting or deleting any stored record.

## Dependencies
- Depends on the documentation change of `issues/done/20261210-143551_audout001_audit-outage-evidence.md`, now planned.

## Unresolved Questions
- 不明: whether the maintainer wants a resolution record at all.
- 不明: the event shape, the appender, and the link field.

## AI Implementation Instruction
Do not design the event yourself; ask the maintainer and record only the stated decision. Stop and report if no decision is given.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261211-102350
- **Related target files**: N/A: not yet confirmed
