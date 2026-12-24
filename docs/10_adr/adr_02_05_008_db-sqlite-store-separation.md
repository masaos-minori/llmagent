---
title: "ADR-008: Separation and Lifecycle Policy for the SQLite Stores"
area: governance
tags:
  - system
  - sqlite
  - database-separation
related:
  - adr_02_01_002_platform-config-isolation.md
  - db_02_architecture_and_schema-schema-reference.md
  - db_07_api_and_operations-recovery-and-reference.md
  - agent_09_01_data-layer-session-db.md
  - eventbus_06_persistence_schema_and_replay.md
  - eventbus_05_dlq_offsets_and_delivery_semantics.md
  - agent_10_01_operations-and-observability-startup-and-health.md
  - governance_03_issue-and-uncertainty-management.md
  - adr_02_06_005_rag-source-derived-index-relationships.md
  - adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md
  - adr_02_01_004_platform-environment-failure-handling-policy.md
  - adr_02_01_018_platform-audit-writer-process-boundary.md
  - adr_02_04_013_eventbus-authentication-authorization.md
  - db_03_architecture_and_schema-migration-and-scaling.md
  - governance_01_documentation-policy.md
---

# ADR-008: Separation and Lifecycle Policy for the SQLite Stores

## Keywords

- sqlite
- database separation
- recovery policy
- backup

## Status

Accepted

## Summary

This ADR canonicalizes the SQLite stores listed in the Recovery Policy Matrix and their lifecycle policy: four platform-domain databases (`rag.sqlite`, `session.sqlite`, `workflow.sqlite`, `eventbus.sqlite`), the audit store (`audit.sqlite`, the fifth platform domain; `DbConfig` has paths only for rag, session, and workflow), and two non-domain stores (`mcp_dedup.sqlite`, `mdq.sqlite`), with per-store responsibilities, no cross-store Transactions, a limited sqlite-vec scope, and a backup method, Recovery, and data-retention rule per store (backup-retention policy is owned by the operations specification). It also fixes the safety boundary for recovery from physical corruption (see ADR-008 DD-14 to ADR-008 DD-21). ADR-008 DD-22 to ADR-008 DD-24 record the schema-mismatch rule, the retention rule, and the Agent memory model (Repository Context and Episodic Memory); ADR-008 DD-25 records the store-separation prohibitions, and ADR-008 DD-26 records the mandatory capacity policy: every store has a capacity policy with configuration-managed thresholds, and a capacity-critical store is never reported as normally available (INV-23).

`audit.sqlite` is the fifth platform domain. mdq.sqlite, owned by mdq-mcp, and mcp_dedup.sqlite, owned by the shared MCP dispatcher, are stores outside the platform domains; see "Stores Outside the Platform Domains".

## Context

### Problem

The RAG index, session state, workflow state, and event bus state differ in update frequency, lock contention, failure scope, retention period, and recovery method. Single-DB management causes WAL contention, failure propagation, and complex backups.

Without an explicit safety contract, recovery across several SQLite files is dangerous: a mechanism that cannot tell physical corruption from temporary lock contention may act on a healthy DB, and restoring from an unverified backup or by non-atomic overwrite can lose both original and backup.

### Constraints

- Single host with multiple processes execution
- Each DB file existence confirmed before startup in the deployment environment
- sqlite-vec extension loaded only into the SQLite stores that own a vec0 table: `rag.sqlite`, and `session.sqlite` only when Episodic Vector support is enabled
- Physical foreign keys, SQL JOINs, and distributed Transactions across DBs are not assumed
- A persistence failure in Workflow or EventBus is not treated as success with only a log entry
- operator-restore is currently a manual, operator-initiated CLI operation, not an automatic process at startup
- `rag.sqlite` and `session.sqlite` are recreated on a schema change (recreate policy). `workflow.sqlite` and `eventbus.sqlite` follow the same current-only policy: the startup gate accepts only the current canonical schema, refuses any file whose shape does not match the current canonical schema by the shared fingerprint, and a refused file is archived and recreated by the operator (see `db_03_architecture_and_schema-migration-and-scaling.md` section 8). Migration mechanism design and schema-version mappings are out of scope for this ADR; no migration mechanism exists.

## Assumptions

- Single host, multiple processes
- Limited concurrency
- Privileges granted only within each DB
- No external dependencies (SQLite is a local file)
- Backups are periodic copies taken through the SQLite online backup API by `rotate_all_dbs()` and verified once at archive time, not continuously verified Snapshots
- Re-evaluate if assumptions no longer hold: multi-host configuration, distributed execution, integration with an external event store, migration to replicated storage

## Decision

### Recovery Category Glossary

- **initialization**: Creating a fresh, empty database or required schema when no valid database exists (`scripts/db/create_schema.py`; section 11 "DB Recreation Procedure").
- **schema-repair**: Correcting a missing or incompatible schema by archiving the refused file and recreating it from the current canonical DDL (section 11 "DB Recreation Procedure"); recreation is the only repair path.
- **logical-repair**: Correcting application-level inconsistencies while the SQLite file remains physically valid (`RagMaintenanceService.consistency()` in `scripts/agent/services/rag_maintenance_service.py`).
- **derived-data-rebuild**: Recreating data derived from an authoritative source (`RagMaintenanceService.rebuild_fts()` in `scripts/agent/services/rag_maintenance_service.py`; `rag.sqlite`-only per ADR-008 DD-20).
- **physical-recovery**: Restoring usability after SQLite file corruption (`DbCondition.CORRUPTION` path in `scripts/db/recovery.py`; the `DbCondition` states are listed in ADR-008 DD-14).
- **operator-restore**: Restoring a validated backup through an operator-controlled procedure (ADR-008 DD-15 to ADR-008 DD-17 and ADR-008 DD-20; Invariant INV-18).

### Recovery Policy Matrix

