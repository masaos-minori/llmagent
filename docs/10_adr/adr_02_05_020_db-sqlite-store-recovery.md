---
title: "ADR-020: Recovery and Schema-Mismatch Policy for the SQLite Stores"
area: governance
tags:
  - system
  - sqlite
  - recovery
related:
  - adr_02_05_008_db-sqlite-store-separation.md
  - adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md
  - adr_02_01_018_platform-audit-writer-process-boundary.md
  - db_07_api_and_operations-recovery-and-reference.md
  - db_06_api_and_operations-maintenance-and-rotation.md
  - governance_01_documentation-policy.md
---

# ADR-020: Recovery and Schema-Mismatch Policy for the SQLite Stores

## Keywords

- sqlite
- recovery policy
- restore
- schema mismatch

## Status

Accepted

## Summary

This ADR fixes how a damaged or mismatched SQLite store is handled: the safety boundary for recovery from physical corruption (ADR-020 DD-01 to ADR-020 DD-08) and the schema-mismatch rule (ADR-020 DD-09). The stores, their ownership, backup, retention, and capacity policy are owned by [ADR-008](adr_02_05_008_db-sqlite-store-separation.md). These decisions were ADR-008 decisions until the split of 2026-12-24.

## Context

### Problem

Without an explicit safety contract, recovery across several SQLite files is dangerous: a mechanism that cannot tell physical corruption from temporary lock contention may act on a healthy DB, and restoring from an unverified backup or by non-atomic overwrite can lose both original and backup.

### Constraints

- Single host with multiple processes execution
- operator-restore is currently a manual, operator-initiated CLI operation, not an automatic process at startup
- `rag.sqlite` and `session.sqlite` are recreated on a schema change (recreate policy). `workflow.sqlite` and `eventbus.sqlite` follow the same current-only policy: the startup gate accepts only the current canonical schema, refuses any file whose shape does not match the current canonical schema by the shared fingerprint, and a refused file is archived and recreated by the operator (see `db_03_architecture_and_schema-migration-and-scaling.md` section 8). Migration mechanism design and schema-version mappings are out of scope for this ADR; no migration mechanism exists.

## Assumptions

- The stores and their separation are those of [ADR-008](adr_02_05_008_db-sqlite-store-separation.md)
- Backups are the archives that ADR-008 describes, verified once at archive time, not continuously verified Snapshots

## Decision

### Recovery Category Glossary

- **initialization**: Creating a fresh, empty database or required schema when no valid database exists (`scripts/db/create_schema.py`; section 11 "DB Recreation Procedure").
- **schema-repair**: Correcting a missing or incompatible schema by archiving the refused file and recreating it from the current canonical DDL (section 11 "DB Recreation Procedure"); recreation is the only repair path.
- **logical-repair**: Correcting application-level inconsistencies while the SQLite file remains physically valid (`RagMaintenanceService.consistency()` in `scripts/agent/services/rag_maintenance_service.py`).
- **derived-data-rebuild**: Recreating data derived from an authoritative source (`RagMaintenanceService.rebuild_fts()` in `scripts/agent/services/rag_maintenance_service.py`; `rag.sqlite`-only per ADR-020 DD-07).
- **physical-recovery**: Restoring usability after SQLite file corruption (`DbCondition.CORRUPTION` path in `scripts/db/recovery.py`; the `DbCondition` states are listed in ADR-020 DD-01).
- **operator-restore**: Restoring a validated backup through an operator-controlled procedure (ADR-020 DD-02 to ADR-020 DD-04 and ADR-020 DD-07; Invariant INV-06).

### Recovery Policy Matrix

