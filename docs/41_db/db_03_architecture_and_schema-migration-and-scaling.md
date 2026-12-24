---
title: "DB Architecture and Schema - Migration and Scaling"
area: shared
tags:
  - shared
  - db
  - migration
  - constraints
  - scaling-limits
  - ai-reference
related:
  - shared_00_document-guide.md
  - db_01_architecture_and_schema-overview-and-config.md
  - db_02_architecture_and_schema-schema-reference.md
  - db_04_api_and_operations-module-boundaries-and-helper.md
  - db_07_api_and_operations-recovery-and-reference.md
  - db_10_audit_store.md
  - adr_02_01_018_platform-audit-writer-process-boundary.md
---

# DB Architecture and Schema

- Overview → [shared_00_document-guide.md](../40_shared/shared_00_document-guide.md)
- DB API → [db_04_api_and_operations-module-boundaries-and-helper.md](db_04_api_and_operations-module-boundaries-and-helper.md)

## 8. Schema Generation and Current-Schema-Only Policy

`create_schema()` (`db/create_schema.py`) initializes the rag, session and workflow schemas; `eventbus.sqlite` is created by `python -m eventbus.db_tools ensure` (section 8b).

- All statements in create-only DDL use `IF NOT EXISTS` — idempotent and safe to run multiple times.
- **No automatic migration and no version stamping of existing databases exist for any domain.** A database that does not match the current schema is refused at startup or by a health/deploy gate and is never mutated, archived, or deleted by the software. The operator archives it and recreates it from the current canonical DDL.
- Refusal wording (identical policy, per-domain wording): "The database does not match the current schema. Automatic migration and version stamping are not supported. Stop the service, archive the existing database if required, remove or rename it, and create a new database using the current schema."
- `create_schema()` is a wrapper that calls the three per-database initializers in order: `create_rag_schema()` and `create_session_schema()` run create-only DDL; `create_workflow_schema()` runs the create-only DDL without recording any version; eventbus.sqlite is created by the EventBus-owned tool and the service from `scripts/eventbus/schema.sql` (section 8b). Against an existing matching file all three change nothing.
- The embedding dimension is a fixed code-level constant (`get_embedding_dims()`), not a config key.

### Recreating `session.sqlite`: Session and Memory Recovery

Recreating `session.sqlite` physically removes both sessions and Episodic Memory; neither is carried over (ADR-008 Decision Detail 22):

