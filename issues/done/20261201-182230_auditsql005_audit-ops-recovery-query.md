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
- Depends on issues/done/20261201-182227_auditsql002_audit-event-store-contract.md (done) and issues/done/20261201-182229_auditsql004_audit-intent-before-dispatch.md (its intent gate landed in commit `e1f441e42`).
- Depends on issues/20261207-093603_auditwriter001_audit-writer-process-ipc.md: the Writer process and IPC that this Issue extends with a maintenance socket do not exist yet (added 2026-12-07). Plan this Issue only after that Issue has a Plan.
- Depended on by issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md.
- Unblocks the audit-query delegation in `issues/20261201-180801_healthdocs003_mcp-health-doc-rebuild.md` (that issue must not document a SQLite query command until this interface exists).

## Unresolved Questions
- 不明: retention periods, capacity thresholds, and the policy that permits READ operations when the Writer is down; the memo names them as required but gives no values.
- 不明: the location of the maintenance job registry, the filesystem capacity monitor, deployment backup and restore scripts, and the runbook sources.
- Assumption: this issue is large; the plan stage may split retention and capacity from backup, restore, query, and integrity.

## AI Implementation Instruction
- Implement operational controls inside the Writer domain only; do not modify the generic recovery code for other stores.
- Do not add a raw SQL path or a JSON Lines reader.
- Stop and report when a threshold or retention value is needed and not approved.

