---
title: "Active Databases"
area: shared
tags:
  - shared
  - db
  - sqlite
  - active-databases
related:
  - shared_00_document-guide.md
  - db_01_architecture_and_schema-overview-and-config.md
  - db_02_architecture_and_schema-schema-reference.md
  - db_06_api_and_operations-maintenance-and-rotation.md
  - db_07_api_and_operations-recovery-and-reference.md
  - db_10_audit_store.md
  - adr_02_05_008_db-seven-sqlite-store-separation.md
  - adr_02_01_018_platform-audit-writer-process-boundary.md
  - agent_10_05_operations-and-observability-monitoring.md
---

# Active Databases

This document maintains the SQLite-store inventory and its six per-store attributes: Owner, Config source, Schema authority, Connection owner, Lifecycle, and recovery classification. Default file locations are defined by the configuration keys listed below, not by this document. Other documents reach the inventory through a link to this document and state only their own concern.

Backup and recovery operations are described in [db_06](db_06_api_and_operations-maintenance-and-rotation.md) and [db_07](db_07_api_and_operations-recovery-and-reference.md). No backup schedule is defined by the code in this repository: the rotation the code performs is the operations specification's. Rotation archives of `rag.sqlite`, `session.sqlite`, `workflow.sqlite`, and `eventbus.sqlite` are verified; only `audit.sqlite` has generation management, where the backup path and the number of generations it keeps are defined by code (`backup_dir` and `backup_generations` in `config/audit_writer.toml`). That path writes a generation only when the operator issues the backup command, so no schedule runs for it either.

Capacity policy is recorded per store in the sections below: the owner configuration file, the warning and critical behavior, write admission, readiness, and the actions an operator can take at critical. The metric names, the severity levels, the classification, and the revalidation rule are owned by the shared capacity vocabulary (`scripts/shared/capacity_metrics.py`) and by the monitoring specification [agent_10_05](../23_agent/agent_10_05_operations-and-observability-monitoring.md); this document states no numeric threshold, because the values live in configuration. The stores that carry a capacity policy are the five entries of `scripts/db/config.py`'s store-path map (`rag`, `session`, `workflow`, `mcp_dedup`, `mdq`). `eventbus.sqlite` keeps the EventBus vocabulary documented by ADR-006 (INV-22). `audit.sqlite` has a capacity policy measured by the Audit Writer process itself (`scripts/audit_store/capacity.py`) rather than by the shared collector, because the store has no `DbConfig` path key; its state names are the Writer's own and diverge from the vocabulary above, which is an open owner decision recorded in Plan `auditops002`. Coverage: the invariant test `tests/integration/test_capacity_policy_invariant.py` asserts a store-path-key entry for every store it covers, so `audit.sqlite` cannot be covered there and is covered by `tests/integration/test_audit_capacity_roundtrip.py` instead. What the collector measures for a store is the database file size, the `-wal` sidecar size, free disk at the store directory, and the growth rate between two samples; a missing file yields no measurement, so an absent store is not measured as zero. Backup age is report-only for every store: the collector never measures it and assigns no level for it, including `audit.sqlite`, whose verified generations are written by an operator command rather than by the collector.

Each database is owned by a single component (see the **Owner** line of each section) and uses WAL journal mode.

## Classification

Two axes classify every store section. The persistence role axis answers what the store holds: authoritative system of record for the data it owns, derived store for data rebuilt from an authoritative source, and disposable cache for a store with no backup source, which the operator archives and recreates empty when its open is refused. The operational status axis answers how it is reached at runtime: active database, optional database, configured database, and unavailable database. `platform database` names four databases: `rag.sqlite`, `session.sqlite`, and `workflow.sqlite`, which have path keys in the DB-layer configuration, and `eventbus.sqlite`, whose path is `db_path` in `config/eventbus.toml`; it is narrower than the inventory of the seven stores in this document.

The axes are defined once here; each store section carries its own role and status line. Future approved store: one new section in this document, with its role and status lines, and no new inventory statement elsewhere in `docs/`.

## Connection owner