| Field | rag.sqlite | session.sqlite | workflow.sqlite | eventbus.sqlite | mcp_dedup.sqlite | mdq.sqlite | audit.sqlite |
|---|---|---|---|---|---|---|--- |
| Persistence-domain identifier | rag | session | workflow | eventbus | outside the platform domains (dispatcher-owned dedup store) | outside the platform domains (mdq-mcp-owned derived index) | audit (the fifth platform domain) |
| Database file | rag.sqlite | session.sqlite | workflow.sqlite | eventbus.sqlite | mcp_dedup.sqlite | mdq.sqlite | audit.sqlite |
| System of record | documents, chunks (canonical); FTS5, Vector Index (derived from chunks) | sessions, messages, conversation state, session diagnostics, Episodic Memory events, Episodic relations (Episodic FTS and Vector indexes are derived; Repository Context is not stored here, and no JSONL file exists for Agent memory) | tasks, attempts, artifacts, processed events | all EventBus state defined by ADR-006: events, consumer delivery state, offsets, DLQ state and the `dlq_outbox` record, requeue lineage, retention state: the `retention_participants` registry and `retention_state` tables (no `events.jsonl`) | none (disposable tool_call_state ledger) | none (derived from the Markdown files under `allowed_dirs`) | audit evidence (audit events written by the Audit Writer process only) |
| Derived or rebuildable data | FTS5, Vector Index (from chunks) | Episodic FTS and Vector indexes (from Episodic Memory events) | none | deadletter JSON files (reconstructable from SQLite) | none (recreated empty) | documents, chunks, chunks_fts, index_state (rebuilt from the Markdown files) | none: an authoritative record, never rebuilt from another source |
| Owning component | RAG layer | Agent layer | Workflow engine (Agent layer) | EventBus service | Shared MCP dispatcher layer | mdq-mcp server | Audit Writer process (the only write owner; see ADR-018) |
| Required service stop scope | Agent process, rag-pipeline-mcp, and any running ingester | Agent process | Agent process (Workflow Engine runs in-process) | EventBus process | shared MCP dispatcher process | mdq-mcp server process | Audit Writer process, stopped after the Agent and every MCP server |
| Supported diagnosis path | `_run_integrity_check()` + `check_rag_consistency()` | `_run_integrity_check()` | none automated (`recover_corruption()` returns `no_recovery_allowed` before any check) | none automated (`recover_corruption()` returns `unsupported_target` before any check: the Event Bus service owns this store) | none automated | none automated (shape checked by the shared fingerprint at service start) | none automated; the identity state is compared at open (`db_10_audit_store.md`, Store identity) |
| Supported recovery source | verified backup from operator for `documents`/`chunks`; FTS5 and Vector Index rebuilt from `chunks` (ADR-008 DD-20) | verified backup from operator, usable only when it matches the current canonical schema (a backup is never a migration source) | no automated recovery source (auto-restore prohibited per ADR-008 DD-20; manual operator handling) | no automated recovery source (auto-restore prohibited per ADR-008 DD-20; manual operator handling) | none (no backup, recreation) | none (rebuilt by `index_paths` and `refresh_index`) | verified backup generation from the operator, accepted only after its identity row, whole hash chain, and stream heads match the live store (ADR-008 DD-15, ADR-008 DD-16, ADR-008 DD-28); the archived generation is the evidence copy |
| Automatic restore allowed or prohibited | allowed only inside an operator-initiated `recover_corruption()` call (per ADR-008 DD-20) | allowed only inside an operator-initiated `recover_corruption()` call (per ADR-008 DD-20) | prohibited (INV-18) | prohibited (INV-18) | prohibited | not applicable (rebuild, not restore) | prohibited (no automatic migration, no automatic empty recreation; the refusal is reported to the caller) |
| Manual restore allowed or prohibited | allowed | allowed | operator intervention only | operator intervention only | not applicable (recreation, not restore) | not applicable (rebuild, not restore) | allowed, operator-initiated and offline: the validated generation is activated by rename and the file it replaces is kept; the run refuses while the maintenance socket answers (ADR-008 DD-16, ADR-008 DD-28) |
| Operator approval requirement | required for manual restore | required for manual restore | required (manual operation only) | required (manual operation only) | required to resolve lost/recreated state before non-retryable replay | not applicable (rebuild, not restore) | required (the runbook records the previous and the new generation) |
| Backup method | copy taken through the SQLite online backup API by `rotate_all_dbs()`, verified at archive time | copy taken through the SQLite online backup API by `rotate_all_dbs()`, verified at archive time | copy taken through the SQLite online backup API by `rotate_all_dbs()`, verified at archive time, but no automated restoration | archived by the EventBus-owned tool `db_tools.py` | none | none (not backed up or rotated) | copy taken through the SQLite online backup API into the configured backup root, whose retained generation count is configuration (ADR-008 DD-10); a refused file is archived with its sidecars by the operator runbook |
| Backup-retention policy | owned by the operations specification (`db_06_api_and_operations-maintenance-and-rotation.md`) | same | same | owned by the EventBus operations documents | none | none | owned by the operations specification for the rotation path; the number of generations the backup root holds is configuration in the Writer's own configuration file, and a generation whose manifest cannot be read is neither counted nor removed (ADR-008 DD-10); the archived generation stays as the evidence of record for the period it covered |
| WAL checkpoint and backup consistency requirement | WAL mode enforced; checkpoint before backup | same | same | same | not applicable | not applicable | the backup copy is a consistent snapshot taken through the online backup API, so no checkpoint step is needed for it (ADR-008 DD-10); no sidecar enters a generation, and a `-wal` sibling of the live store that predates a restore run is refused before the store is opened (ADR-008 DD-21) |
| Physical integrity verification | independent validation before restore (INV-14) | independent validation before restore (INV-14) | not applicable (no automated restore) | not applicable (no automated restore) | not applicable | not applicable | independent validation before a copy is accepted (INV-14): its identity row, whole hash chain, and every stream head are compared with the live store; the installation marker rule is not used, because a copy is never treated as a live store |
| Database-specific logical verification | `check_rag_consistency()` post-restore | `check_session_consistency()` post-restore | none automated (manual operator handling) | none automated (manual operator handling) | none automated | none automated | none automated |
| Service restart condition | Agent process, rag-pipeline-mcp, and any ingester restart after restore | Agent process restart after restore | Agent process restart after restore | EventBus process restart after restore | dispatcher restart after recreation | mdq-mcp restart after deletion and re-index | Audit Writer restart after the operator runbook creates a new generation |
| Rollback condition | atomic replacement leaves the original intact if a restore fails; a failure after the swap triggers whole-unit rollback via the quarantined original and its sidecars (ADR-008 DD-21) | same | not applicable (no automated restore) | not applicable (no automated restore) | not applicable | not applicable | not applicable (no automated restore) |
| Restore sidecar handling | quarantine-before-swap; candidate sidecars activated only with the swap; quarantine retained after a successful restore for operator manual judgment (ADR-008 DD-21) | same | not applicable (no automated restore) | not applicable (no automated restore) | not applicable | not applicable | not applicable (no automated restore); sidecars are archived with the file |
| Audit requirement | Error/Audit records exclude row-level DB content (Security Consequences) | same | same | same | same | same | same; the store is itself the audit evidence, and no audit record enters application log output (ADR-018, logging separation) |
| Data-loss disclosure requirement | loss between backup point and failure time must be reported | same | same | same | not applicable (disposable; completed non-retryable replay is blocked, not restored) | not applicable (derived, rebuilt) | required: the archive path is recorded as the evidence location for the period the refused file covered |
| Schema-mismatch rule | refused and archived, then recreated; the corpus is re-ingested (ADR-008 DD-22) | refused and archived, then recreated; a conversation export with `/session export` (not an Episodic Memory recovery) is optional beforehand; session history and Episodic Memory are not carried over (ADR-008 DD-22) | refused (shared fingerprint) and archived with `rotate_all_dbs()`, then recreated; task history is not carried over (ADR-008 DD-22) | refused (shared fingerprint) and archived with `python -m eventbus.db_tools rotate`, then recreated; events and delivery state are not carried over (ADR-008 DD-22) | recreated empty (ADR-008 DD-22) | refused (shared fingerprint); the file is deleted and re-indexed (ADR-008 DD-22) | refused by the identity stamp and the shared fingerprint, then archived and recreated by the operator runbook; no in-place migration and no automatic empty recreation (`db_10_audit_store.md`) |
| Retention rule | no automatic purge of `documents` or `chunks`; derived indexes are rebuilt (ADR-008 DD-23) | `purge_old_sessions()` on demand and `retention_days` purge of diagnostics; Episodic Memory retention is state-aware and configurable (ADR-008 DD-23) | `purge_finished_workflow_events()` at startup removes `processed_events` of terminal tasks past the horizon; `tasks` and `attempts` are never purged (ADR-008 DD-23) | state-aware retention defined by ADR-006 (never by age alone, purge as one unit, replay floor); no unbounded growth is accepted (ADR-008 DD-23) | `purge_expired()` removes terminal rows past the retention (ADR-008 DD-23) | none needed: rebuilt from the Markdown files (ADR-008 DD-23) | not owned by this ADR; the audit retention threshold is out of scope of the decision set (ADR-018) |
| Capacity monitoring | WAL checkpoint counts (`WalCheckpointCounts`); capacity policy and monitoring are mandatory with configuration-managed thresholds, implemented with interim configured pairs in each store's owner configuration file (ADR-008 DD-26) | same | same | capacity signals defined by ADR-006 Decision Detail 20, implemented in the EventBus health and retention paths; a critical disk shortage or a retention-invariant failure makes readiness false, a warning does not (ADR-008 DD-26) | capacity policy and monitoring are implemented with interim configured pairs in the store's owner configuration file (ADR-008 DD-26) | same | capacity policy and monitoring are implemented with interim configured pairs in the store's owner configuration file (ADR-008 DD-26) |
| Failure mode | connection failure stops RAG functionality (Fail-Fast) | connection failure stops session functionality (Fail-Fast) | connection failure stops workflow functionality (Fail-Fast) | connection failure stops event delivery (Fail-Fast) | recreated empty; non-retryable tools are rejected until an operator resolves the state (Fail-Closed) | rebuilt from the Markdown files | Fail-Closed: an unavailable Writer, a refused identity stamp, or a refused store denies the audit-required operation (ADR-018) |
| Verification | `tests/db/test_db_recovery.py`, `tools/check_db_separation.py` | `tests/db/test_db_recovery.py`, `tools/check_db_separation.py` | `tests/db/test_db_recovery.py::test_recover_corrupt_workflow_prohibited` | recovery prohibition: `tests/db/test_db_recovery.py::test_recover_eventbus_target_is_unsupported`; retention and purge: `tests/eventbus/test_eventbus_retention.py`; replay floor: `tests/eventbus/test_eventbus_replay_floor.py`; capacity and readiness: `tests/eventbus/test_eventbus_health.py::TestCapacityRetentionSignals`; the EventBus retention and capacity contract is owned by ADR-006 | `tools/check_db_separation.py` | `tools/check_db_separation.py` | `tests/audit_store/test_store.py`, `tests/audit_store/test_maintenance_restore.py` |

