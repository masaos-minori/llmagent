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

## 3. Storage Protocol Groups (`db.store_protocols`)

All protocols are `@runtime_checkable`. The embedding helpers (`get_embedding_dims`, `get_embedding_bytes`, `validate_embedding_blob`) are defined in `db/store_protocols.py` and imported from there; the dimension is a fixed code-level constant (`scripts/db/store_protocols.py::QWEN3_EMBEDDING_DIMS`), not config-driven, and `validate_embedding_blob()` rejects non-bytes (`TypeError`) and zero-byte, non-multiple-of-four, or wrong-size (`ValueError`) blobs by applying the length rules of the shared contract in `shared/vector_validation.py`.

`VectorStore` covers vector insert, KNN search (returning `(chunk_id, distance)` pairs), delete (no-op if absent) and count. `DocumentStore` covers document upsert/get/list/delete and chunk insert/count; deleting a document cascades to its chunks. The `chunk_insert` field set intentionally matches the chunk INSERT of the RAG ingestion transaction commit (`scripts/rag/ingestion/transaction_commit.py`), so callers must keep the two in sync when adding or modifying chunk fields. `SQLiteDocumentStore` raises `RuntimeError` if the generated row ID cannot be obtained (a defensive check that is normally unreachable). Method signatures: `db/store_protocols.py`.

---

## 4. SQLite Backend Implementation

`SQLiteVectorStore` and `SQLiteDocumentStore` implement the protocols above on `SQLiteHelper`; `SQLiteVectorStore` validates the embedding `BLOB` size on insert. `SQLiteMemoryDeleteStore` implements `MemoryDeleteStore` and performs atomic cross-table deletion across `memories`/`memories_fts`/`memories_vec`; `maintenance.py::prune_old_memories()` delegates to it. `MemoryDeleteStore` is a `Protocol` that allows future non-SQLite backends; `SQLiteMemoryDeleteStore` is currently the only implementation.

---

## 5. Memory-Related Tables and Operations (`MemoryStore`)

`memories`, `memories_fts`, and `memories_vec` are the legacy memory table names and `db/schema_sql.py` declares none of them; Episodic Memory is the persistent memory in `session.sqlite` (ADR-008; SHARED-003). `MemoryStore` is defined in `agent/memory/store.py` (NOT in `db/`) and uses `SQLiteHelper('session')`. Its contract at HEAD is read-only: `get_event()` returns one canonical event by `event_id`, and `search_events()` selects canonical events for the repository and branch filters. Writing is not part of this class; `save_event()` in `agent/memory/write_ops.py` inserts the event row and its derived `episodic_events_fts` row in the same transaction, and deletion happens only in the retention run (`run_retention()` in `db/episodic_retention.py`). Vector search reads `episodic_events_vec` through `VectorRetriever` in `agent/memory/retriever.py`, which raises `sqlite3.OperationalError` when the table is missing; `HybridRetriever` records that failure as an FTS-only fallback rather than failing the retrieval, so `vec0` availability is not a write-path failure condition. The `session` connection loads `vec0` by default (see the `load_vec` description in the DB overview).

---

## Keywords

- shared
- db
- protocol-backend