The connection owner of a store is the set of modules allowed to open a connection to it with `sqlite3.connect` and to set its connection-policy PRAGMAs (journal mode, synchronous, busy timeout, foreign keys). Other modules reach the store only through an owner module; the PRAGMA values differ by store on purpose.

`tools/check_db_separation.py` enforces the rule for `sqlite3.connect` call sites in `scripts/` by module membership. Where PRAGMAs are set is a written rule only and is not checked statically.

Exceptions are recorded with a reason in that checker and fall in three categories: in-memory (`:memory:`, no store file; `scripts/shared/schema_fingerprint.py`), backup-API copy, and read-only diagnostic (`mode=ro`). A module that needs a new connection is added to the store's owner set, or recorded as an exception with a reason, in the checker and in this document in the same change.

## rag.sqlite

- **Owner**: the RAG layer (`scripts/rag/`, `scripts/mcp_servers/rag_pipeline/`); the agent accesses it only through `rag-pipeline-mcp` and the admin-only maintenance services
- **Config source**: `rag_db_path` (set in `config/agent.toml`, `config/rag_pipeline_mcp_server.toml`, `config/ingester.toml`, and `config/crawler.toml`; the values must refer to the same database)
- **Schema authority**: `scripts/db/schema_sql.py` (`build_rag_schema_sql(dims)`)
- **Connection owner**: `scripts/db/helper.py` (`SQLiteHelper("rag")`); exceptions: `scripts/db/rotation.py` (backup-API copy), `scripts/db/recovery_drill.py` (read-only diagnostic), `scripts/mcp_servers/rag_pipeline/rag_pipeline_health_probe.py` (read-only probe that must not log the database or extension path)
- **Lifecycle**: Created on first RAG pipeline use; persists until deleted
- **Vector schema**: `chunks_vec` with an L2 distance metric; the embedding dimension is the code-level constant `QWEN3_EMBEDDING_DIMS`
- **Role**: authoritative system of record for `documents` and `chunks`; its FTS5 and vector indexes are derived data
- **Status**: active database
- **Capacity policy**: `config/ingester.toml` is the capacity owner for this store, because the ingester is the RAG write path that can refuse. `config/crawler.toml` and `config/rag_pipeline_mcp_server.toml` hold copies for their own processes; a copy that differs from the owner is a defect, checked at validation time by `scripts/shared/config_validator.py` and `tests/rag/test_config_resolution.py` rather than by a cross-file read at run time, because a process cannot read another process's configuration file.
- **Capacity behavior**: a warning level reports the store as degraded and a critical level adds the capacity reason code. Critical refuses the ingestion write at the batch entry (`scripts/rag/ingestion/ingester.py`): the entry point supplies its own revalidation tracker, measured against this store once at startup, so the refusal acts on the recorded level for the whole run. The shipped pairs in the owner file are interim values; the revision trigger is to revise them against measured corpus growth when the ingest completes. This store has no capacity reporting path in the code today: the read-side server's health body reports its dependencies, and the crawler copy has no runtime consumer, so the copies serve validation only.
- **Capacity recovery**: VACUUM, rotation, and the archive purge in [db_06](db_06_api_and_operations-maintenance-and-rotation.md); no new action is claimed. Backup age is report-only, so no level is assigned for it.

## session.sqlite

- **Owner**: the Agent layer (`scripts/agent/`)
- **Config source**: `session_db_path` in `config/agent.toml`
- **Schema authority**: `scripts/db/schema_sql.py` (`build_session_schema_sql(dims)`)
- **Connection owner**: `scripts/db/helper.py` (`SQLiteHelper("session")`); exceptions: `scripts/db/rotation.py` (backup-API copy), `scripts/db/recovery_drill.py` (read-only diagnostic)
- **Lifecycle**: Created on first agent use; persists until deleted
- **Vector schema**: `episodic_events_vec` with an L2 distance metric exists only while `session_vector_enabled` is true (the default); the embedding dimension is the code-level constant `QWEN3_EMBEDDING_DIMS`. FTS, canonical events and relations exist in both modes, and a database of the other mode is refused by the schema fingerprint and needs operator Archive/Recreate.
- **Role**: authoritative system of record for sessions, messages, and conversation state; its Episodic FTS and vector indexes are derived data
- **Status**: active database
- **Capacity policy**: `config/agent.toml` is the capacity owner for this store. The Agent process measures this store at startup through its capacity monitor (`scripts/agent/capacity_monitor.py`) from the configured pairs, and the recorded level is reported in the Agent startup readiness display (`scripts/agent/startup_reporter.py`); a critical level refuses the write at the owning paths (`scripts/agent/session_persister.py`, `scripts/agent/memory/write_ops.py`). The launched-server poll (`scripts/agent/http_lifecycle_health_checker.py`) holds no capacity code and reports no level.
- **Capacity recovery**: VACUUM, rotation, and the archive purge in [db_06](db_06_api_and_operations-maintenance-and-rotation.md). Backup age is report-only, so no level is assigned for it.