| Field | rag.sqlite | session.sqlite | workflow.sqlite | eventbus.sqlite | mcp_dedup.sqlite | mdq.sqlite | audit.sqlite |
|---|---|---|---|---|---|---|--- |
| Supported recovery source | verified backup from operator for `documents`/`chunks`; FTS5 and Vector Index rebuilt from `chunks` (ADR-020 DD-07) | verified backup from operator, usable only when it matches the current canonical schema (a backup is never a migration source) | no automated recovery source (auto-restore prohibited per ADR-020 DD-07; manual operator handling) | no automated recovery source (auto-restore prohibited per ADR-020 DD-07; manual operator handling) | none (no backup, recreation) | none (rebuilt by `index_paths` and `refresh_index`) | verified backup generation from the operator, accepted only after its identity row, whole hash chain, and stream heads match the live store (ADR-020 DD-02, ADR-020 DD-03, ADR-008 DD-28); the archived generation is the evidence copy |
| Automatic restore allowed or prohibited | allowed only inside an operator-initiated `recover_corruption()` call (per ADR-020 DD-07) | allowed only inside an operator-initiated `recover_corruption()` call (per ADR-020 DD-07) | prohibited (INV-06) | prohibited (INV-06) | prohibited | not applicable (rebuild, not restore) | prohibited (no automatic migration, no automatic empty recreation; the refusal is reported to the caller) |
| Manual restore allowed or prohibited | allowed | allowed | operator intervention only | operator intervention only | not applicable (recreation, not restore) | not applicable (rebuild, not restore) | allowed, operator-initiated and offline: the validated generation is activated by rename and the file it replaces is kept; the run refuses while the maintenance socket answers (ADR-020 DD-03, ADR-008 DD-28) |
| Operator approval requirement | required for manual restore | required for manual restore | required (manual operation only) | required (manual operation only) | required to resolve lost/recreated state before non-retryable replay | not applicable (rebuild, not restore) | required (the runbook records the previous and the new generation) |
| Physical integrity verification | independent validation before restore (INV-02) | independent validation before restore (INV-02) | not applicable (no automated restore) | not applicable (no automated restore) | not applicable | not applicable | independent validation before a copy is accepted (INV-02): its identity row, whole hash chain, and every stream head are compared with the live store; the installation marker rule is not used, because a copy is never treated as a live store |
| Rollback condition | atomic replacement leaves the original intact if a restore fails; a failure after the swap triggers whole-unit rollback via the quarantined original and its sidecars (ADR-020 DD-08) | same | not applicable (no automated restore) | not applicable (no automated restore) | not applicable | not applicable | not applicable (no automated restore) |
| Restore sidecar handling | quarantine-before-swap; candidate sidecars activated only with the swap; quarantine retained after a successful restore for operator manual judgment (ADR-020 DD-08) | same | not applicable (no automated restore) | not applicable (no automated restore) | not applicable | not applicable | not applicable (no automated restore); sidecars are archived with the file |
| Data-loss disclosure requirement | loss between backup point and failure time must be reported | same | same | same | not applicable (disposable; completed non-retryable replay is blocked, not restored) | not applicable (derived, rebuilt) | required: the archive path is recorded as the evidence location for the period the refused file covered |
| Schema-mismatch rule | refused and archived, then recreated; the corpus is re-ingested (ADR-020 DD-09) | refused and archived, then recreated; a conversation export with `/session export` (not an Episodic Memory recovery) is optional beforehand; session history and Episodic Memory are not carried over (ADR-020 DD-09) | refused (shared fingerprint) and archived with `rotate_all_dbs()`, then recreated; task history is not carried over (ADR-020 DD-09) | refused (shared fingerprint) and archived with `python -m eventbus.db_tools rotate`, then recreated; events and delivery state are not carried over (ADR-020 DD-09) | recreated empty (ADR-020 DD-09) | refused (shared fingerprint); the file is deleted and re-indexed (ADR-020 DD-09) | refused by the identity stamp and the shared fingerprint, then archived and recreated by the operator runbook; no in-place migration and no automatic empty recreation (`db_10_audit_store.md`) |

Future persistence domains: default policy is fail-closed—no automatic restore until an approved architectural decision defines its recovery policy.

### Decision Details

