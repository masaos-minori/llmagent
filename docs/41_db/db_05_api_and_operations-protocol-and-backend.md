---
title: "DB API and Operations — Protocol and Backend"
area: shared
tags:
  - shared
  - db
  - protocol-backend
related:
  - db_04_api_and_operations-module-boundaries-and-helper.md
  - db_06_api_and_operations-maintenance-and-rotation.md
  - db_01_architecture_and_schema-overview-and-config.md
  - agent_09_01_data-layer-session-db.md
---
# DB API and Operations

- Schema → [db_01_architecture_and_schema-overview-and-config.md](db_01_architecture_and_schema-overview-and-config.md)

## 3. Storage Layer Helpers (`shared.vector_validation`)

Helper list and import rule: [db_04 section 1a](db_04_api_and_operations-module-boundaries-and-helper.md#1a-db-store-module-boundaries). The dimension is a fixed code-level constant (`scripts/shared/vector_validation.py::QWEN3_EMBEDDING_DIMS`), not config-driven, and `validate_embedding_blob()` rejects non-bytes (`TypeError`) and zero-byte, non-multiple-of-four, or wrong-size (`ValueError`) blobs by applying the length rules of the shared contract in `shared/vector_validation.py`.

---

## 5. Memory-Related Tables and Operations (`MemoryStore`)

Episodic Memory is the persistent memory in `session.sqlite` (ADR-008); the legacy `memories*` tables (SHARED-003) are described in [db_02 section 6](db_02_architecture_and_schema-schema-reference.md#6-sessionsqlite-schema). `MemoryStore` is defined in `agent/memory/store.py` (NOT in `db/`) and uses `SQLiteHelper('session')`. Its contract at HEAD is read-only: `iter_events()` walks every canonical event of a repository and branch scope in ordered batches. Writing is not part of this class; `save_event()` in `agent/memory/write_ops.py` inserts the event row and its derived `episodic_events_fts` row in the same transaction, and deletion happens only in the retention run (`run_retention()` in `db/episodic_retention.py`). Vector search reads `episodic_events_vec` through `VectorRetriever` in `agent/memory/retriever.py`, which raises `sqlite3.OperationalError` when the table is missing; `HybridRetriever` records that failure as an FTS-only fallback rather than failing the retrieval, so `vec0` availability is not a write-path failure condition. The `session` connection loads `vec0` by default ([db_01 section 4](db_01_architecture_and_schema-overview-and-config.md#4-db-file-structure-and-sqlitehelper)).

---

## Keywords

- shared
- db
- protocol-backend