## workflow.sqlite

- **Owner**: the workflow engine in the Agent layer (`scripts/agent/workflow/`)
- **Config source**: `workflow_db_path` (read by `scripts/db/config.py`; optional key of the `agent.toml` configuration, with a code-level default)
- **Schema authority**: `scripts/db/schema_sql.py` (`build_workflow_schema_sql()`)
- **Connection owner**: `scripts/db/helper.py` (`SQLiteHelper("workflow")`); exceptions: `scripts/db/rotation.py` (backup-API copy), `scripts/db/recovery_drill.py` (read-only diagnostic)
- **Lifecycle**: Created on first workflow use; persists until deleted
- **Role**: authoritative system of record for tasks, attempts, artifacts, and processed events
- **Status**: optional database (its path key is optional in `config/agent.toml` with a code-level default); active when configured
- **Capacity policy**: `config/agent.toml` is the capacity owner for this store. This store is measured by the same Agent startup capacity monitor, and its recorded level appears in the same startup readiness display; a critical level refuses task creation (`scripts/agent/workflow/task_ops.py`).
- **Capacity recovery**: operator action only, because ADR-008 INV-18 prohibits automatic restoration for this domain; the actions are VACUUM, rotation, and the archive purge in [db_06](db_06_api_and_operations-maintenance-and-rotation.md). Backup age is report-only, so no level is assigned for it.

## eventbus.sqlite

- **Owner**: the EventBus service (`scripts/eventbus/`)
- **Config source**: `db_path` in `config/eventbus.toml` only; `agent.toml` carries no eventbus path
- **Schema authority**: `scripts/eventbus/schema.sql` is the only DDL definition; the EventBus service and its tool read it
- **Connection owner**: `scripts/eventbus/db_conn.py` (`open_db()`; its PRAGMAs come from `scripts/eventbus/schema.py`); exception: `scripts/eventbus/db_tools.py` (read-only integrity check and backup-API copy)
- **Lifecycle**: Created on first event bus use; persists until deleted
- **Role**: authoritative system of record for the EventBus state defined by ADR-006 (events, delivery state, offsets, DLQ state, retention state)
- **Status**: active database

## audit.sqlite