1. DD-01: Physical recovery must classify DB state (healthy/corruption/lock contention/permission failure/invalid format/missing/unknown) before acting. Lock Contention and Permission Failure must not be classified as physical corruption.
2. DD-02: A backup that is a restore candidate must have its own integrity verified independently before it replaces the target DB.
3. DD-03: Restore stages candidate in temporary location, verifies it, then atomically replaces target DB per current design limits. Target DB must not be overwritten before candidate passes verification.
4. DD-04: An Unknown or unclassifiable failure preserves the target DB and requires operator intervention instead of an automatic restore; `recover_corruption()` returns `action="preserved_operator_intervention_required"` for `DbCondition.UNKNOWN` and does not call `_restore_from_backup()`.
5. DD-05: Dry Run must not move, replace, Truncate, delete, or rewrite the target DB for any classification result.
6. DD-06: Corrupted DB is set aside as diagnostic copy before replacement. Retention/deletion left to operator manual judgment; no automatic deletion.
7. DD-07: Recovery policy defined per persistence domain: `rag.sqlite` derived indexes (FTS5, Vector Index) rebuilt from canonical data (`chunks` table), with canonical tables restored from a verified backup; `session.sqlite` restored from backup; `workflow.sqlite` and `eventbus.sqlite` prohibit automatic restore—manual operator handling only (no silent re-initialization).
8. DD-08: Restore-flow sidecar files (`-wal`/`-shm`) are handled as one unit with their main database file: at swap preparation the corrupt database's sidecars move into a quarantine directory, and staged candidate sidecars are activated only with the swap; a failure after the swap removes the swapped-in candidate and its sidecars and moves the quarantined original sidecars back to their database directory (whole-unit rollback); the quarantine directory and its contents are retained after a successful restore and never automatically deleted—removal is operator manual judgment, consistent with ADR-020 DD-06.
9. DD-09: Schema-mismatch rule (separate from physical-corruption recovery, ADR-020 DD-01 to ADR-020 DD-08): every database is accepted only when its shape matches the canonical shape (the shared fingerprint for `workflow.sqlite`, `eventbus.sqlite`, and `mdq.sqlite`; the create-only shape for `rag.sqlite` and `session.sqlite`). A refused file is archived and recreated by the operator; no migration exists and data is not carried over. A verified backup is a recovery source only when it matches the current canonical schema and is never a migration source. Preconditions: `session.sqlite` should have its conversations exported with `/session export` first (a conversation export, not an Episodic Memory recovery or migration mechanism), and neither session history nor Episodic Memory is carried over; `workflow.sqlite` is archived with `rotate_all_dbs()`; `eventbus.sqlite` with `python -m eventbus.db_tools rotate`; `rag.sqlite` is archived and its corpus re-ingested; `mcp_dedup.sqlite` is recreated empty; `mdq.sqlite` is deleted and re-indexed (`db_03_architecture_and_schema-migration-and-scaling.md` section 8e). The `tool_call_state` table of `workflow.sqlite` and the ledger of the same name in `mcp_dedup.sqlite` are separate tables.

### Scope

- **Target components**: `db/recovery.py`, `db/maintenance.py`, and the schema gates of the stores listed in ADR-008
- **Target processes**: every process that opens one of those stores
- **Target data**: the stores listed in ADR-008
- **Target Environment Profile**: production (the only supported execution mode)
- **Target APIs or processing paths**: `recover_corruption()`, schema validation at startup

### Out of Scope

- Automatic (unattended) triggering of operator-restore (currently operator-initiated only; automation requires a separate decision)
- Continuous backup verification and replication design

## Rationale

### 1. Primary Reason for Adoption — Data Integrity

Independent candidate verification and Atomic replacement protect against losing both the corrupted original and a good backup (see Context).

### 2. Second Reason for Adoption — Correctness (Recovery Safety)

Leaving the `workflow`/`eventbus` recovery policy undefined would give operators no action on failure, so this ADR defines it.

## Alternatives Considered

### Alternative A: Treat every DB-open failure as corruption and always restore from backup

- **Advantages:** Simple, with a single code path
- **Disadvantages:** A restore runs needlessly even for temporary Lock/Permission failures, risking recent writes
- **Reason for Rejection:** Rejected because it violates the classification invariant (Lock Contention and Permission Failure are not treated as Corruption).
- **Reconsideration Conditions:** Not applicable

### Alternative B: Leave workflow/eventbus unrecoverable by policy, permanently

- **Advantages:** No implementation work required
- **Disadvantages:** It becomes an unannounced permanent gap, and operators may mistakenly believe they can recover it like `rag`/`session`
- **Reason for Rejection:** Unrecoverability versus a manual operator procedure must be an explicit decision; this ADR adopts manual operator recovery.
- **Reconsideration Conditions:** Not applicable

## Consequences

### Positive Consequences

- physical-recovery operations become auditable against an explicitly documented safety contract
- Backup corruption or a partial restore is detected before it replaces a live DB

