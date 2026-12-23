---
title: "DB Architecture and Schema"
area: shared
tags:
  - shared
  - db
  - schema
related:
  - db_01_architecture_and_schema-overview-and-config.md
  - shared_00_document-guide.md
  - db_04_api_and_operations-module-boundaries-and-helper.md
  - adr_02_05_008_db-seven-sqlite-store-separation.md
  - eventbus_06_persistence_schema_and_replay.md
---
# DB Architecture and Schema

- Overview → [shared_00_document-guide.md](../40_shared/shared_00_document-guide.md)
- DB API → [db_04_api_and_operations-module-boundaries-and-helper.md](db_04_api_and_operations-module-boundaries-and-helper.md)

## 5. rag.sqlite Schema

`documents` holds document metadata (unique `url`, `lang` constrained to ja/en, fetch/cache validators, chunking strategy); `chunks` holds chunk content keyed by `chunk_id`, with `doc_id` referencing `documents` `ON DELETE CASCADE`. Column definitions: `db/schema_sql.py` (`_RAG_SCHEMA_TEMPLATE`). Timestamp columns use the Z-suffix format (see Timestamp Format Policy); `fetched_at` is always supplied by callers.

### `chunks_fts` (FTS5 virtual table)

FTS5 virtual table for full-text search on chunk content, indexing `COALESCE(normalized_content, content)`. It is a derived index of `chunks`, synchronized automatically by AFTER INSERT/UPDATE/DELETE triggers on `chunks`. IMPORTANT: Do not manually synchronize chunks_fts after INSERT/UPDATE/DELETE — triggers handle it automatically.

### `chunks_vec` (sqlite-vec virtual table)

sqlite-vec virtual table for vector similarity search. Stores float32 little-endian embeddings keyed by `chunk_id`; the dimension is `scripts/shared/vector_validation.py::get_embedding_dims()`, a fixed code-level constant (not a config key). `chunks_vec` has no foreign key to `chunks`; rows are written and deleted explicitly by the ingestion and deletion paths, and the `chunks_vec_ad` trigger (AFTER DELETE ON chunks) deletes the matching row as a backstop, including when the delete comes from the `documents` cascade.

---

## 6. session.sqlite Schema

