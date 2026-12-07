# Implement audit store retention, the maintenance socket and hash-chain integrity verification

## Priority
Medium

## Summary
Add the Audit Writer's maintenance path: a second, stricter socket, bounded retention purge with legal holds and a retention anchor, and hash-chain and sequence-gap verification. This is the first of three Issues split from the audit operations Issue (`issues/20261201-182230_auditsql005_audit-ops-recovery-query.md`); capacity and health, and backup, restore and query, are separate Issues.

## Background
Evidence labels follow `skills/DESIGN.md`.

- `Explicit in code`: `audit.sqlite` has no purge path today. `scripts/audit_store/store.py` opens an append-only connection whose authorizer denies `DELETE`, `UPDATE` and DDL, and its docstring states that the maintenance connection for retention is out of its scope. `scripts/audit_store/ddl.py` already defines `audit_retention_state` and `audit_legal_holds`, and `audit_stream_heads` holds the last hash per stream.
- `Explicit in code`: the stored hash chain is recomputable: `compute_record_hash` and `recompute_from_stored_row` exist in `scripts/audit_store/store.py`.
- `Documentation only`: ADR-018 (`docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md`) fixes one write owner and a fail-closed runtime path; retention thresholds and the query interface are outside it.
- `Documentation only` (owner decisions of 2026-12-07): `retention_days` 365 and `batch_rows` 1000 as initial configuration values.
- Findings carried from the 2026-12-02 and 2026-12-07 verification of the parent Issue: (a) purging a prefix breaks a chain that starts at sequence 1, so retention needs a recorded anchor (the last deleted `record_hash` and sequence) and verification starts from it; (b) a retention purge must itself append a `retention_purged` event, so the maintenance connection both appends and deletes while the runtime connection never deletes; (c) the generic recovery code under `scripts/db/` and the Agent-layer maintenance job registry must not host audit maintenance.
- The Writer process and its runtime IPC are planned by the Plan for `issues/done/20261207-093603_auditwriter001_audit-writer-process-ipc.md`; this Issue extends that Writer.

## Problem
The store grows without bound, a purge cannot be done safely by any process, and missing or modified events cannot be detected, although `audit.sqlite` is the system of record.

## Reason for Change
Bounded retention and integrity verification are prerequisites for running the store in production, and the maintenance socket is the boundary that lets deletion exist without giving the runtime socket a delete request.

## Implementation Intent
- Keep retention and verification inside the Writer domain; do not reuse the generic recovery code and do not register audit maintenance in the Agent-layer registry.
- Add a second socket with a stricter mode and its own allow-list; the runtime socket keeps no delete, query or maintenance request.
- Use a separate maintenance connection whose authorizer permits `DELETE` only on `audit_events` and the retention tables, and append the `retention_purged` event through the same Writer.
- Each purge batch is one `BEGIN IMMEDIATE` transaction deleting at most `batch_rows` oldest rows per stream that are older than the cutoff, not covered by `audit_legal_holds`, and not an intent without a matching completion or a terminal `outcome_unknown`; it updates `audit_retention_state` (anchor hash, anchor sequence, counts) in the same transaction.
- Verification walks each stream in sequence order from the retention anchor, recomputes `record_hash`, and reports gaps and mismatches; a bounded verification (last N events per stream plus head consistency) runs at Writer startup and a full verification is an operator command.
- Fail closed: never recreate an empty store automatically.

## Target Files or Areas
- `scripts/audit_store/` (maintenance connection, retention, verification, maintenance socket handling, a maintenance command entry point)
- `config/audit_writer.toml` (the Writer configuration file introduced by the Writer Plan) for `retention_days`, `batch_rows` and the maintenance socket settings
- `deploy/setup_services.sh` and `deploy/deploy.sh` only if the maintenance socket needs a run-directory or copy change (`Unknown` until the Writer Plan lands)
- `docs/41_db/db_10_audit_store.md` and `docs/41_db/db_08_active_databases.md` (retention, anchor and verification behavior)
- `tests/audit_store/` and `tests/integration/` (new tests)