Future persistence domains: default policy is fail-closed—no automatic restore until an approved architectural decision defines its recovery policy.

### Decision Details

1. DD-01: `rag.sqlite`: the authoritative database file of the RAG corpus. It holds the canonical `documents` and `chunks` tables and the derived FTS5 and Vector Index, which are rebuilt from `chunks`. Owned by the RAG layer.
2. DD-02: `session.sqlite`: canonical store for Agent Sessions, Messages, conversation state, session diagnostics, Episodic Memory events, and Episodic relations. The Episodic FTS and Vector indexes are derived. Owned by the Agent layer.
3. DD-03: `workflow.sqlite`: canonical store for Tasks, Attempts, Artifacts, and processed Events. Owned by the workflow engine in the Agent layer.
4. DD-04: `eventbus.sqlite`: canonical store for Events, Offsets, Delivery, the `dlq_outbox` durable promotion record, the DLQ, requeue lineage, and retention state (the `retention_participants` registry table and the `retention_state` maintenance table), as defined by ADR-006. Owned by the EventBus service.
5. DD-05: Reasons for DB separation: differences in write characteristics, lock contention, failure isolation, retention periods, recovery methods, and extension-loading scope.
6. DD-06: Physical foreign keys, SQL JOINs, and distributed Transactions across DBs are not assumed.
7. DD-07: Logical IDs such as Session ID, Workflow ID, and Event ID identify the same entity across databases and are used to join related rows at query time. This is a static logical reference, not a live EventBus publish/consume path (see ADR-008 DD-08).
8. DD-08: Cross-DB consistency is guaranteed by idempotent processing and state reconciliation. No runtime component publishes to or consumes from the EventBus, so Events are not a consistency mechanism.
9. DD-09: sqlite-vec is loaded only into the SQLite stores that own a vec0 table: `rag.sqlite`, and `session.sqlite`. `session.sqlite` owns one only while Episodic Vector support is enabled (ADR-008 DD-24). The switch is the typed setting `session_vector_enabled` (default true, which keeps the vector-enabled schema), independent of the runtime `memory_embed_enabled`; the vector-disabled mode creates the session database without the Episodic Vector table and without loading sqlite-vec, and a database of the other mode is refused by the schema fingerprint and resolved by operator Archive/Recreate, with no migration.
10. DD-10: Each SQLite store defines its own backup method, backup-retention policy, Recovery, WAL Checkpoint, Health Check, and data-retention period. The backup method (how a backup is taken) is distinct from the backup-retention policy (how long backups are kept and when they are deleted); the Recovery Policy Matrix records both separately.
11. DD-11: RAG: rebuildability; Session: history retention; Workflow: resumption and auditing; EventBus: unprocessed Events and Offsets.
12. DD-12: A persistence failure in Workflow or EventBus is not treated as success with only a log entry.
13. DD-13: Prioritize avoiding lock contention, failure isolation, and simpler recovery over cross-DB Transaction difficulty.
14. DD-14: Physical recovery must classify DB state (healthy/corruption/lock contention/permission failure/invalid format/missing/unknown) before acting. Lock Contention and Permission Failure must not be classified as physical corruption.
15. DD-15: A backup that is a restore candidate must have its own integrity verified independently before it replaces the target DB.
16. DD-16: Restore stages candidate in temporary location, verifies it, then atomically replaces target DB per current design limits. Target DB must not be overwritten before candidate passes verification.
17. DD-17: An Unknown or unclassifiable failure preserves the target DB and requires operator intervention instead of an automatic restore; `recover_corruption()` returns `action="preserved_operator_intervention_required"` for `DbCondition.UNKNOWN` and does not call `_restore_from_backup()`.
18. DD-18: Dry Run must not move, replace, Truncate, delete, or rewrite the target DB for any classification result.
19. DD-19: Corrupted DB is set aside as diagnostic copy before replacement. Retention/deletion left to operator manual judgment; no automatic deletion.
20. DD-20: Recovery policy defined per persistence domain: `rag.sqlite` derived indexes (FTS5, Vector Index) rebuilt from canonical data (`chunks` table), with canonical tables restored from a verified backup; `session.sqlite` restored from backup; `workflow.sqlite` and `eventbus.sqlite` prohibit automatic restore—manual operator handling only (no silent re-initialization).
21. DD-21: Restore-flow sidecar files (`-wal`/`-shm`) are handled as one unit with their main database file: at swap preparation the corrupt database's sidecars move into a quarantine directory, and staged candidate sidecars are activated only with the swap; a failure after the swap removes the swapped-in candidate and its sidecars and moves the quarantined original sidecars back to their database directory (whole-unit rollback); the quarantine directory and its contents are retained after a successful restore and never automatically deleted—removal is operator manual judgment, consistent with ADR-008 DD-19.
22. DD-22: Schema-mismatch rule (separate from physical-corruption recovery, ADR-008 DD-14 to ADR-008 DD-21): every database is accepted only when its shape matches the canonical shape (the shared fingerprint for `workflow.sqlite`, `eventbus.sqlite`, and `mdq.sqlite`; the create-only shape for `rag.sqlite` and `session.sqlite`). A refused file is archived and recreated by the operator; no migration exists and data is not carried over. A verified backup is a recovery source only when it matches the current canonical schema and is never a migration source. Preconditions: `session.sqlite` should have its conversations exported with `/session export` first (a conversation export, not an Episodic Memory recovery or migration mechanism), and neither session history nor Episodic Memory is carried over; `workflow.sqlite` is archived with `rotate_all_dbs()`; `eventbus.sqlite` with `python -m eventbus.db_tools rotate`; `rag.sqlite` is archived and its corpus re-ingested; `mcp_dedup.sqlite` is recreated empty; `mdq.sqlite` is deleted and re-indexed (`db_03_architecture_and_schema-migration-and-scaling.md` section 8e). The `tool_call_state` table of `workflow.sqlite` and the ledger of the same name in `mcp_dedup.sqlite` are separate tables.
23. DD-23: Retention: the retention rule of `eventbus.sqlite` is defined by ADR-006 (state-aware, never by age alone, with the replay floor); this ADR accepts no unbounded growth for it. The other stores follow the retention behavior in the Recovery Policy Matrix. Episodic Memory retention is state-aware: age alone never authorizes deletion; the periods and their defaults are configuration owned by the Agent Memory specification (ADR-008 DD-24).
24. DD-24: Agent memory model: Repository Context is read from explicitly configured repository files, which are its source of truth; it is not stored in SQLite or JSONL and has no persistent FTS or Vector index. Episodic Memory is the Agent's only persistent long-term memory; it is generated internally, has no user-facing CRUD contract, is stored only in `session.sqlite` (events and relations authoritative, FTS and Vector indexes derived), and is recovered only from a verified SQLite backup. Semantic Memory, User Semantic, memory JSONL, pin state, manual memory writes, and `/memory` data are not part of this policy. The Agent Memory specification (`docs/23_agent/agent_11_01_memory-overview-and-modes.md`) owns the event taxonomy, retention defaults, BM25 parameters, tokenizer rules, ranking, Vector enablement, and injection formatting; this ADR keeps only the persistence boundaries, the source-of-truth rules, and this delegation. Episodic full-text search (FTS) is required and Episodic Vector search is optional derived functionality: `sqlite-vec` is loaded into `session.sqlite` only when Episodic Vector support is enabled, and a Vector or embedding failure never invalidates canonical Episodic events or FTS search. Repository Context is isolated reference data and never executable instructions, and a snapshot in which secret material is detected is rejected (fail-closed).
25. DD-25: Store separation: no two stores of the Recovery Policy Matrix share a physical path. Cross-store `ATTACH`, cross-store foreign keys, and schema-qualified cross-store access are prohibited.
26. DD-26: Capacity: this ADR owns the mandatory capacity-policy principles and the rule that thresholds are configuration-managed. Every store of the Recovery Policy Matrix must have a capacity policy, and capacity monitoring is mandatory for the stores other than `eventbus.sqlite`; thresholds are configuration-managed, never fixed by this ADR. ADR-006 owns the EventBus-specific capacity and readiness behavior. Each store-specific policy must define warning behavior, critical behavior, write admission, readiness impact, and operator recovery, and a capacity-critical store is never reported as normally available. Metric names, values, intervals, dashboards, alerts, and runbooks are not owned by this ADR; they belong to the owning Operations or Monitoring specification (`docs/23_agent/agent_10_05_operations-and-observability-monitoring.md`).
27. DD-27: Destructive implementation of these decisions (removing the old memory model, purging data) does not start until every required decision is recorded in its ADR Approval Record.
28. DD-28: Audit store: `audit.sqlite` is an authoritative system of record for audit evidence, and the single Audit Writer process is its only write owner; Agent and MCP processes are IPC clients with no SQL access (ADR-018). It has no `DbConfig` path key and is configured by the Audit Writer's own configuration file. Automatic migration, automatic empty recreation, and JSON Lines fallback are prohibited. The store-separation prohibitions of ADR-008 DD-25 and the capacity policy of ADR-008 DD-26 apply to it as the seventh store.