- **Owner**: the single Audit Writer process, which is the only write owner of this store; Agent and MCP processes reach it only as IPC clients and have no SQL access ([ADR-018](../10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md))
- **Config source**: the Audit Writer's own configuration file, `config/audit_writer.toml` (see [db_10](db_10_audit_store.md)); `audit.sqlite` has no `DbConfig` path key, so the `platform database` scope above covers only the four path-key stores (see [db_01](db_01_architecture_and_schema-overview-and-config.md))
- **Schema authority**: the audit DDL authority owned by [db_10](db_10_audit_store.md); no DB-layer schema module defines this store
- **Connection owner**: `scripts/audit_store/store.py`, `scripts/audit_store/maintenance_store.py`, `scripts/audit_store/maintenance_backup.py`
- **Lifecycle**: created by the Audit Writer when the store is first opened; persists until the operator archives it by the runbook in [db_10](db_10_audit_store.md); no in-place migration and no automatic empty recreation. Rows are removed only by an operator-run retention command within the configured window, and what was removed is recorded by the per-stream anchor in [db_10](db_10_audit_store.md); nothing in this repository schedules that command.
- **Recovery classification**: the `audit.sqlite` column of [ADR-008](../10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md)'s Recovery Policy Matrix: the recovery source is a verified backup generation, accepted only after its identity row, hash chain, and stream heads match the live store; manual restore is operator-initiated, runs with the Writer stopped, and refuses while the maintenance socket answers; the backup method is a copy taken through the online backup API into the configured backup root, whose retained generation count is `backup_generations`; and physical integrity verification applies to a copy before it is accepted, which is the point INV-14 covers for this store. The archived generation is kept as the evidence copy. Verification of a copy does not use the installation marker rule.
- **Role**: authoritative system of record for audit evidence
- **Status**: active database. The Audit Writer process (`scripts/audit_store/writer_main.py`) opens this store; an unavailable Writer denies the audit-required operation (fail-closed, ADR-018)
- **Permissions**: file-permission separation is a convention plus the enforced no-SQL API; no OS-level prevention is claimed (the convention is recorded by the task-level owner instruction of 2026-12-02 and by [ADR-018](../10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md) decision item 6). `DELETE` is granted only on the maintenance connection, and only to peers authenticated against that connection's own allow-list, so an append-capable peer cannot delete.
- **Capacity policy**: measured by the Audit Writer process itself (`scripts/audit_store/capacity.py`), not by the collector above, because this store has no `DbConfig` path key. The thresholds and the sampling interval are keys of `config/audit_writer.toml`, and the readings that decide the state and the levels, which follow the shared capacity vocabulary, are recorded in [db_10](db_10_audit_store.md), which owns this store's architecture.
- **Readiness**: readiness is reported through the health body, and the audit capability there is the state the Writer measured, not plain reachability (`scripts/mcp_servers/health_response.py`). At the critical state a new intent record is refused while the completion record of an operation that already ran is still appended, so the store stays serviceable for the evidence of work that happened while new side-effecting operations stop (`scripts/mcp_servers/dispatch.py`).

## mdq.sqlite

- **Owner**: the `mdq-mcp` server (`scripts/mcp_servers/mdq/`)
- **Config source**: `db_path` in `config/mdq_mcp_server.toml`
- **Schema authority**: `scripts/mcp_servers/mdq/db_schema.py`
- **Connection owner**: `scripts/mcp_servers/mdq/mdq_service.py`, `scripts/mcp_servers/mdq/health_check.py`

- **Busy timeout**: `sqlite_busy_timeout` in the MDQ server configuration
- **Lifecycle**: Created on first MDQ use; persists until deleted
- **Role**: derived store, rebuilt from the Markdown files under `allowed_dirs`
- **Status**: active database
- **Rebuild**: derived store, rebuildable from the Markdown sources; backup and rotation helpers do not cover it. To rebuild, stop the `mdq-mcp` server, delete the `db_path` file if a clean index is required, start the server (it recreates the file and tables), re-run `index_paths` over the `allowed_dirs` roots, then confirm with `stats`. See [MDQ tools](../22_mcp/mcp_04_04_mdq.md) and [ADR-008](../10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md) (Stores Outside the Four Platform Domains)
- **Capacity policy**: `config/mdq_mcp_server.toml` is the capacity owner for this store. This server's health capability entry reports a warning level as degraded and a critical level as degraded with the capacity reason code (`scripts/mcp_servers/mdq/health_check.py`), and critical refuses a write request at the entry (`scripts/mcp_servers/mdq/mdq_service.py`), `dry_run` requests excluded.
- **Capacity recovery**: the rebuild above is the recovery path; backup and rotation helpers do not cover this store and backup age is report-only, so no level is assigned for it.

## mcp_dedup.sqlite

- **Owner**: the shared MCP dispatcher (`scripts/mcp_servers/dispatch.py`)
- **Config source**: `db_path` in the `[dedup]` table of each `config/*_mcp_server.toml`
  (ten per-server tables, one shared store); `agent.toml` carries no dedup path
- **Schema authority**: `scripts/shared/mcp_dedup_schema.py` (canonical DDL: `dedup_call_state`,
  `store_meta`, `call_attempt_history`); creation also stamps the store identity: a `store_meta`
  row (store uuid + generation), `PRAGMA user_version = 2`, and the external installation marker
  `.mcp_dedup_installed` next to the database file