## Required Changes
- Maintenance socket: a second Unix socket in the Writer with a stricter mode and a separate allow-list, accepting only maintenance requests (`purge`, `verify`); the runtime socket's request set is unchanged.
- Maintenance connection: a second `AuditStore`-style connection with an authorizer that allows the retention `DELETE` and the retention state `UPDATE` only; the runtime authorizer is unchanged.
- Retention: bounded batch purge as described in Implementation Intent; legal-hold and incomplete-operation protection; persisted retention state; deleted, blocked and failed counts; a `retention_purged` event per run.
- Integrity: `verify` (full, from the anchor) and the bounded startup check; sequence-gap and hash-mismatch reporting; transactional stream-head updates are preserved.
- Configuration: `retention_days` (initial 365), `batch_rows` (initial 1000) and the maintenance socket settings in the Writer configuration.

## Constraints
- DELETE is possible only on the maintenance connection; the runtime path stays append-only (ADR-018 INV-01).
- The audit event contract, `ERROR_CODES` and the canonical DDL are unchanged unless a new column is required, in which case `rules/persisted-schema-change.md` applies and the new canonical shape is decided with its own identity stamp.
- No raw SQL crosses any socket; requests are fixed commands with typed arguments.
- Documentation is written in English and states current behavior only.

## Acceptance Criteria
- Retention runs in bounded transactions; legal holds and incomplete operations are never deleted.
- After a purge the anchor is recorded and `verify` passes from the anchor; before it, a removed or modified row is reported with its stream and sequence.
- The runtime socket refuses a maintenance request; the maintenance socket refuses a caller that is not on its allow-list.
- A purge appends a `retention_purged` event and the maintenance connection cannot delete from a table outside the retention set.
- The Writer never recreates an empty store; startup verification failure refuses to serve and reports the typed state.

## Testing Expectations
- Unit tests: batch bound, legal-hold and incomplete-operation protection, anchor update, authorizer allow-list, verification of gaps and mismatches, request-set separation between the two sockets.
- Integration test: append, purge, verify across a purge boundary, tamper with a row and detect it, restart with startup verification.
- Full validation per `rules/toolchain.md`; documentation checkers for the touched domains.

## Documentation Impact
Yes: `docs/41_db/db_10_audit_store.md` (retention, anchor, verification, maintenance socket) and `docs/41_db/db_08_active_databases.md` (lifecycle and permissions lines). Record intent, boundaries, failure behavior and operational notes; no implementation-reference duplication.

## Out of Scope
- Capacity monitoring and health mapping (`issues/20261207-100130_auditops002_audit-capacity-health.md`).
- Backup, restore, query and export (`issues/20261207-100130_auditops003_audit-backup-restore-query.md`).
- The Writer process and runtime IPC (the Writer Plan), the legacy JSON Lines removal, and the generic recovery code of the other stores.

## Dependencies
- Depends on `issues/done/20261207-093603_auditwriter001_audit-writer-process-ipc.md`: its Plan creates the Writer, its socket and `config/audit_writer.toml`; implement this Issue after that Plan's procedures are executed.
- Blocks `issues/20261207-100130_auditops003_audit-backup-restore-query.md` (query and export are served on the maintenance socket) and `issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md`.
- Related, no order: `issues/20261207-100130_auditops002_audit-capacity-health.md`.
- Supersedes the retention and integrity parts of `issues/20261201-182230_auditsql005_audit-ops-recovery-query.md`.

## Unresolved Questions
- 不明: the maintenance socket path, mode and allow-list entries (recommended: a sibling of the runtime socket in the same owner-only run directory, allow-list of the operator uid).
- 不明: the number of events verified at startup per stream (recommended: 1000).
- 不明: how the operator invokes `purge` and `verify` (recommended: a command in the Writer entry point's module that connects to the maintenance socket).
- `Needs confirmation`: whether a new column is needed for the anchor beyond the existing `audit_retention_state` columns; the existing columns appear to hold the counts and result only.

## AI Implementation Instruction
- Keep all maintenance inside the Writer domain; do not touch `scripts/db/recovery_*` or the Agent-layer maintenance registry.
- Never add a delete, update or query request to the runtime socket.
- Stop and report when a value beyond `retention_days` and `batch_rows` is needed and not approved, and when a schema change is required.
- Do not deploy or touch `/opt/llm`.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261207-100130
- **Related target files**: `scripts/audit_store/`, `config/audit_writer.toml`, `deploy/setup_services.sh`, `deploy/deploy.sh`, `docs/41_db/db_10_audit_store.md`, `docs/41_db/db_08_active_databases.md`