1. Export any conversation worth keeping with `/session export` before recreating.
2. Recreate `session.sqlite` (Archive → Delete → Recreate).
3. To keep Episodic Memory, restore a verified backup of the whole Session DB instead of recreating; destructive recreation, without carrying Episodic Memory over, is the final policy (ADR-008 Decision Detail #22).
4. Past session history is not restored into the database, and `/session export` output is for human reference only.

### 8a. Startup Validation for `workflow.sqlite`

`workflow.sqlite` is accepted only when its whole shape matches the canonical workflow DDL (`scripts/db/schema_sql.py::build_workflow_schema_sql()`) by the shared fingerprint (`scripts/shared/schema_fingerprint.py`). `check_workflow_schema()` (agent startup) and the deploy pre-flight (`deploy/init_db.sh`) enforce this gate. Any other shape — including legacy migration-era files carrying `schema_migrations` or `workflow_schema_version` — is refused with the explicit archive-and-recreate error, and the file is left untouched for manual archive-and-recreate. The workflow domain has no version identifier and no migration path.

### 8b. Startup Validation for `eventbus.sqlite`

The EventBus service (`open_db()`) and the EventBus-owned tool (`python -m eventbus.db_tools ensure`) both create the schema from the single DDL definition in `scripts/eventbus/schema.sql`. Validation gates:

- An existing database is accepted only when its shape matches the canonical DDL by the shared fingerprint (`scripts/shared/schema_fingerprint.py`) computed from `schema.sql` at runtime.
- Any shape difference is refused. Every refusal names the database path and leaves the file unmodified.

`events.published_at` has no `DEFAULT` in `schema.sql`; every insert path (`POST /publish` and the DLQ requeue) supplies `published_at` explicitly. Table roles: `eventbus_06_persistence_schema_and_replay.md`.

### 8c. RAG Consistency Verification

`db/rag_consistency.py::check_rag_consistency()` is a read-only verification function that compares row counts of `chunks`, `chunks_fts`, and `chunks_vec`, returning a `RagConsistencyReport` (`db/models.py`). See code for details on consistency conditions and error message generation logic.

### 8d. Create-Only Tables for `mdq.sqlite`

`scripts/mcp_servers/mdq/db_schema.py::create_production_tables()` creates the `mdq.sqlite` tables, triggers, and index state with `IF NOT EXISTS` statements every time the MDQ service starts; nothing is dropped or rewritten. An existing `mdq.sqlite` is accepted only when each stored definition matches the canonical DDL after normalization — the tables, the FTS5 table, and the three `chunks` trigger bodies — so a name-only match is not acceptance, and a mismatch is refused. The canonical text the stored definitions are compared against has one source, `scripts/shared/mdq_schema.py`, and its shape identity is the value the health body and the execution snapshot publish. `mdq.sqlite` is a derived store: a store older than the supported baseline is recovered by deleting the file and re-indexing the Markdown files (section 8e).

The `chunks_vec` (`rag.sqlite`) and `episodic_events_vec` (`session.sqlite`) tables defined in `db/schema_sql.py` are unrelated to the MDQ schema and are unaffected. `memories_vec` is the legacy name of the session vector table and `db/schema_sql.py` declares no such table.

### 8e. Supported Baseline and Archive-and-Recreate Runbook

This document owns the schema baseline, the change policy, archive-and-recreate, data loss, and rollback; the store inventory and its per-store attributes are maintained by [db_08](db_08_active_databases.md), which this section reaches by link.

The only supported source schema of each database is the schema of the current release. Nothing migrates: `rag`, `session`, `workflow`, `eventbus`, and `mdq` all accept the current shape only, validated at startup by the shared fingerprint, and an older or drifted database is refused; `mcp_dedup` classifies its file at open (`lost`, `replaced`, `legacy_or_unverified`, `schema_mismatch`, `identity_mismatch`) and refuses a store whose identity stamp, as [db_08](db_08_active_databases.md) records it, is missing or drifted, or whose reopened config fingerprint no longer matches the installed store (`identity_mismatch`) — it is never silently recreated empty. The operator archives such a file and the next creation issues a new store generation (see the [db_08](db_08_active_databases.md) runbook). The rule for the six stores, scoped as [db_08](db_08_active_databases.md) defines it — the four platform databases plus the two stores outside that scope — is ADR-008 Decision Detail #22. The audit store is outside this six-store scope for the shared-fingerprint rule: its schema-mismatch and identity behavior is stated by [ADR-018](../10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md) and by [db_10](db_10_audit_store.md), which are reached by link here, and no migration rule for it is stated in this document.

| Database | Accepted schema | Recovery when not accepted | Owner |
|---|---|---|---|
| `workflow.sqlite` | Canonical task-table shape validated by the shared fingerprint | Archive and recreate (runbook below) | The workflow engine |
| `eventbus.sqlite` | Canonical `schema.sql` shape validated by the shared fingerprint | Archive and recreate (runbook below) | The EventBus service |
| `mdq.sqlite` | The current `chunks` shape, keyed by `chunk_id`, carrying the FTS5 definition and the three trigger bodies as the canonical text defines them | Archive the file, quarantine its `-wal`/`-shm` sidecars before removal, then delete and re-index the Markdown files; the recreated store must be accepted by the shared fingerprint, the readiness conditions must report `healthy` — the definition comparison and the trigger synchronization probe passing and the FTS index not empty over the rows it should cover — before the store is accepted, and the re-indexed counts must match the Markdown sources (section 8d, db_07 section 11) | The `mdq-mcp` server |
| `rag.sqlite`, `session.sqlite` | Current create-only shape | Archive and recreate (runbook below) | RAG / session layers |
| `mcp_dedup.sqlite` | Current three-table shape carrying the identity stamp that [db_08](db_08_active_databases.md) records and the nullable result-metadata columns on `dedup_call_state` | Operator archives the refused file; `resolve_store` creates a new store generation ([db_08](db_08_active_databases.md) runbook) | The shared MCP dispatcher |

Recreation impact when a database is not accepted (full procedure: [db_07 section 11](db_07_api_and_operations-recovery-and-reference.md#11-db-recreation-procedure)):

| Database | Data loss possible | Backup before recreation | Rollback |
|---|---|---|---|
| `workflow.sqlite` | Yes — task history is not carried over | Required: `rotate_all_dbs()` archives it (db_07 section 11, step 1) | Restore the archived file |
| `eventbus.sqlite` | Yes — events and delivery state are not carried over | Required: `python -m eventbus.db_tools rotate` archives it (for a shape-mismatched file it keeps the copy but exits non-zero) | Restore the archived file manually; no automated restoration path exists (db_07 section 9) |
| `mdq.sqlite` | No lasting loss — derived store, rebuilt from the Markdown files | Not required | Restore the archived file, confirm the recreated store is accepted by the shared fingerprint and the re-indexed counts match the Markdown sources, and re-run the re-index (section 8d, db_07 section 11) |
| `session.sqlite` | Yes — sessions and Episodic Memory are lost; the only recovery source is a verified backup | Required: export conversations with `/session export`; `rotate_all_dbs()` archives the file | Restore the archived file |
| `rag.sqlite` | Yes — the corpus is re-ingested | Required: `rotate_all_dbs()` archives it | Restore the archived file |
| `mcp_dedup.sqlite` | No lasting loss — disposable cache; its operational state (owner leases) and reconciliation evidence (`call_attempt_history`) are archive-only, so non-retryable tools are rejected until the operator resolves the state | Not required | Operator resolution: `resolve_store` archives the file as `.corrupt-<ts>` and creates a new generation ([db_08](db_08_active_databases.md) runbook) |

Archive-and-recreate runbook (operator procedure; details in [db_07 section 11](db_07_api_and_operations-recovery-and-reference.md#11-db-recreation-procedure)):

1. Stop the affected service.
2. Archive the refused database with `rotate_all_dbs()` (per-DB archive helpers, verified copies); for `eventbus.sqlite`, use `python -m eventbus.db_tools rotate`, which for a shape-mismatched file keeps the copy but exits non-zero (confirm that `PRAGMA integrity_check` on the copy reports `ok`).
3. Remove or rename the refused file. Automatic migration is not supported; do not attempt one.
4. Recreate the database with the current canonical DDL: `deploy/init_db.sh`, or `create_schema()` for rag, session and workflow, or `python -m eventbus.db_tools ensure` for `eventbus.sqlite`.
5. Restart the service; the startup gate now accepts the new file.

How to read a database's current schema without changing it: [DB API and Operations](db_07_api_and_operations-recovery-and-reference.md#11a-identifying-a-databases-current-schema) (section 11a).

---

## 9. Schema Evolution

Schema evolution rules per database are defined in sections 8 through 8d. A canonical DDL change (workflow `schema_sql.py`, eventbus `schema.sql`, rag/session create-only DDL) lands as a new current shape: databases matching the previous shape stop matching and must be archived and recreated by the operator; there is no registered migration path to bridge shapes. The minimum supported source schema is always the current release (section 8e).

---

## 10. Source of Truth

DDL source: `db/schema_sql.py`; schema initialization entry point: `db/create_schema.py::create_schema()`; deploy initialization entry point: `deploy/init_db.sh`; DB connection helper: `db/helper.py::SQLiteHelper`; DB files: `rag.sqlite`, `session.sqlite`, `workflow.sqlite`, `eventbus.sqlite`; Event Bus schema (DDL only): `scripts/eventbus/schema.sql`; mdq.sqlite canonical DDL text and its shape identity: `scripts/shared/mdq_schema.py` (the single source the definition comparison reads), mdq.sqlite schema creation entry point: `scripts/mcp_servers/mdq/db_schema.py::create_production_tables()` (see section 8d).

## 11. Storage Growth

The `consumer_delivery` table grows proportionally to the product of (number of consumers × number of events). For a single consumer, this is bounded by the total number of events. For multiple consumers, the growth is linear with respect to the number of consumers.

Retention is implemented as a dedicated maintenance task (`retention_loop` in `scripts/eventbus/retention.py`), gated on the `retention_enabled` configuration flag. Each cycle purges at most one Event once every active retention participant has acknowledged it or been decommissioned and no blocker applies; the purge unit removes the `events`, `consumer_delivery`, and `dlq_outbox` rows of that Event in a single transaction, and the persisted `retention_state` table records the replay floor. Capacity signals (database size, WAL size, free disk, purge lag, blocked purges, last retention result) drive the health and readiness endpoints. ADR-008 Decision Detail #23 states the corresponding rule: the retention rule is owned by ADR-006, and no unbounded growth is accepted for `eventbus.sqlite`.

**Mitigation status:**
- Implemented: the state-aware, blocker-checked purge above, run by the dedicated task within its configured bounds.
- Not implemented and not the rule: age-based deletion. No EventBus-generated event timestamp exists in the `events` table, so eligibility is the blocker set only (Plan UNK-04).
- Not implemented and not planned: partitioning by consumer_id or event_id, and a separate database per consumer.

The `consumer_offsets` table has constant-size growth (one row per consumer), regardless of the number of events.

## 12. Scaling Limits and Migration Indicators

The current RAG architecture uses single-node SQLite. This is suitable for team-scale deployments where corpus size is moderate and concurrent writes are infrequent.
The following indicators suggest a need for re-evaluation.

### Corpus Size

- **When the `chunks` table grows large:** KNN scan time in `chunks_vec` increases linearly with corpus size. Monitor RAG query latency as the corpus grows. *(Note: Actual thresholds depend on hardware and embedding dimensions.)*
- **When the DB file grows large:** Latency for `VACUUM`, backups, and WAL checkpoints will increase, and `/session vacuum` will take longer.

### Write Concurrency

- When multiple `RagIngester` processes write to the same `rag.sqlite`, they are serialized at the WAL layer. If ingestion throughput becomes a bottleneck, SQLite write serialization may become a constraint.
- **Indicator:** WAL files grow faster than checkpointing can shrink them. Monitor via `/session health`.

### FTS5 Search Latency

- **Indicator:** RAG query latency is consistently higher than the deployment's accepted latency. Since FTS5 BM25 scales with document count, search speed may decrease with very large corpora.

### Operational Complexity Indicators

- Backups and point-in-time recovery become more complex as file sizes increase.
- Sharing the same DB file across multiple environments is not supported (SQLite is a single-file system).
- Resolving issues with `/session rag-consistency` becomes harder as scale increases.

### Migration Indicator Checklist

Consider architectural review if two or more apply:

- [ ] p95 KNN search latency exceeds the deployment's accepted latency
- [ ] DB file size makes backup, `VACUUM`, or recovery windows unacceptable
- [ ] WAL checkpoints consistently take longer than the deployment's accepted duration
- [ ] Ingestion queue depth keeps growing faster than it drains
- [ ] Multiple teams or processes require simultaneous write access

Monitor these indicators during normal operation using `/session health` and `/session rag-consistency`.

### Considerations when limits are approached

- **Vector Search:** Dedicated vector databases (Approximate Nearest Neighbor search, distributed indexing) outperform `sqlite-vec` at very large vector counts.
- **Full-Text Search:** Full-text search services offer lower latency for large corpora.
- **Hybrid Store:** Relational DB + Vector extensions (e.g., `pgvector` compatible) allow scaling write concurrency while maintaining SQL semantics.

> **Note:** The indicators above are qualitative and are not backed by benchmarking. Actual limits depend on hardware, embedding dimensions, query patterns, and corpus characteristics. Always verify in individual deployment environments before treating any threshold as definitive.

## 13. Schema Change Checklist

Before performing a schema change task, answer all of the following:

- [ ] Which DB is affected? (rag/session/workflow/eventbus/mdq)
- [ ] Which schema source files are affected?
- [ ] Is this a DDL change exclusive to new installations?
- [ ] Which gate (startup, health check, deploy pre-flight) will refuse databases matching the old shape, and which docs and manifests must be regenerated with the new shape?
- [ ] Is database recreation required for existing databases? (No migration path exists; recreation is the only recovery)
- [ ] Is there a possibility of data loss?
- [ ] Are tests updated to reflect the schema behavior?
- [ ] Which component is affected: RAG, session, workflow, eventbus, or MDQ?

## Keywords

- shared
- db
- migration
- constraints
- scaling-limits
- ai-reference