- **Connection owner**: `scripts/shared/mcp_dedup.py` (every connection to the store, including its read-only inspection and operator resolution)
- **Lifecycle**: Created by `deploy/init_db.sh` at deploy time (which verifies the identity stamp
  and aborts on a refused open); reopened by every dispatcher process via `open_dedup_store`;
  persists until archived by the operator
- **Role**: disposable cache per ADR-008, not a system of record; it holds operational state (owner leases) and reconciliation evidence (`call_attempt_history`)
- **Status**: active database
- **Row semantics**: `dedup_call_state` rows carry lease columns (`owner_id`,
  `lease_expires_epoch`, `attempt_number`); `pending` rows hold a lease, terminal rows
  (`completed`/`failed`/`interrupted`) are immutable. Rows also carry the result-metadata columns
  (`result_sha256`, `result_size_bytes`, `result_class`, `result_code`, `external_ref`), which are
  nullable and filled only at terminal finalization: a completed call records the stored result's
  class, digest, size and any external reference; a failed call records `replay_unavailable` with
  `result_code` set to the error class. `result_class` is one of `complete`,
  `secure_reference`, `redacted_preview`, `replay_unavailable`. `call_attempt_history` records each
  attempt/finalization/reconciliation decision. See [db_09](db_09_mcp_dedup_and_execution_snapshot.md).
- **Rebuild**: disposable cache role; backup and rotation helpers do not cover it. Unlike
  derived stores such as mdq, its operational state and reconciliation evidence are archive-only:
  it is never auto-rebuilt from any source. Recovery is the operator runbook below. See [ADR-008](../10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md) (Stores Outside the Four Platform Domains)
- **Capacity policy**: the owner is the `[dedup]` table in each `config/*_mcp_server.toml`, ten identical copies, which is the one store with no single owner configuration file. The three capacity keys are validation ranges with no default (decision U-1), so an absent key stays unconfigured and assigns no level. The store is report-only: a level never gates the store or the dispatcher (decision D-6), readiness is not affected, no write is refused, and the status vocabulary stays `ok`, `warning`, and `fail`. The DB-layer collector does not measure this store, because `DbConfig` carries no dedup path; its own process measures it through `scripts/shared/mcp_dedup_metrics.py`.
- **Capacity recovery**: the operator runbook below; nothing is rebuilt from a source here, and backup age is report-only, so no level is assigned for it.

### Operator resolution runbook (mcp_dedup)

A store open classifies the file before any write and refuses with a `DedupStoreError` state:
`lost` (a known generation's file is gone), `replaced` (the installation marker names a
different store), `legacy_or_unverified` (pre-change shape, missing identity row, or missing
marker), or `schema_mismatch` (canonical fingerprint or `PRAGMA user_version` drift). The
refusal log line and `init_db.sh`'s `[gate]` abort message name the state and the file path.

A store created before the version 2 schema bump fails this gate on its first open: the columns and the
version stamp it was created with no longer match the canonical shape, so it refuses as `schema_mismatch`
rather than being upgraded where it stands. There is no in-place migration for the added result-metadata
columns.

Resolution is `scripts/shared/mcp_dedup.py::resolve_store(db_path)`:

1. It refuses a healthy store (resolution is only for lost, replaced, legacy, or drifted stores).
2. It records the previous generation (identity row first, installation marker as fallback).
3. It archives the old file as `<path>.corrupt-<timestamp>` (wal/shm sidecars included) and
   removes the installation marker.
4. It creates a new store generation, stamps it with `previous generation + 1`, and logs the
   decision line (`archived=... previous_generation=... new_generation=...`).

An empty or missing file alone never resolves anything by itself: only this operation performs
the rollover, and services restart normally afterwards — a fresh empty store only means the
next call of each key runs for real.

## Related ADRs

- [ADR-008](../10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md) — Separation and Lifecycle Policy for Seven SQLite Stores
- [ADR-018](../10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md) — Audit Writer process boundary (Accepted)

## Keywords

- active databases
- rag.sqlite
- session.sqlite
- workflow.sqlite
- eventbus.sqlite
- audit.sqlite
- mdq.sqlite
- mcp_dedup.sqlite
- WAL
- schema authority