### Negative Consequences

- physical-recovery requires more steps (verifying, Staging, re-verifying, and Atomically replacing the candidate) than a simple single-copy implementation

### Operational Consequences

- Incident response needs a recovery procedure per DB
- Operators handle `workflow.sqlite`/`eventbus.sqlite` recovery and the deletion of set-aside corrupted DB copies manually (ADR-020 DD-06 and ADR-020 DD-07)

### Security Consequences

- Error Messages and Audit Records of physical-recovery operations must not include row-level DB content (Paths and exception text only)

## Invariants

- INV-01: A physical-recovery action is chosen only after classifying the DB state (healthy / corruption / lock contention / permission failure / invalid format / missing / unknown). Lock Contention and Permission Failure must not be classified as physical corruption.
- INV-02: A backup that is a restore candidate must be verified independently before it replaces the target DB.
- INV-03: The target DB must not be overwritten before the candidate passes verification. Replacement is done Atomically to the extent supported by the current design.
- INV-04: Dry Run must not move, replace, Truncate, delete, or rewrite the target DB for any classification result.
- INV-05: An Unknown or unclassifiable failure preserves the target DB and requires operator intervention instead of an automatic restore; `recover_corruption()` returns `action="preserved_operator_intervention_required"` for `DbCondition.UNKNOWN` and does not call `_restore_from_backup()`.
- INV-06: Automatic restore of `workflow.sqlite` and `eventbus.sqlite` is prohibited. Recovery is manual operator handling only, explicitly applying a policy different from `rag.sqlite` (rebuild) and `session.sqlite` (restore from backup).

## Failure Policy

### Fail-Fast Conditions

- Backup restore candidate fails independent verification
- Integrity check fails in an Unknown or unclassifiable way

### Fail-Open or Degraded Conditions

Not applicable. physical-recovery is designed as a Fail-Closed domain. When in doubt, it preserves the state and requires operator action instead of acting automatically.

### Retry Policy

- No automatic retry of recovery
- operator-restore is a single, operator-initiated attempt; no automatic retry loop

### Fallback Policy

Not applicable (no Fallback exists: a failed restore or an unclassifiable failure preserves the target DB and requires operator action, and no other database or empty replacement substitutes for it)

## Data Ownership and Persistence

- **System of Record**: defined by ADR-008; this ADR owns no data
- **Recovery Source**: for `rag.sqlite`/`session.sqlite`, verified backup files supplied by the operator. `workflow.sqlite`/`eventbus.sqlite` are not subject to automatic restore and are handled manually by the operator. `mcp_dedup.sqlite` is recreated empty by the operator and `mdq.sqlite` is rebuilt from the Markdown files; neither has a backup source.

## Verification

### Automated Tests

| Test | Verifies | Type | Blocking | Implementation |
|---|---|---|---|---|
| Lock Contention and Permission Failure are not classified as physical corruption | INV-01 | Regression | Yes | `tests/db/test_db_recovery.py::test_recover_lock_contention`, `tests/db/test_db_recovery.py::test_recover_permission_failure`, `tests/db/test_db_recovery.py::test_classify_error_lock_contention_via_sqlite_errorcode`, `tests/db/test_db_recovery.py::test_recover_missing_live_db_reports_missing_database` |
| Dry Run does not vacuum, restore, or otherwise act on the target DB for the covered classification results | INV-04 | Integration | Yes | `tests/db/test_db_recovery.py::test_recover_dry_run_healthy`, `tests/db/test_db_recovery.py::test_recover_dry_run_workflow_prohibited`, `tests/db/test_db_recovery.py::test_recover_dry_run_corrupt_file_unchanged` (bytes and directory of a corrupt WAL-mode database unchanged), `tests/db/test_db_recovery.py::test_run_integrity_check_keeps_rollback_journal_mode` |
| A `recover_corruption()` call specifying `workflow`/`eventbus` does not perform an automatic restore | INV-06 | Integration | Yes | `tests/db/test_db_recovery.py::test_recover_corrupt_workflow_prohibited`, `tests/db/test_db_recovery.py::test_recover_eventbus_target_is_unsupported` |
| A restore candidate with a corrupt or wrong-domain backup is rejected and the target DB is left untouched | INV-02, INV-03 | Unit | Yes | `tests/db/test_db_recovery.py::test_recover_bad_backup`, `tests/db/test_db_recovery.py::test_recover_wrong_domain_backup_rejected`, `tests/db/test_db_recovery.py::test_recover_wrong_domain_backup_leaves_db_untouched` |
| An unclassifiable integrity-check failure preserves the target DB and requires operator intervention | INV-05 | Unit | Yes | `tests/db/test_db_recovery.py::test_recover_unknown_preserved_operator_intervention_required` |