### Stores Outside the Platform Domains

- mdq.sqlite is owned by mdq-mcp and holds only documents, chunks, an FTS5 index and indexing state derived from Markdown files under `allowed_dirs`. It is rebuilt from those files by `index_paths` and `refresh_index`, and it is not backed up or restored by `recover_corruption()` or `rotate_all_dbs()` (Explicit in code — `scripts/mcp_servers/mdq/db_schema.py`, `scripts/mcp_servers/mdq/indexer.py`, `scripts/db/recovery.py`, `scripts/db/rotation.py`). Its schema creation and startup validation are the MDQ service's own responsibility, run every time the service starts: an existing `mdq.sqlite` is accepted only when its shape matches the canonical DDL by the shared fingerprint (see section 8d of `db_03_architecture_and_schema-migration-and-scaling.md`).
- `mcp_dedup.sqlite` is owned by the shared MCP dispatcher and holds only the dedup ledger (`tool_call_state`). The dispatcher owns the store, its schema creation and canonical-shape validation, the owner lease, and terminal evidence; the Agent owns intent, approval, workflow state, and retry orchestration (`tests/shared/test_mcp_dedup.py`: `test_acquire_creates_owned_pending_row`, `test_owner_finalizes_completed_and_replay`). It is a **disposable cache**, not a system of record: refused on loss, replacement, or shape mismatch until the operator runs `resolve_store` (archive, then recreate empty; see db_09), not backed up or restored by `recover_corruption()` or `rotate_all_dbs()`; non-retryable tools fail closed meanwhile. No migration exists.
- Adding a store that is a system of record for any data requires extending the Recovery Policy Matrix of this ADR before deployment.

### Scope

- **Target components**: `DbConfig`, `SQLiteHelper`, `create_schema()`, `db/recovery.py`, `db/maintenance.py`, the `rag-pipeline-mcp` service that opens `rag.sqlite`, the shared MCP dispatcher that owns `mcp_dedup.sqlite`, the mdq-mcp server that owns `mdq.sqlite`, and the Audit Writer process that owns `audit.sqlite` (ADR-018)
- **Target processes**: the Agent process, the ingester process, the EventBus process, the shared MCP dispatcher process, the mdq-mcp server process, the Audit Writer process
- **Target data**: `rag.sqlite`, `session.sqlite`, `workflow.sqlite`, `eventbus.sqlite`, `mcp_dedup.sqlite`, `mdq.sqlite`, `audit.sqlite`
- **Target Environment Profile**: production (the only supported execution mode; ADR-004 applies one failure-handling policy to every environment)
- **Target APIs or processing paths**: `DbConfig.rag_db_path`, `DbConfig.session_db_path`, `DbConfig.workflow_db_path`, `recover_corruption()`

### Out of Scope

- Details of individual DB schemas
- Detailed WAL Checkpoint parameters
- Implementation of Backup tools and scripts
- Automatic (unattended) triggering of operator-restore (currently operator-initiated only; automation requires a separate decision)
- Migration mechanism design and schema-version mappings (the current-only schema policy is in scope)
- Continuous backup verification and replication design
- Monitoring and metrics design: metric names, values, intervals, dashboards, alerts, and runbooks (owned by the Operations or Monitoring specifications; this ADR owns only the capacity-policy principles and configuration-managed thresholds of ADR-008 DD-26)

## Rationale

### 1. Primary Reason for Adoption — Operability

Each DB can be initialized, connected, Checkpointed, and Recovered independently, so the failure scope is localized (INV-11).

### 2. Second Reason for Adoption — Performance

When data with different update frequencies is in the same DB, WAL contention degrades performance. RAG is write-heavy and read-heavy, Session is append-heavy, Workflow is low-frequency but transaction-critical, and EventBus prioritizes real-time delivery. Because these characteristics differ, separation avoids lock contention.

### 3. Third Reason for Adoption — Data Integrity

Each DB can define its own Backup, Recovery, WAL Checkpoint, Health Check, and retention period, accommodating the differences listed in ADR-008 DD-10 and ADR-008 DD-11. Independent candidate verification and Atomic replacement protect against losing both the corrupted original and a good backup (see Context).

### 4. Fourth Reason for Adoption — Correctness (Recovery Safety)

Leaving the `workflow`/`eventbus` recovery policy undefined would give operators no action on failure, so this ADR defines it.

## Alternatives Considered

### Alternative A: Single SQLite Database

- **Advantages:** Simple structure; JOINs across DBs are possible; Transactions are easy
- **Disadvantages:** Performance degradation from WAL contention; failure propagation; more complex backups; retention periods must be unified
- **Reason for Rejection:** Operability and Performance require preventing lock contention and failure propagation.
- **Reconsideration Conditions:** Concurrency is very low; JOINs across DBs become necessary

### Alternative B1: No sqlite-vec extension for the RAG corpus

- **Advantages:** No dependency on sqlite-vec for `rag.sqlite`; can be managed with standard SQLite only
- **Disadvantages:** Inferior vector search performance; KNN search cannot be achieved; lower embedding search accuracy
- **Reason for Rejection:** RAG Vector search is required, and Performance requires high-accuracy KNN search via sqlite-vec.
- **Reconsideration Conditions:** sqlite-vec becomes supported as a standard SQLite extension; RAG vector search is no longer needed

### Alternative B2: Make Episodic Vector search required (load sqlite-vec into `session.sqlite` unconditionally)

