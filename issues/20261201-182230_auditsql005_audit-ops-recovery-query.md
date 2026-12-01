# ops(audit): implement retention, capacity, recovery, health, query, and integrity controls for audit.sqlite

## Priority
Medium

## Summary
Implement, under Audit Writer ownership, the operational contract of a durable audit system of record: bounded retention with legal holds, capacity and health monitoring, backup and restore, parameterized query and export, and hash-chain integrity verification. Work package 5 of 6.

## Background
Evidence (Confirmed by repository reads, 2026-12-01):
- `scripts/db/recovery_restore.py`, `scripts/db/recovery_verification.py`, and `scripts/db/recovery_classification.py` exist as the generic recovery code for the current stores.
- `docs/22_mcp/mcp_06_05_reading-audit-logs.md` currently documents reading audit logs; the health document rebuild in `issues/20261201-180801_healthdocs003_mcp-health-doc-rebuild.md` delegates audit-query guidance to a runbook that does not yet have a SQLite query interface.

Evidence (Explicit in memo, not re-verified): the generic recovery code is designed for RAG, Session, and Workflow stores and does not own audit-specific append-only behavior, event sequencing, hash chains, legal holds, or Writer lifecycle.

## Problem
`audit.sqlite` is a system of record, so unbounded growth, WAL growth, disk exhaustion, schema drift, corruption, lock contention, and permission failures must be handled explicitly; deleting the legacy backend does not make the new store disposable. Operators also need parameterized querying, controlled export, and integrity verification without raw SQL access or a legacy JSON Lines reader.

## Reason for Change
The store cannot be run in production without retention, capacity health, recovery, and a query path; the documentation issue for MCP health waits on a defined query interface. It follows the Writer and the intent and completion contract, and it is Medium because it does not change dispatch safety.

## Implementation Intent
- Keep retention, capacity, health, backup, restore, query, export, and integrity verification inside the Audit Writer domain; do not reuse the generic recovery code for audit-specific behavior.
- Fail closed for side effects: when the Writer is unavailable, the queue is full, or disk is critical, side-effecting tools stop; READ operations continue only when policy permits; a capacity-critical state is never reported healthy.
- Never recreate an empty store automatically after corruption; empty recreation is an explicit operator action only.
- Exports must not reintroduce raw SQL; JSON Lines is allowed only as an output format generated from SQLite.

## Target Files or Areas
- The Audit Writer maintenance path in `scripts/audit_store/` (new, from the event-store issue)
- Reference only: `scripts/db/recovery_restore.py`, `scripts/db/recovery_verification.py`, `scripts/db/recovery_classification.py`
- The maintenance job registry, health-response and capability-availability implementation, filesystem capacity monitor, deployment backup and restore scripts, and the source files for the operator runbook (locations `Unknown` until found)
- `docs/22_mcp/mcp_06_05_reading-audit-logs.md` and the audit query runbook

## Required Changes
- Retention: bounded batch purge; legal holds; protection of incomplete operations and of intent and completion relationships; deleted, blocked, and failed counts; persisted retention state; DELETE permission limited to the Writer maintenance path.
- Capacity, health, and readiness: monitor database size, WAL size, filesystem usage, free disk, growth rate, write latency, queue depth, busy-timeout and IPC-timeout counts, retention lag, last successful commit, and hash-chain status; Writer unavailable stops side-effecting tools, queue full fails closed for intent writes, disk critical stops new side-effecting operations.
- Backup and restore: SQLite Online Backup API; coordinated checkpoints; backup integrity and identity verification (store UUID, generation, last sequence, stream-head hash); staged restore; pre-activation validation; atomic activation; post-restore validation; rollback; preserve the original on unknown failure.
- Query and export: parameterized read-only queries; period and result-count limits; filters for event type, service, operation, request, session, turn, workflow, task IDs, tool, outcome, error code, actor hash, and target ID; JSON and CSV export; JSON Lines only as a generated export format; audit the export operation itself; restrict export-file permissions.
- Integrity: hash-chain verification; sequence-gap detection; periodic and bounded startup verification; transactional stream-head updates.

## Constraints
- No raw SQL accepted, no legacy JSON Lines reader, no automatic empty recreation after corruption.
- Exports must contain no secrets, raw URLs, or absolute paths.
- Must use the Writer's append-only and maintenance separation from the event-store issue; DELETE only on the approved maintenance path.
- Follow `rules/persisted-schema-change.md` for any schema addition.

## Acceptance Criteria
- Retention runs in bounded transactions; legal holds and incomplete operations are not deleted.
- Capacity-critical state is reflected in health, and side-effecting tool availability follows Writer health.
- Corruption never triggers automatic empty recreation; restore candidates are validated before activation.
- Raw SQL is not accepted; exports contain no secrets.
- Missing or modified events can be detected.
- A recovery drill can be executed and verified.

## Testing Expectations
- Tests for bounded retention, legal-hold and incomplete-operation protection, capacity thresholds and health mapping, backup and restore validation and rollback, corruption handling, query filters and limits, export contents and permissions, hash-chain and sequence-gap detection.
- A recovery drill as an integration test or documented verification; full validation per `rules/toolchain.md`.

## Documentation Impact
Add or update the audit query runbook, backup and restore runbook, monitoring guide, retention and capacity description, and the recovery matrix entry; record the audit-query interface in the form that `issues/20261201-180801_healthdocs003_mcp-health-doc-rebuild.md` can delegate to.

## Out of Scope
- The Writer core and event contract, emission migration, intent and completion flow, and legacy removal; changing generic recovery code for the other stores.

## Dependencies
- Depends on issues/20261201-182227_auditsql002_audit-event-store-contract.md and issues/20261201-182229_auditsql004_audit-intent-before-dispatch.md; depended on by issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md.
- Unblocks the audit-query delegation in `issues/20261201-180801_healthdocs003_mcp-health-doc-rebuild.md` (that issue must not document a SQLite query command until this interface exists).

## Unresolved Questions
- 不明: retention periods, capacity thresholds, and the policy that permits READ operations when the Writer is down; the memo names them as required but gives no values.
- 不明: the location of the maintenance job registry, the filesystem capacity monitor, deployment backup and restore scripts, and the runbook sources.
- Assumption: this issue is large; the plan stage may split retention and capacity from backup, restore, query, and integrity.

## AI Implementation Instruction
- Implement operational controls inside the Writer domain only; do not modify the generic recovery code for other stores.
- Do not add a raw SQL path or a JSON Lines reader.
- Stop and report when a threshold or retention value is needed and not approved.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261201-182230
- **Related target files**: `scripts/audit_store/`, `scripts/db/recovery_restore.py`, `scripts/db/recovery_verification.py`, `scripts/db/recovery_classification.py`, `docs/22_mcp/mcp_06_05_reading-audit-logs.md`