### Startup Validation

- A store whose shape does not match the canonical shape is refused (ADR-020 DD-09)

### Deployment Validation

- Check each DB Schema before and after deployment

### Runtime Monitoring

- Logs: recovery and refusal error events

### Manual Review

- Manual recovery of `workflow.sqlite`/`eventbus.sqlite` (INV-06): `agent_10_01` Manual Recovery

## Implementation Notes

- `recover_corruption()` rejects `workflow` with `no_recovery_allowed` and `eventbus` with `unsupported_target` (the Event Bus service owns `eventbus.sqlite`; `DbConfig` has no path for it), both before any integrity check, classifies the other targets through `_run_integrity_check()` and `_classify_error()`, and restores from a verified backup through `_restore_from_backup()`.

See Implementation References for the current file/symbol list.

## Known Deviations

N/A: no known deviation is registered for these decisions.

## Review Triggers

- An operator-restore trigger is proposed
- The recovery policy for `workflow.sqlite`/`eventbus.sqlite` changes from manual handling to an automated path
- A schema migration mechanism is proposed for any SQLite store, or replicated storage is introduced
- Failure history shows that the assumptions or the Failure Policy are no longer valid

## Approval

### Required Reviewers

- Architecture Owner
- Affected Component Owner
- Security Reviewer: when there is a security impact
- Operations Reviewer: when operations, monitoring, or recovery are affected
- Data Owner: when data ownership, schema, or retention are affected

### Approval Record

- **Approved By**: maintainer (repository owner; name not recorded)
- **Approval Date**: 2026-12-24
- **Approval Reference**: `docs/00_governance/governance_01_documentation-policy.md` ADR Acceptance Evidence Standard
- **Current Decision Approval**: the maintainer approved, in a statement in the session of 2026-12-24, moving the recovery and schema-mismatch decisions of ADR-008 into this ADR without changing their meaning. The earlier approvals of those decisions are recorded in ADR-008's Approval Record.

## Related ADRs

- ADR-008: SQLite store separation and lifecycle
- ADR-006: EventBus SQLite Persistence and SSE Delivery
- ADR-018: Audit Writer Process Boundary

## Implementation References

- `scripts/db/recovery.py` (`recover_corruption()`, `_run_integrity_check()`, `_restore_from_backup()`)
- `scripts/db/recovery_classification.py` (`DbCondition`, `_classify_error()`)
- `scripts/db/recovery_restore.py` (`_resolve_backup()`, `_stage_restore()`, `_quarantine_sidecar_files()`, `_stage_backup_sidecars()`)
- Tests — `tests/db/test_db_recovery.py`, `tests/integration/test_session_recovery.py`

## Completion Checklist

Acceptance conditions and their current state.

- [x] The problem to solve is clear
- [x] The Decision is narrowed to one primary design decision
- [x] The Decision is stated in clear terms such as mandatory, prohibited, canonical, or Fallback conditions
- [x] The reasons for adoption are explained from perspectives other than the current implementation
- [x] Substantive alternatives and the reasons for rejecting them are recorded
- [x] Positive Consequences are recorded
- [x] Negative Consequences are recorded
- [x] The impact on Security has been evaluated
- [x] The impact on Operations, Monitoring, and Recovery has been evaluated
- [x] Verifiable Invariants are defined
- [x] Exceptions or out-of-scope cases are clear
- [x] Each Invariant has a corresponding Verification (gaps: Verification > Manual Review)
- [x] Automatable verification does not rely only on Manual Review
- [x] The relationship with existing ADRs is recorded
- [x] The ADR does not contradict related Specifications
- [x] Discrepancies with the current implementation are registered as Known Issues
- [x] The Owner and required Reviewers are defined
- [x] Review Triggers are recorded
- [x] The ADR is registered in the ADR index and the Document Guides of related areas