`session.sqlite` holds `sessions` (including `undo_floor_message_id`, the `/undo` compression boundary: the last `messages` row ID written by the latest compression, 0 when never compressed), `messages` (FK to `sessions` `ON DELETE CASCADE`), `episodic_events` (the authoritative Episodic Memory events), `episodic_relations` (relations between events, FK to `episodic_events` `ON DELETE CASCADE`), the derived `episodic_events_fts` (FTS5 BM25 index over content/summary/tags) and `episodic_events_vec` (sqlite-vec KNN index; dimension from the fixed `get_embedding_dims()` constant, see section 5), and `session_diagnostics` (system-level events kept apart from conversation messages because of different lifecycle and query patterns; FK to `sessions` `ON DELETE CASCADE`). Column definitions: `db/schema_sql.py`. `memories`, `memories_fts`, `memories_vec`, and `memory_links` are the legacy memory shape tracked by Known Issue SHARED-003, and `db/schema_sql.py` declares none of them; the approved model (ADR-008 Decision Detail #24) has no Semantic Memory and no pin state.

`memories.session_id` is a historical column name from that legacy shape, which `db/schema_sql.py` does not declare. The current provenance columns are `episodic_events.session_id` and `episodic_events.turn_id`. Neither establishes ownership and both intentionally have no foreign-key constraint to `sessions`. The value is retained after the source session is deleted, because Episodic events are not deleted when a session is deleted (ADR-008 Decision Detail #24). The constraint is omitted so that session deletion and retention never cascade into long-term memory, and so that an event may outlive its source session; adding a foreign key or linking the two deletions requires an ADR.

---

## 7. workflow.sqlite Schema

Initialized by `create_workflow_schema()`, used by `agent/workflow/state_store.py`. Task and tool-state tables (tasks, attempts, processed_events, artifacts, tool_call_state) are created with `CREATE TABLE IF NOT EXISTS` (DDL in `scripts/db/schema_sql.py`). `tasks.status` accepts only `pending`, `running`, `completed`, `failed`, `halted` and `attempts.status` only `running`, `completed`, `failed`: every write is validated by the workflow ops helpers before SQL runs, and fresh databases additionally carry matching CHECK constraints (the pattern already established for `tool_call_state.state`). `check_workflow_schema()` (agent startup) accepts only databases whose shape matches the current canonical schema by the shared fingerprint; a mismatch is refused, and such a database must be archived and recreated by the operator. Recovery: recreate the workflow database ([db_07 section 11](db_07_api_and_operations-recovery-and-reference.md#11-db-recreation-procedure)).

Each `attempts` row carries a lease: `owner_id` identifies the process that started the attempt and `lease_expires_at` is the explicit expiry of its execution right. Both columns are written in the same transaction that inserts the attempt row by `agent/workflow/attempt_ops.py::begin_stage_if_new()` — the sole writer of `attempts` rows — and the production caller `agent/workflow/workflow_engine.py` always supplies the lease duration: the stage `timeout_sec` plus a fixed process margin (`workflow_engine._LEASE_MARGIN_SEC`), so a lease never expires while its own stage is still executing. The lease duration is a required parameter of every attempt-start call, and the schema enforces `owner_id` and `lease_expires_at` as `NOT NULL`; `owner_id` additionally carries `CHECK(length(owner_id) > 0)`. There is no heartbeat and no lease renewal. An attempt is stale only when its explicit `lease_expires_at` has passed — an old `started_at` alone never makes an attempt stale — and `agent/workflow/state_store.py::recover_stale_attempts()` recovers only lease-expired rows; the recovery narrative is in [db_07 section 9.7](db_07_api_and_operations-recovery-and-reference.md#97-persistence-domain-policy).

Each `tasks` row carries a `task_nonce`: a globally unique opaque identifier (UUID4) generated by `create_task()`; it is never derived from caller-supplied fields. The `tasks.task_nonce` UNIQUE constraint is a backstop, not an identity or deduplication mechanism. Task identity is `task_id`: task reuse across a retained `workflow.sqlite` is by `task_id` (`get_task_by_id`), so a second `create_task()` call with identical arguments produces a new row — task-request deduplication does not exist. Stage re-execution is prevented by the event key in `processed_events`, not by the task nonce. `session_id` is the text form of the chat session id of the turn that created the task. End-of-session diagnostics count a session's tasks, workflows, execute attempts, and artifacts by this column, and a task created without a started session stores an empty string and is not counted. `turn_number` is recorded metadata only: it is a process-local counter (`agent/conversation_state_manager.py`). Neither value is part of task identity. A new session against a retained file always receives fresh, unique nonces.

`processed_events` rows are pruned on two paths, both at agent startup (implemented in `agent/workflow/recovery_ops.py`, called through `StateStore`). `StateStore.recover_stale_attempts()` deletes the rows of the (`task_id`, `stage_id`) pair of every attempt it marks failed, so a resumed stage re-executes instead of being skipped forever. `StateStore.purge_finished_workflow_events()` then deletes rows whose task is terminal (`completed`/`failed`/`halted`) with `updated_at` past the fixed 30-day `_EVENT_RETENTION_SEC` horizon. The `tasks` and `attempts` rows themselves are never pruned; the `ON DELETE CASCADE` foreign key on `processed_events.task_id` is available but no code path deletes `tasks` rows.

---

## 7a. eventbus.sqlite Schema

Independent persistence domain per [ADR-008](../10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md) INV-04: `eventbus.sqlite` is an authoritative system of record for Event, Offset, Delivery, and DLQ state. Schema authority: `scripts/eventbus/schema.sql` is the only DDL definition; the EventBus service, and the EventBus-owned tool `python -m eventbus.db_tools ensure` that `deploy/init_db.sh` runs, create the schema from that file when the `events` table is missing (Decision Target `eventbus.persistence-schema.bootstrap-ddl`). Table/column detail: [eventbus_06_persistence_schema_and_replay.md](../24_eventbus/eventbus_06_persistence_schema_and_replay.md). This document owns the schema and table reference; the store inventory and its per-store attributes are maintained by [db_08](db_08_active_databases.md), which this section reaches by link.

---

## 7b. Timestamp Format Policy

SQLite DEFAULT timestamps use strftime('%Y-%m-%dT%H:%M:%SZ', 'now') (Z suffix). Event Bus Python-side timestamps use `now_iso()` in `scripts/eventbus/json_utils.py`, which also produces the Z suffix. Python-side timestamps for workflow tables without a DEFAULT use datetime.now(UTC).isoformat(), which produces a +00:00 suffix. Consumers comparing timestamps across these sources MUST NOT assume a single suffix form.

## Keywords

- shared
- db
- schema