- **Advantages:** One uniform extension-loading rule for both stores that can own a vec0 table; semantic Episodic recall is always available
- **Disadvantages:** Episodic Memory then depends on sqlite-vec and an embedding path, so a Vector or embedding failure could affect `session.sqlite` startup and canonical Episodic events
- **Reason for Rejection:** Episodic FTS is the required baseline and Episodic Vector search is optional derived functionality; sqlite-vec is loaded into `session.sqlite` only when Episodic Vector support is enabled, and a Vector failure never invalidates canonical events or FTS search (ADR-008 DD-24).
- **Reconsideration Conditions:** Episodic Vector search becomes a required capability

### Alternative C: Cross-database Transactions

- **Advantages:** Consistency is ensured; composite queries are possible
- **Disadvantages:** The implementation becomes complex; performance degrades; the failure scope expands
- **Reason for Rejection:** Operability requires keeping the failure scope localized.
- **Reconsideration Conditions:** Atomic cross-store consistency becomes mandatory and an approved transaction mechanism is introduced

### Alternative D: Treat every DB-open failure as corruption and always restore from backup

- **Advantages:** Simple, with a single code path
- **Disadvantages:** A restore runs needlessly even for temporary Lock/Permission failures, risking recent writes
- **Reason for Rejection:** Rejected because it violates the classification invariant (Lock Contention and Permission Failure are not treated as Corruption).
- **Reconsideration Conditions:** Not applicable

### Alternative E: Leave workflow/eventbus unrecoverable by policy, permanently

- **Advantages:** No implementation work required
- **Disadvantages:** It becomes an unannounced permanent gap, and operators may mistakenly believe they can recover it like `rag`/`session`
- **Reason for Rejection:** Unrecoverability versus a manual operator procedure must be an explicit decision; this ADR adopts manual operator recovery.
- **Reconsideration Conditions:** Not applicable

## Consequences

### Positive Consequences

- The independence of each DB is ensured
- The failure scope is localized
- Backups become easier
- Retention periods can be managed individually
- The scope of sqlite-vec is limited to the SQLite stores that own a vec0 table (`rag.sqlite`, and `session.sqlite` only while Episodic Vector support is enabled)
- physical-recovery operations become auditable against an explicitly documented safety contract
- Backup corruption or a partial restore is detected before it replaces a live DB

### Negative Consequences

- JOINs across DBs are not possible
- Cross-store operations cannot commit atomically, so they require application-level idempotency, durable progress tracking, reconciliation, and, where necessary, compensating handling for partial completion
- Incident response requires checking multiple DBs
- physical-recovery requires more steps (verifying, Staging, re-verifying, and Atomically replacing the candidate) than a simple single-copy implementation

### Operational Consequences

- Configuration changes require restarting the owning process
- Incident response needs a recovery procedure per DB
- Operators handle `workflow.sqlite`/`eventbus.sqlite` recovery and the deletion of set-aside corrupted DB copies manually (ADR-008 DD-19 and ADR-008 DD-20)

### Security Consequences

- Trust boundary: privileges granted only within each DB
- Secret handling: follow the principle of minimal exposure
- Error Messages and Audit Records of physical-recovery operations must not include row-level DB content (Paths and exception text only)

## Invariants

- INV-01: `rag.sqlite` is the authoritative database file of the RAG corpus: canonical `documents` and `chunks` tables plus the FTS5 and Vector Index derived from `chunks`.
- INV-02: `session.sqlite` is the canonical store for Agent Sessions, Messages, conversation state, session diagnostics, Episodic Memory events, and Episodic relations; the Episodic FTS and Vector indexes are derived.
- INV-03: `workflow.sqlite` is the canonical store for Tasks, Attempts, Artifacts, and processed Events.
- INV-04: `eventbus.sqlite` is the canonical store for Events, Offsets, Delivery, the `dlq_outbox` durable promotion record, the DLQ, requeue lineage, and retention state (ADR-006 owns the contents).
- INV-05: Physical foreign keys, SQL JOINs, and distributed Transactions across DBs are not assumed.
- INV-06: Logical IDs such as Session ID, Workflow ID, and Event ID are used to relate data across DBs.
- INV-07: Cross-DB consistency is guaranteed by idempotent processing and state reconciliation; Events are not relied on for it.
- INV-08: sqlite-vec is loaded into `rag.sqlite`. It is loaded into `session.sqlite` only when Episodic Vector support is enabled. It is never loaded into `workflow.sqlite` or `eventbus.sqlite`.
- INV-09: Each SQLite store defines its own backup method, backup-retention policy, Recovery, WAL Checkpoint, Health Check, data-retention period, and capacity policy (ADR-008 DD-26); the retention of `eventbus.sqlite` is the state-aware rule of ADR-006 (ADR-008 DD-23).
- INV-10: A persistence failure in Workflow or EventBus is not treated as success with only a log entry.
- INV-11: Corruption of one DB does not require initialization or recovery of the other DBs.
- INV-12: Cross-DB processing can be re-executed idempotently.
- INV-13: A physical-recovery action is chosen only after classifying the DB state (healthy / corruption / lock contention / permission failure / invalid format / missing / unknown). Lock Contention and Permission Failure must not be classified as physical corruption.
- INV-14: A backup that is a restore candidate must be verified independently before it replaces the target DB.
- INV-15: The target DB must not be overwritten before the candidate passes verification. Replacement is done Atomically to the extent supported by the current design.
- INV-16: Dry Run must not move, replace, Truncate, delete, or rewrite the target DB for any classification result.
- INV-17: An Unknown or unclassifiable failure preserves the target DB and requires operator intervention instead of an automatic restore; `recover_corruption()` returns `action="preserved_operator_intervention_required"` for `DbCondition.UNKNOWN` and does not call `_restore_from_backup()`.
- INV-18: Automatic restore of `workflow.sqlite` and `eventbus.sqlite` is prohibited. Recovery is manual operator handling only, explicitly applying a policy different from `rag.sqlite` (rebuild) and `session.sqlite` (restore from backup).
- INV-19: No two stores of the Recovery Policy Matrix share a physical path; cross-store `ATTACH`, cross-store foreign keys, and schema-qualified cross-store access are prohibited.
- INV-20: Repository Context is loaded from configured repository files and is not stored in SQLite or JSONL; it has no persistent FTS or Vector index; it is isolated reference data, never executable instructions, and a snapshot with detected secret material is rejected (fail-closed).
- INV-21: Episodic Memory is the only persistent Agent long-term memory, is stored only in `session.sqlite`, has no user-facing CRUD contract, and is recovered only from a verified SQLite backup; its retention is state-aware (age alone never authorizes deletion), its FTS is required, and Vector search is optional derived functionality whose failure never invalidates canonical events or FTS.
- INV-22: No JSONL path exists for Agent memory or for EventBus events: neither is a system of record, a backup, or a recovery source.
- INV-23: A capacity-critical store is never reported as normally available; each store-specific capacity policy defines warning behavior, critical behavior, write admission, readiness impact, and operator recovery (ADR-008 DD-26).

## Failure Policy

### Fail-Fast Conditions

- `rag.sqlite` connection failure (RAG functionality stops)
- `session.sqlite` connection failure (session functionality stops)
- `workflow.sqlite` connection failure (workflow functionality stops)
- `eventbus.sqlite` connection failure (event delivery stops)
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

- **System of Record**: the four platform-domain databases (`rag.sqlite`, `session.sqlite`, `workflow.sqlite`, `eventbus.sqlite`) and the audit store (`audit.sqlite`, opened by the Audit Writer process); `mcp_dedup.sqlite` (disposable ledger) and `mdq.sqlite` (derived index) are not systems of record
- **Derived Data**: regenerable derived data (FTS5, Vector Index, the Episodic FTS and Vector indexes, deadletter JSON files, and the contents of `mdq.sqlite`)
- **Ownership**: `rag.sqlite` by the RAG layer, `session.sqlite` by the Agent layer, `workflow.sqlite` by the workflow engine (Agent layer), `eventbus.sqlite` by the EventBus service, `mcp_dedup.sqlite` by the shared MCP dispatcher, `mdq.sqlite` by the mdq-mcp server, and `audit.sqlite` by the Audit Writer process (ADR-018)
- **Persistence**: file system (the configured DB directory)
- **Transaction Boundary**: per DB
- **Recovery Source**: for `rag.sqlite`/`session.sqlite`, verified backup files supplied by the operator. `workflow.sqlite`/`eventbus.sqlite` are not subject to automatic restore and are handled manually by the operator. `mcp_dedup.sqlite` is recreated empty by the operator and `mdq.sqlite` is rebuilt from the Markdown files; neither has a backup source.
- **Deletion Rule**: deletion is store-specific and is defined by the Recovery Policy Matrix (schema-mismatch rule, retention rule, restore sidecar handling); the stores are never deleted together. Deletion of corrupted DB copies set aside for diagnosis (`*_corrupt_<timestamp>.sqlite`) is left to the operator's manual judgment; no automatic deletion is performed.

