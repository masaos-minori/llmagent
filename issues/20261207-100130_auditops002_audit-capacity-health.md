# Implement audit store capacity monitoring and Writer health and readiness mapping

## Priority
Medium

## Summary
Add a capacity sampler to the Audit Writer, map its readings to a closed `healthy`, `degraded` and `critical` state through configured thresholds, and reflect that state in the Writer's readiness so side-effecting tools stop when the store is capacity-critical. Second of three Issues split from the audit operations Issue (`issues/20261201-182230_auditsql005_audit-ops-recovery-query.md`).

## Background
Evidence labels follow `skills/DESIGN.md`.

- `Explicit in code`: no capacity monitor exists for the SQLite stores. `disk_usage` and `capacity` appear only in `scripts/agent/commands/cmd_session.py`, the MCP dedup code and `scripts/eventbus/health_route.py`; no module monitors file size, WAL size or free disk of a store.
- `Documentation only`: ADR-008 states capacity monitoring is mandatory for the stores and not implemented, and leaves thresholds to configuration; ADR-018 Decision 7 fixes fail-closed availability for audit-required (side-effecting) operations and states that a read-only operation is never denied for lack of an audit record.
- `Explicit in code`: the client reads Writer availability through `AuditClient.is_available()` (`scripts/audit_store/client.py`), and the shared health contract carries an audit-availability field (`scripts/shared/mcp_health_contract.py`, read by `scripts/agent/shared/health_models.py`).
- `Documentation only` (owner decisions of 2026-12-07): thresholds, in degraded and critical order: free disk 20% and 5%, store size 1 GiB and 4 GiB, WAL size 64 MiB and 256 MiB, as initial configuration values.
- The Writer and its runtime socket are planned by the Plan for `issues/done/20261207-093603_auditwriter001_audit-writer-process-ipc.md`, whose `status` request exposes the queue depth and store state.

## Problem
Unbounded growth, a runaway WAL, disk exhaustion and a saturated queue are not observable, and a capacity-critical store would still be reported healthy until a write fails.

## Reason for Change
`audit.sqlite` is a system of record; a capacity-critical state must stop new side-effecting operations before records are lost, and operators need the readings to act.

## Implementation Intent
- A sampler task in the Writer records store size, WAL size, filesystem usage and free space of the data directory, queue depth, last successful commit time, write latency and timeout counts every configured interval.
- Map the readings to `healthy`, `degraded` or `critical` through the configured thresholds; a critical or queue-full state sets the Writer not ready, so clients report side-effecting capabilities unavailable through the existing availability mechanism; read-only operations continue as ADR-018 states.
- Expose the readings through the Writer's existing `status` request and the shared health shape; do not add a new health format.
- Never report a capacity-critical state as healthy.

## Target Files or Areas
- `scripts/audit_store/` (capacity sampler, threshold mapping, readiness integration with the Writer server and client availability)
- `config/audit_writer.toml` (thresholds and the sampling interval)
- `scripts/shared/mcp_health_contract.py` and `scripts/agent/shared/health_models.py` only if the closed capability vocabulary needs a reason code (`Unknown` until the design step)
- `docs/41_db/db_10_audit_store.md`, `docs/41_db/db_08_active_databases.md`, and a monitoring description in the document that owns operations health (`Unknown` until located)
- `tests/audit_store/` (new tests)

## Required Changes
- Sampler: the readings listed above, sampled by a task inside the Writer; no new process.
- Threshold mapping with the approved initial values and configuration keys for each threshold and the sampling interval.
- Readiness: a critical or queue-full state makes the Writer report not ready; the client's availability follows it; side-effecting tools stop and read-only operations do not.
- Exposure: the readings in the Writer `status` reply and the audit-availability field of the shared health body.

## Constraints
- The closed capability-state vocabulary (`ok`, `degraded`, `unavailable`) of the shared health contract is not widened; a capacity reason maps into it.
- Fail closed for side effects; read-only operations are never denied for lack of an audit record (ADR-018 Decision 7).
- No audit event contract change; no new persisted schema.
- Documentation is written in English and states current behavior only.

## Acceptance Criteria
- Each reading is sampled and a threshold crossing changes the state, covered by a test per threshold.
- A capacity-critical state reflects in the Writer readiness and in the client's availability, and a side-effecting call is refused while a read-only call is not.
- A capacity-critical state is never reported healthy.
- The readings are visible through `status` and the health body without a new format.

## Testing Expectations
- Unit tests for threshold mapping at each boundary with injected readings, the queue-full case, and the readiness-to-availability path.
- An integration test with a real Writer and an induced critical reading.
- Full validation per `rules/toolchain.md`; documentation checkers for the touched domains.

## Documentation Impact
Yes: `docs/41_db/db_10_audit_store.md` and `docs/41_db/db_08_active_databases.md` (capacity and readiness behavior), and the monitoring description in the operations health document. Record intent, thresholds' meaning, failure behavior and operational notes.

## Out of Scope
- Retention, the maintenance socket and integrity verification (`issues/20261207-100130_auditops001_audit-retention-integrity.md`).
- Backup, restore, query and export (`issues/20261207-100130_auditops003_audit-backup-restore-query.md`).
- Capacity monitoring for the other SQLite stores, and the Writer runtime IPC itself.

## Dependencies
- Depends on `issues/done/20261207-093603_auditwriter001_audit-writer-process-ipc.md`: its Plan creates the Writer, its `status` request and `config/audit_writer.toml`.
- Related, no order: `issues/20261207-100130_auditops001_audit-retention-integrity.md`.
- Blocks `issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md`.
- Supersedes the capacity and health parts of `issues/20261201-182230_auditsql005_audit-ops-recovery-query.md`.

## Unresolved Questions
- 不明: the sampling interval (recommended: 10 seconds) and the write-latency and timeout-count thresholds (recommended: report only, no state change, until measured).
- 不明: where the operations health document that should carry the monitoring description lives; locate it before planning.
- `Needs confirmation`: whether the shared health contract needs a new reason code or can carry a capacity reason through an existing one.

## AI Implementation Instruction
- Implement the sampler inside the Writer; add no process and no new health format.
- Do not widen the capability-state vocabulary; map capacity into it.
- Stop and report when a threshold beyond the approved values is needed, and when a health contract change is required.
- Do not deploy or touch `/opt/llm`.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261207-100130
- **Related target files**: `scripts/audit_store/`, `config/audit_writer.toml`, `scripts/shared/mcp_health_contract.py`, `scripts/agent/shared/health_models.py`, `docs/41_db/db_10_audit_store.md`, `docs/41_db/db_08_active_databases.md`