## Adversarial Verification (2026-12-02)
- Confirmed: `scripts/db/recovery_restore.py`, `recovery_verification.py`, `recovery_classification.py` exist; also present and not listed: `recovery.py`, `recovery_drill.py`, `rotation.py`, `maintenance.py`, `write_gate.py`, `artifact_retention.py`. `docs/22_mcp/mcp_06_05_reading-audit-logs.md` and `mcp_06_10_health-reasons-and-error-kinds.md` exist.
- Resolved (was 不明): the maintenance job registry is `scripts/agent/services/maintenance_jobs.py` (`StoreTarget`, `MaintenanceJob`, `OperationProfile`, `profile_for`) with `db_maintenance_service.py` and `rag_maintenance_service.py` as consumers. It is an Agent-layer registry keyed by `StoreTarget`. Adding `AUDIT` to it would put audit maintenance under the Agent, which contradicts Writer-only ownership; audit maintenance must not be registered there (Writer maintenance is a separate authenticated path).
- Resolved (was 不明): there is no filesystem capacity monitor for the SQLite stores. `disk_usage`/`capacity` appear only in `cmd_session.py`, `mcp_dedup*.py`, and `eventbus/health_route.py`. ADR-008 DD-26 states capacity monitoring is mandatory for five stores and "not yet implemented"; the thresholds are configuration-managed and not fixed by the ADR. So this issue builds the first capacity monitor, and the missing threshold values are legitimately an owner input recorded in `audit_writer.toml`, not a gap in the ADR.
- Resolved (was 不明): deployment scripts are `deploy/deploy.sh`, `deploy/init_db.sh`, `deploy/setup_services.sh`; no backup or restore script exists in `deploy/` (db_08 also states "No backup schedule is defined by the code in this repository"). Backup and restore here is new code plus a runbook, not an extension of a script.
- Defect: "Online Backup API" plus "preserve the original" plus "atomic activation" is a Writer-stopping operation: restoring while the Writer holds the file open and clients are connected is unsafe. The issue does not state that restore requires Writer stop and that side-effecting tools are unavailable during it; this must be explicit (restore = Writer down, restore, validate, start; clients see ordinary outage behavior).
- Defect: hash-chain verification and retention conflict. Purging old rows breaks a chain that starts at sequence 1. The design needs a retention anchor: when a prefix is deleted, record the last deleted `record_hash` and sequence in `audit_retention_state`, and verification starts from that anchor. The issue lists `audit_retention_state` but never says what it must hold for this reason.
- Defect: "audit the export operation itself" and "DELETE permission limited to the maintenance path" require maintenance operations to also emit audit events; the retention purge must append a `retention_purged` event inside the same Writer, which means maintenance both appends and deletes. The runtime-versus-maintenance connection split from issue 002 must allow append on both and delete only on the maintenance connection.
- Defect: the `healthdocs003` dependency is one-way (this issue unblocks it), but `mcp_06_05` is also in issue 006's removal scope; two issues edit the same document. Order: 005 rewrites it for the SQLite query interface, 006 removes remaining legacy text.
- Not confirmed: the Priority Medium claim "does not change dispatch safety" is only partly true, because capacity-critical and queue-full states stop side-effecting dispatch (stated in the issue's own Required Changes). Treat the availability mapping as safety-relevant and review it with issue 004.

## Adversarial Verification (2026-12-07)
- Confirmed at HEAD `0490a61b9`: `scripts/audit_store/` implements the store contract (event contract, canonical DDL with `audit_retention_state` and `audit_legal_holds`, identity check, append-only connection whose authorizer denies `DELETE`, `UPDATE` and DDL). `scripts/audit_store/store.py` states that the maintenance connection for retention is out of its scope, so this Issue still owns it. The five tables the 2026-12-02 notes rely on exist.
- Defect (the prerequisite is missing): the Writer process and its IPC do not exist. `scripts/agent/factory.py` and `scripts/mcp_servers/server.py` bind `UnavailableWriter()`, no Unix domain socket code exists in `scripts/`, and `SHARED-009` is open. The "maintenance socket", the query IPC request and the capacity sampler "in the Writer" in the Proposed Realization Approach all assume that process. No Issue implemented it, so `issues/20261207-093603_auditwriter001_audit-writer-process-ipc.md` was filed and is now a dependency.
- Confirmed: the other 2026-12-02 findings hold unchanged (the maintenance job registry is Agent-layer and must not host audit maintenance; there is no capacity monitor and no backup script; the restore-needs-Writer-stopped, retention-anchor and maintenance-also-appends defects).
- Confirmed: the auditsql004 dependency is met for code (the intent gate landed in `e1f441e42`), while that Plan's Execution Status still records its Writer-dependent phase as blocked.
- Still open: retention periods, capacity thresholds and the READ-when-Writer-down policy remain unapproved. The planning decision of 2026-12-07 is to hold this Issue until the Writer Issue has a Plan, then plan it with a structured dependency on it; a split into store-level work and Writer-level work remains an option for that planning step.

## Disposition (2026-12-07)
- Split, no Plan generated from this Issue. The five areas were separated into three Issues so each stays small and reviewable (owner decision of 2026-12-07): retention, maintenance socket and integrity verification in `issues/20261207-100130_auditops001_audit-retention-integrity.md`; capacity monitoring and health in `issues/20261207-100130_auditops002_audit-capacity-health.md`; backup, restore, query and export in `issues/20261207-100130_auditops003_audit-backup-restore-query.md`.
- Resolved here: the READ-when-Writer-down policy is decided by ADR-018 Decision 7 (a read-only operation is not audit-required and is never denied for lack of an audit record). Approved initial values: `retention_days` 365, `batch_rows` 1000, and capacity thresholds free disk 20% and 5%, store 1 GiB and 4 GiB, WAL 64 MiB and 256 MiB (degraded and critical).
- Planning order: the three new Issues depend on the Writer (`issues/done/20261207-093603_auditwriter001_audit-writer-process-ipc.md`), whose Plan creates the files they modify; they cannot freeze a Plan against files that do not exist yet, so they are planned after the Writer procedures are executed.

## Proposed Realization Approach
- Placement: `scripts/audit_store/maintenance.py` (retention, verify, backup, restore), `capacity.py` (sampler), `query.py` (filters), `export.py`. A separate maintenance entry point `python -m audit_store.maintenance <command>` run by an operator (and optionally scheduled), connecting to the Writer's maintenance socket (second socket with a stricter mode and a separate allow-list) so the runtime socket still cannot request deletion. Do not reuse `scripts/db/recovery_*` code; it may be read for the drill structure (`recovery_drill.py`) only.
- Retention: `retention_days` and `batch_rows` in `audit_writer.toml`; each batch is one `BEGIN IMMEDIATE` transaction deleting at most `batch_rows` oldest rows per stream that are (a) older than the cutoff, (b) not covered by `audit_legal_holds`, and (c) not an intent without a matching completion or a terminal `outcome_unknown`; update `audit_retention_state` (anchor hash, anchor seq, counts) in the same transaction; append a `retention_purged` event.
- Capacity: a sampler task in the Writer every N seconds recording DB size, WAL size, `shutil.disk_usage` of the data directory, queue depth, last commit time, write latency percentiles, timeout counts; maps to `healthy`/`degraded`/`critical` through configured thresholds; `critical` and `queue_full` set the Writer's readiness to not-ready so clients report side-effecting capabilities unavailable (same mechanism as issue 003). Expose it through the existing health response shape rather than a new format.
- Backup: `sqlite3.Connection.backup()` from the Writer into a staging path, then verify (`PRAGMA integrity_check`, identity match, last sequence, stream-head hash chain tail) and move into the backup directory with a manifest; backup runs while the Writer is live (Online Backup is safe), restore runs with the Writer stopped: validate candidate offline, rename the current file aside (`.pre-restore-<timestamp>`), atomic `os.replace` of the candidate, post-restore verification, rollback on failure; the original is kept on any unknown failure.
- Query: a fixed set of parameterized statements built from a whitelist of filter columns (no string-built SQL), mandatory `from`/`to` period and `limit` (hard cap), read-only connection (`mode=ro`) opened by the Writer process, returned through a `query` IPC request on the maintenance socket; no `SELECT` text ever crosses the boundary.
- Export: JSON and CSV written with `0600` to an operator-specified directory under an allowed root, `orjson` for JSON, CSV escaping against formula injection (prefix cells starting with `=`, `+`, `-`, `@`); JSON Lines only as an output option, generated from rows, never read back. Reuse the DTO redaction rules so exports cannot contain paths or URLs not already in the store.
- Integrity: `verify` walks each stream in sequence order from the retention anchor, recomputing `record_hash`, reporting gaps and mismatches; startup verification checks only the last N events per stream plus head consistency (bounded), periodic full verification is a scheduled maintenance command.
- Recovery drill: an integration test that appends events, backs up, corrupts the live file, confirms the Writer refuses to start (no auto-recreate), restores, and verifies the chain; this also serves as the documented drill.
- Documents: new audit query runbook and backup/restore runbook in `docs/` (English), `mcp_06_05` rewritten for the query command, recovery matrix row in ADR-008 and `db_07` updated per issue 001.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261201-182230
- **Related target files**: `scripts/audit_store/`, `scripts/db/recovery_restore.py`, `scripts/db/recovery_verification.py`, `scripts/db/recovery_classification.py`, `docs/22_mcp/mcp_06_05_reading-audit-logs.md`