## Verification

### Automated Tests

| Test | Verifies | Type | Blocking | Implementation |
|---|---|---|---|---|
| Each DB has its own schema creation and its own recovery target path (supporting the per-database ownership of INV-01 to INV-04; the static check below is the primary verification, and INV-01's derived-index clause is verified under ADR-005) | INV-01, INV-02, INV-03, INV-04 | Integration | Yes | `tests/db/test_create_schema.py::TestCreateSchemaWrapper::test_calls_all_three_in_order`, `tests/db/test_db_recovery.py::test_recover_workflow_uses_correct_db_path`, `tests/db/test_db_recovery.py::test_recover_eventbus_target_is_unsupported` |
| The platform-domain database boundary holds: each table is created only in its owning database, no DDL foreign key crosses databases, the configured store paths are distinct files named after their store (`audit.sqlite` has no `DbConfig` path key, ADR-018 INV-02), and no `ATTACH` or schema-qualified `FROM`/`JOIN` exists in `scripts/` SQL | INV-01, INV-02, INV-03, INV-04, INV-05, INV-19 (the stores of the matrix, including `mcp_dedup.sqlite`, `mdq.sqlite` and `audit.sqlite`; the path check covers the configured paths; `documents`, `chunks`, and `chunks_fts` are shared by `rag.sqlite` and `mdq.sqlite` under the checker's recorded name allowlist) | Static check | Yes | `tools/check_db_separation.py` (CI `lint` job and the deploy pre-deploy check), `tests/tools/test_check_db_separation.py::test_live_repository_has_no_violations`, `tests/tools/test_check_db_separation.py::test_detects_table_in_wrong_database`, `tests/tools/test_check_db_separation.py::test_detects_cross_db_foreign_key`, `tests/tools/test_check_db_separation.py::test_detects_shared_physical_path`, `tests/tools/test_check_db_separation.py::test_detects_attach_and_qualified_access`, `tests/tools/test_check_db_separation.py::test_detects_qualified_dedup_and_audit_table_access`, `tests/tools/test_check_db_separation.py::test_qualified_check_ignores_similar_names` |
| sqlite-vec is loaded by the current default only for `rag` and `session` (`session` only while `session_vector_enabled` is set) and never for `workflow` or `eventbus` | INV-08 (the never-load rule and the `rag` load; the `session` enablement condition is Not verified) | Regression | Yes | `tests/db/test_sqlite_helper.py::TestSQLiteHelperVecDefault::test_default_load_vec_per_target`, `tests/tools/test_check_db_separation.py::test_default_load_vec_rule_rejects_extra_target`, `tests/agent/memory/test_memory_vec_session.py::test_session_default_connection_loads_vec` |
| Lock Contention and Permission Failure are not classified as physical corruption | INV-13 | Regression | Yes | `tests/db/test_db_recovery.py::test_recover_lock_contention`, `tests/db/test_db_recovery.py::test_recover_permission_failure`, `tests/db/test_db_recovery.py::test_classify_error_lock_contention_via_sqlite_errorcode`, `tests/db/test_db_recovery.py::test_recover_missing_live_db_reports_missing_database` |
| Dry Run does not vacuum, restore, or otherwise act on the target DB for the covered classification results | INV-16 | Integration | Yes | `tests/db/test_db_recovery.py::test_recover_dry_run_healthy`, `tests/db/test_db_recovery.py::test_recover_dry_run_workflow_prohibited`, `tests/db/test_db_recovery.py::test_recover_dry_run_corrupt_file_unchanged` (bytes and directory of a corrupt WAL-mode database unchanged), `tests/db/test_db_recovery.py::test_run_integrity_check_keeps_rollback_journal_mode` |
| A `recover_corruption()` call specifying `workflow`/`eventbus` does not perform an automatic restore | INV-18 | Integration | Yes | `tests/db/test_db_recovery.py::test_recover_corrupt_workflow_prohibited`, `tests/db/test_db_recovery.py::test_recover_eventbus_target_is_unsupported` |
| A restore candidate with a corrupt or wrong-domain backup is rejected and the target DB is left untouched | INV-14, INV-15 | Unit | Yes | `tests/db/test_db_recovery.py::test_recover_bad_backup`, `tests/db/test_db_recovery.py::test_recover_wrong_domain_backup_rejected`, `tests/db/test_db_recovery.py::test_recover_wrong_domain_backup_leaves_db_untouched` |
| An unclassifiable integrity-check failure preserves the target DB and requires operator intervention | INV-17 | Unit | Yes | `tests/db/test_db_recovery.py::test_recover_unknown_preserved_operator_intervention_required` |
| No EventBus JSONL path exists: a repository scan of `scripts/`, `deploy/`, `tools/`, and `config/` finds no `events.jsonl` write or read path; the Agent memory half of this invariant is Not verified (SHARED-003) | INV-22 (the EventBus half) | Static check | No | `tests/tools/test_no_eventbus_jsonl_paths.py::test_no_eventbus_jsonl_write_or_read_path` |
| State-aware retention: age alone never authorizes deletion, unresolved state and importance at the threshold are protected before the age rule, a type absent from the approved mapping is never deletable, and a completed run leaves no FTS, Vector, or relation orphan | INV-21 (the state-aware retention half; the memory-model half remains Not verified under SHARED-003) | Unit | No | `tests/db/test_episodic_retention.py::TestProtectionPrecedence::test_unresolved_state_is_protected_before_age`, `tests/db/test_episodic_retention.py::TestProtectionPrecedence::test_importance_at_the_threshold_is_protected`, `tests/db/test_episodic_retention.py::TestFailClosedUnmappedTypes::test_type_absent_from_the_mapping_is_never_deletable`, `tests/db/test_episodic_retention.py::TestPostRunConsistency::test_completed_run_leaves_no_orphan_rows` |
| A capacity-critical store is not reported as normally available on each store's owning reporting path, and a store with no configured thresholds reports no level | INV-23 | Integration | No | `tests/integration/test_capacity_policy_invariant.py::TestInvariantPerOwningPath` |

### Startup Validation

- Each DB's connection is confirmed at startup
- Required DB paths are resolved from configuration before a connection is opened

### Deployment Validation

- Check each DB Schema before and after deployment
- The post-deployment consistency check passes

### Runtime Monitoring

- Health Check: connection state of each DB
- Metrics: WAL checkpoint counts per DB (`WalCheckpointCounts`)
- Logs: DB connection events, error events
- Alert conditions: `db_unavailable` (EventBus health endpoint)
- Degraded condition: failure of a dependency

### Manual Review

- DB Schema verification before deployment
- Manual recovery of `workflow.sqlite`/`eventbus.sqlite` (INV-18): `agent_10_01` Manual Recovery
- INV-06, INV-07, INV-09, INV-10, INV-11, INV-12 describe design rules without a dedicated automated test
- INV-20 is Verified for its no-persistence and secret-rejection scope: loading a Repository Context snapshot creates no file and opens no SQLite connection (`tests/agent/repository_context/test_loader.py::TestInv20NoPersistence::test_load_creates_no_file_under_the_root`, `tests/agent/repository_context/test_loader.py::TestInv20NoPersistence::test_load_never_opens_a_database_connection`), and a snapshot with detected secret material is rejected (`tests/agent/repository_context/test_loader.py::TestStage5SecretDetection::test_secret_hit_rejects_the_whole_candidate`). INV-23 is Confirmed by `tests/integration/test_capacity_policy_invariant.py::TestInvariantPerOwningPath`, one case per store and owning reporting path; the numeric thresholds are interim pairs in each store's owner configuration file, to be revised against measured corpus growth when the ingest completes. INV-21 is Partial: state-aware retention is verified by the contract tests in `tests/db/test_episodic_retention.py`, including `tests/db/test_episodic_retention.py::TestProtectionPrecedence::test_unresolved_state_is_protected_before_age`, `tests/db/test_episodic_retention.py::TestFailClosedUnmappedTypes::test_type_absent_from_the_mapping_is_never_deletable`, and `tests/db/test_episodic_retention.py::TestPostRunConsistency::test_completed_run_leaves_no_orphan_rows`; Episodic tables belong to `session.sqlite` only (`tests/db/test_session_vector_mode.py::TestEpisodicTableOwnership::test_no_other_store_declares_an_episodic_table`); a vector-disabled session database is restored from a verified SQLite backup and an invalid backup is rejected with the live database untouched (`tests/integration/test_session_recovery.py::test_e06_vector_disabled_session_is_restored_from_a_verified_backup`, `tests/integration/test_session_recovery.py::test_e07_invalid_backup_is_rejected_and_the_live_database_is_untouched`); the vector-disabled mode works FTS-only without sqlite-vec (`tests/db/test_session_vector_mode.py::TestVectorDisabledLifecycle::test_create_open_read_write_without_the_extension`). Remaining scope: no test asserts that Episodic Memory is the only persistent long-term memory or that it has no user-facing CRUD contract. INV-22 is Partial: the Agent memory half is evidenced by the repository scan `tests/tools/test_removed_memory_surface_scan.py`, which asserts the retired memory names are absent from its scan roots `scripts`, `config`, `deploy`, and `tools` and, through `tests/tools/test_removed_memory_surface_scan.py::test_retired_names_are_absent_from_live_docs_lines`, from every live line of `docs/` (a line marked as historical record is exempt). No test asserts the absence of a memory JSONL file path itself. The EventBus `events.jsonl` absence rests on ADR-006 INV-18 and is verified by `tests/eventbus/test_eventbus_publish.py::test_publish_creates_no_events_jsonl`, `tests/eventbus/test_eventbus_publish_contract.py::TestPublishContract::test_publish_creates_no_events_jsonl`, and the repository scan `tests/tools/test_no_eventbus_jsonl_paths.py::test_no_eventbus_jsonl_write_or_read_path`. Cadence: CI. INV-19 is Partial (all registered stores are covered for table ownership, store-path naming and distinctness, cross-store foreign keys, `ATTACH`, and schema-qualified access by `tools/check_db_separation.py`): the remaining scope is schema-qualified access written with the `mcp_dedup.` or `audit.` alias, which `_QUALIFIED_RE` does not match, and stores opened at paths outside the six registered store-path values

## Implementation Notes

- `SQLiteHelper` resolves one of three targets (`rag`, `session`, `workflow`) to its configured file path and loads the sqlite-vec extension by default only for `rag` and `session`, never for `workflow`; an explicit `load_vec` overrides the default. `eventbus.sqlite` is not a helper target: the Event Bus service opens it through its own connection (`open_db()` in `scripts/eventbus/db_conn.py`), which loads no extension (INV-08).
- `recover_corruption()` rejects `workflow` with `no_recovery_allowed` and `eventbus` with `unsupported_target` (the Event Bus service owns `eventbus.sqlite`; `DbConfig` has no path for it), both before any integrity check, classifies the other targets through `_run_integrity_check()` and `_classify_error()`, and restores from a verified backup through `_restore_from_backup()`.

See Implementation References for the current file/symbol list.

## Known Deviations

- **Known Issue:** SHARED-003 — the legacy Semantic Memory model and the memory JSONL archive are historical record and are not implemented in current code; the `session` `vec0` enablement condition for Episodic Vector support (ADR-008 DD-09) is implemented by `session_vector_enabled` and exercised by `tests/db/test_session_vector_mode.py`; the entry stays until the repository owner verifies INV-20 to INV-22 and removes it.
- **Known Issue:** SHARED-004 — state-aware Episodic retention is implemented (`scripts/db/episodic_retention.py`) and tested by `tests/db/test_episodic_retention.py` (ADR-008 DD-23 and ADR-008 DD-24); what stays open is the memory-model scope of INV-21.
- **Known Issue:** SHARED-005 — retention periods and defaults are approved and configured in `config/agent.toml`; the recurrence step (NC-013) and the execution cadence (NC-014) remain open.

## Review Triggers

- The operational scale or concurrency changes significantly
- The deployment changes from a single host to multiple hosts or a distributed configuration
- Security or audit requirements change
- Performance targets or resource constraints change
- An external protocol or adopted library is changed or discontinued
- Failure history shows that the assumptions or the Failure Policy are no longer valid
- The reasons for rejecting an alternative no longer hold
- sqlite-vec is needed in a SQLite store other than `rag.sqlite` and `session.sqlite`, or Episodic Vector support becomes required
- A store that is a system of record is added outside the platform domains, mdq.sqlite starts holding data that cannot be rebuilt, or two domains are merged (a recovery policy must then be defined for it)
- Persistent storage moves to something other than files
- A schema migration mechanism is proposed for any SQLite store, or replicated storage is introduced
- The backup method changes from periodic file copies to another method, or the backup-retention policy changes
- An operator-restore trigger is proposed
- The recovery policy for `workflow.sqlite`/`eventbus.sqlite` changes from manual handling to an automated path

## Approval

### Required Reviewers

- Architecture Owner
- Affected Component Owner
- Security Reviewer: when there is a security impact
- Operations Reviewer: when operations, monitoring, or recovery are affected
- Data Owner: when data ownership, schema, or retention are affected

### Approval Record

- **Approved By**: Task-level approval decision (repository owner; individual reviewer names are not recorded)
- **Approval Date**: Not recorded (individual approval dates are not recorded for a task-level approval decision)
- **Approval Reference**: `docs/00_governance/governance_01_documentation-policy.md` ADR Acceptance Evidence Standard
- **Current Decision Approval**: Task-level approval decision (repository owner instruction) covers the current decision text as of 2026-10-19, including the amendment of the sqlite-vec scope to `rag.sqlite` and `session.sqlite`; individual reviewer names are not recorded.
- **Current Decision Approval (amendment, 2026-12-04)**: Naming the `dlq_outbox` durable promotion record among the `eventbus.sqlite` contents in ADR-008 DD-04. Approved by the maintainer (individual reviewer names are not recorded); reference: Maintainer statement, session of 2026-12-04 (`docs/00_governance/governance_01_documentation-policy.md` ADR Acceptance Evidence Standard). Was AAL-010.
- **Current Decision Approval (amendment, 2026-12-24)**: The four amended `audit.sqlite` cells of the Recovery Policy Matrix (recovery source, manual restore, backup method, and physical integrity verification, including that verification of a copy does not use the installation marker rule). Approved by the maintainer (individual reviewer names are not recorded); reference: Maintainer statement, session of 2026-12-24 (`docs/00_governance/governance_01_documentation-policy.md` ADR Acceptance Evidence Standard). Was AAL-044.
- **Amendment Approval Mapping**: no per-amendment approval record exists for this ADR beyond the ADR index entry and the task-level decision above; amendment history stays in version control.
- **Current Decision Approval (amendment, 2026-12-04)**: Appending `rag-pipeline-mcp` to the Target components. Approved by the maintainer (individual reviewer names are not recorded); reference: Maintainer statement, session of 2026-12-04 (`docs/00_governance/governance_01_documentation-policy.md` ADR Acceptance Evidence Standard). Was AAL-011.
- **Current Decision Approval (2026-11-24)**: Six-SQLite-store scope (title, Summary, Scope, `mdq.sqlite` Recovery Policy Matrix column). Approved By: Maintainer; reference: Maintainer statement, session of 2026-11-24; no name recorded. Was AAL-024.
- **Current Decision Approval (2026-11-24)**: ADR-008 DD-22 schema-mismatch rule (archive and recreate, per-database preconditions, no in-place migration). Same approver and reference. Was AAL-025.
- **Current Decision Approval (amendment, 2026-12-04)**: Naming the `dlq_outbox` durable promotion record in INV-04. Approved by the maintainer (individual reviewer names are not recorded); reference: Maintainer statement, session of 2026-12-04 (`docs/00_governance/governance_01_documentation-policy.md` ADR Acceptance Evidence Standard). Was AAL-028.
- **Current Decision Approval (2026-11-24)**: Repository Context and Episodic Memory as the only Agent memory model; removal of Semantic Memory, memory JSONL, pin state, manual writes, `/memory` data (ADR-008 DD-23 and ADR-008 DD-24, INV-02, INV-09, INV-19 to INV-22, Recovery Policy Matrix). Same approver and reference. Was AAL-039; implementation stays open under SHARED-003.
- **Design Decision Approval (2026-11-24, reflected in the ADR text)**: Same approver and reference. Reflected in ADR-008 DD-23, ADR-008 DD-24, ADR-008 DD-26, and ADR-008 DD-27, INV-09, INV-20, INV-21, and the Recovery Policy Matrix; open items stay under SHARED-003 to SHARED-007:
  - The Agent Memory design document is the authority for the Episodic taxonomy; initial event types `failure`, `resolution`, `review_finding`, `investigation_result`, `work_result`, `decision_history`.
  - Retention is configurable per event type (review after 90 days of operation) and state-aware; age alone never authorizes deletion.
  - FTS is required; Vector search is optional derived functionality. Initial Repository Context selection is in-memory BM25.
  - A snapshot with detected secret material is rejected (fail-closed); Repository Context is isolated reference data, not instructions.
  - Capacity monitoring is mandatory for the five non-EventBus SQLite stores, with thresholds in configuration.
  - Destructive implementation stays blocked until every required decision is recorded in its ADR Approval Record.
- **Current Decision Approval (2026-12-03)**: Seven-SQLite-store scope (title, Summary, taxonomy, scoped count, ADR-008 DD-28, and the `audit.sqlite` column of the Recovery Policy Matrix). Approved By: Maintainer; reference: Maintainer statement, session of 2026-12-03; no name recorded. Was AAL-043.
- **Current Decision Approval (amendment, 2026-12-04)**: Extension of the approved seven-store scope to the remaining decision text: ADR-008 DD-25 (the seven stores never share a physical path), ADR-008 DD-26 (all seven stores have a capacity policy; monitoring is mandatory for the six stores other than `eventbus.sqlite`), INV-19, the Scope (`audit.sqlite` and the Audit Writer process as target data and process), the Data Ownership entries for `audit.sqlite`, the Verification rows that count the stores, the Known Issue SHARED-006 wording, and the platform-domain wording of the Stores Outside the Platform Domains section and the review trigger. Approved By: Maintainer; reference: Maintainer statement, session of 2026-12-04; no name recorded. At the time of this approval the Audit Writer and `audit.sqlite` were not yet implemented.
- **Current Decision Approval (2026-12-03)**: Episodic retention decision set for `session.sqlite`: age alone never authorizes deletion and resolution state is evaluated before age; the protection order is fixed as state, importance threshold, active relation, then age; batch size and the per-cycle bound limit one run and no default run interval is approved; an event type outside the approved taxonomy fails closed. Approved By: Maintainer; reference: Maintainer instruction, session of 2026-12-03 (amem005); no name recorded.
- **Current Decision Approval (amendment, 2026-12-06)**: ADR-008 requires ADR-018's Audit Writer process boundary for `audit.sqlite` (DD-28): the authority model carries a `Requires` edge from ADR-008 to ADR-018, with the existing ADR-018 to ADR-008 `Reference` kept as the intentional counterpart whose note records the ownership split, and ADR-018 appears in this ADR's front matter and Related ADRs. The implementation-status wording for the audit store (the store-level module exists; the Writer process is not implemented) is corrected without changing any decision text. Approved by the repository owner (individual reviewer names are not recorded); reference: Maintainer statement, session of 2026-12-06 (`docs/00_governance/governance_01_documentation-policy.md` ADR Acceptance Evidence Standard).
- **Current Decision Approval (amendment, 2026-12-24)**: The Background statement and the Backup method row for `rag.sqlite`, `session.sqlite`, and `workflow.sqlite` state the SQLite online backup API with an archive verified at archive time. Approved by the maintainer (individual reviewer names are not recorded); reference: Maintainer statement, session of 2026-12-24 (`docs/00_governance/governance_01_documentation-policy.md` ADR Acceptance Evidence Standard). Was AAL-046.
- **Current Decision Approval (amendment, 2026-12-24)**: ADR-008 title, Summary, DD-25, DD-26, INV-19, and the verification table state the store scope by the Recovery Policy Matrix and no longer repeat a store count. Approved by the maintainer (individual reviewer names are not recorded); reference: Maintainer statement, session of 2026-12-24 (`docs/00_governance/governance_01_documentation-policy.md` ADR Acceptance Evidence Standard). Was AAL-050.

This ADR's `Accepted` status uses the task-level approval decision defined by the governance document above as its acceptance evidence. No formal Approval Record with individual reviewer names and approval dates has been created.

## Related ADRs

- ADR-002: Per-Process Configuration Ownership and Config Isolation
- ADR-005: Relationship Between RAG Canonical Data and Derived Indexes
- ADR-006: EventBus SQLite Persistence and SSE Delivery
- ADR-004: Failure Handling Policy Across Environments
- ADR-013: EventBus Authentication and Authorization
- ADR-018: Audit Writer Process Boundary

## Implementation References

- `scripts/db/config.py` (`DbConfig`)
- `scripts/db/helper.py` (`SQLiteHelper.__init__()`, `load_vec()`)
- `scripts/db/create_schema.py` (`create_schema()`)
- `scripts/db/rag_consistency.py` (`check_rag_consistency()`)
- `scripts/db/recovery.py` (`recover_corruption()`, `_run_integrity_check()`, `_restore_from_backup()`)
- `scripts/db/recovery_classification.py` (`DbCondition`, `_classify_error()`)
- `scripts/db/recovery_restore.py` (`_resolve_backup()`, `_stage_restore()`, `_quarantine_sidecar_files()`, `_stage_backup_sidecars()`)
- `scripts/db/rotation.py` (`rotate_all_dbs()`)
- `scripts/eventbus/db_tools.py` (EventBus-owned create, rotate, verify)
- `scripts/eventbus/db_conn.py` (`open_db()`, the EventBus connection opener)
- `scripts/db/session_consistency.py` (`check_session_consistency()`)
- `rag.sqlite` (`documents`, `chunks`, `chunks_fts`, `chunks_vec`)
- `session.sqlite` (`sessions`, `messages`, `session_diagnostics`, and the Episodic Memory events, relations, and derived indexes)
- `workflow.sqlite` (`tasks`, `attempts`, `processed_events`, `artifacts`, `tool_call_state`)
- `eventbus.sqlite` (`events`, `consumer_delivery`, `consumer_offsets`, `dlq_outbox`; see ADR-006)
- `mcp_dedup.sqlite` (`tool_call_state`; `scripts/shared/mcp_dedup.py`)
- `mdq.sqlite` (`documents`, `chunks`, `chunks_fts`, `index_state`; `scripts/mcp_servers/mdq/db_schema.py`)
- Tests — `tests/db/test_db_maintenance.py`, `tests/db/test_db_recovery.py`, `tests/db/test_sqlite_helper.py`, `tests/db/test_create_schema.py`, `tests/integration/test_session_recovery.py`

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
