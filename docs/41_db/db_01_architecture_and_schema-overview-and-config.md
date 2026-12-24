---
title: "DB Architecture and Schema - Overview and Config"
area: shared
tags:
  - shared
  - db
  - dbconfig
  - sqlitehelper
  - layer-structure
related:
  - shared_00_document-guide.md
  - db_02_architecture_and_schema-schema-reference.md
  - db_03_architecture_and_schema-migration-and-scaling.md
  - db_04_api_and_operations-module-boundaries-and-helper.md
---

# DB Architecture and Schema

- Overview → [shared_00_document-guide.md](../40_shared/shared_00_document-guide.md)
- DB API → [db_04_api_and_operations-module-boundaries-and-helper.md](db_04_api_and_operations-module-boundaries-and-helper.md)

## 1. Purpose

Describes the `db/` layer responsibilities, DB file separation, `DbConfig` boundaries, and `SQLiteHelper` connection behavior (WAL, FTS5, sqlite-vec). This document owns the separation rationale, `DbConfig`, `SQLiteHelper`, and connection behavior; the SQLite-store inventory and its six per-store attributes are maintained by [db_08](db_08_active_databases.md), which this document reaches by link.

---

## 2. DB Layer Overall Structure

`db/` separates connection lifecycle (`helper.py`), idempotent DDL creation (`create_schema.py`), embedding helpers (`shared/vector_validation.py`), and maintenance operations (`maintenance.py`: WAL checkpoint, VACUUM, purge, rotate, recover). The documents/chunks storage path lives in `scripts/rag/ingestion/`.

The `workflow` database is validated against the current schema at startup and health check; `eventbus.sqlite` is created and validated by the EventBus service and its own tool (`eventbus_06_persistence_schema_and_replay.md`). A database that does not match the current schema (shape mismatch against the canonical DDL by the shared fingerprint) is refused with an explicit error and never modified, archived, or deleted automatically; the operator archives the file and recreates it from the current canonical DDL. Automatic migration is not supported.

Four platform databases exist in the sense [db_08](db_08_active_databases.md) defines; `rag.sqlite`, `session.sqlite`, and `workflow.sqlite` have their own `DbConfig` path keys in `agent.toml` (`rag_db_path`, `session_db_path`, `workflow_db_path`), and `eventbus.sqlite` is configured only by `db_path` in `config/eventbus.toml`. The count in this sentence covers those four stores: the audit store is a platform-domain store without a `DbConfig` path key, and the system-wide inventory count of seven stores is owned by [db_08](db_08_active_databases.md). The audit store's configuration is owned by the Audit Writer's own configuration file, `config/audit_writer.toml` (read by `scripts/audit_store/writer_config.py`); `config/agent.toml` and the `DbConfig` path keys do not own it. `registry/manifests/config_ownership.yaml` is generated from the Agent's config field registry (`scripts/agent/services/config_field_registry.py`) and covers only `agent.toml` fields, so it has no row for this file. The per-store inventory and its attributes are maintained by [db_08](db_08_active_databases.md). Table definitions are in `db_02`. The files are separated because RAG indexing and conversation state have different access patterns (`rag.sqlite` writes heavily during ingestion and reads during query; `session.sqlite` appends heavily during conversations); separation avoids WAL contention.

Two derived or disposable stores live outside these platform databases. `mcp_dedup.sqlite` (the dispatcher's `dedup_call_state` dedup ledger, with `store_meta` and `call_attempt_history`; `scripts/shared/mcp_dedup.py` `DedupStore`) is a disposable cache owned by the shared MCP dispatcher: it carries operational state (owner leases) and reconciliation evidence (`call_attempt_history`), and that evidence is archive-only, because the store is never rebuilt from a source. Its identity stamp (a `store_meta` row, `PRAGMA user_version`, and an external installation marker) is stated once in [db_08](db_08_active_databases.md), and a lost, replaced, or drifted file is refused at open and archived and recreated by the operator rather than silently recreated. It is not backed up or served by `SQLiteHelper`; `mdq.sqlite` is the derived store for the MDQ MCP server (`scripts/mcp_servers/mdq/`), rebuilt from the Markdown files when its shape drifts. Their schema/dependency overview and lifecycle are in `db_09` and [db_08](db_08_active_databases.md).

**Import Boundaries:** For complete import rules, see [db_04 section 1a](db_04_api_and_operations-module-boundaries-and-helper.md#1a-db-store-module-boundaries). Callers import helpers from `shared.vector_validation`; there is no `db.store` re-export module; do not add one.

---

## 3. `DbConfig` (`db/config.py`)

`DbConfig` is the frozen configuration for the DB files (field list and validation: `shared_02_03_types_and_protocols-reference.md`). `agent.toml` sets `workflow_db_path`; the `DbConfig` field default is the single code default used when a caller constructs `DbConfig` directly. DB files themselves are created on first open using only the current canonical DDL; an existing database that does not match the current schema is refused at startup, never migrated. Parent directories must exist. The embedding dimension is a fixed code constant (`scripts/shared/vector_validation.py::get_embedding_dims()`), not a `DbConfig` field. `build_db_config()` builds it from `agent.toml`.

---

## 4. DB File Structure and `SQLiteHelper`

`SQLiteHelper` manages connection lifecycle. Its `target` (`DbTarget`: `RAG`/`SESSION`/`WORKFLOW`, enum member or same-named string) selects the DB file. The Event Bus service owns `eventbus.sqlite` and opens its own connection through `open_db()` in `scripts/eventbus/db_conn.py`; `SQLiteHelper` does not serve it.

Each `open()` call loads the `sqlite-vec` extension when enabled (then `enable_load_extension(False)`), sets `PRAGMA journal_mode=WAL`, `synchronous=NORMAL`, `busy_timeout` (from `agent.toml::sqlite_busy_timeout_ms`) and, when `write_mode=True`, `foreign_keys=ON`. The extension is loaded by default for the `rag` and `session` targets (the targets that own vec0 tables), only when `sqlite_vec_so` is non-empty, and for `session` only when `session_vector_enabled` is true; `workflow` does not load it. When `db_path` is passed explicitly (see 4a), the default follows whether `sqlite_vec_so` is non-empty. `sqlite_vec_so` is required for processes that open `rag.sqlite` or `session.sqlite`: `build_db_config()` raises when the key is empty or absent, and Agent startup validation rejects an empty value. An explicit `db_path` helper bypasses `build_db_config()` and may pass an empty `sqlite_vec_so` to skip the vec extension. Every write entry point — `open(write_mode=True)`, `execute`, `executemany`, and `fetchall` on a write statement, `executescript`, `commit`, and the transaction helpers of 4c — consults the write gate described in 4d before doing any work.

### 4a. `SQLiteHelper` constructor `db_path` override

`SQLiteHelper.__init__()` can accept a `db_path` keyword argument. If provided, it completely bypasses `build_db_config()` (i.e., loading `agent.toml`) and uses the provided `db_path` / `sqlite_vec_so` / `sqlite_timeout` / `sqlite_busy_timeout_ms` directly. This provides a path for callers like MCP servers that want to specify a DB path independently of `agent.toml`. If `db_path` is not specified, paths are resolved from the results of `build_db_config()` according to the `target` as before.

### 4b. Additional options for `open()`

`open()` accepts these options in addition to `write_mode` / `row_factory`:

- `load_vec` — `None` follows the instance default described above; an explicit `True` or `False` overrides it. The extension is loaded only when the resolved flag is `True` and `sqlite_vec_so` is non-empty. When `sqlite_vec_so` is empty the extension is not loaded even if the resolved flag is `True`, so a later access to a vec0 table fails with `sqlite3.OperationalError` instead of being skipped; a load error raises at open time. This applies to both `rag` and `session`. An explicit `load_vec=True` with an empty `sqlite_vec_so` is a contradiction and raises `ValueError` naming `sqlite_vec_so` before any connection is created; only the instance-default path keeps the skip behavior above.
- `reuse_connection` — when `True` and a connection already exists, reconnection is skipped and `__exit__` does not close it. Without it, `open()` closes a connection that is still open before connecting, so one helper never holds more than one connection; the replaced connection raises `sqlite3.ProgrammingError` when used afterwards.
- Failure handling — a failure after the connect step (extension load or PRAGMA failure, of any exception type) closes the connection before the exception propagates, `conn` stays `None`, and a failed `read_only` open also removes the sidecars that open created.

### 4c. Transaction helpers

`SQLiteHelper` provides the context manager `begin_immediate()` that wraps `BEGIN IMMEDIATE`. It attempts a `ROLLBACK` upon normal exceptions (swallowing `sqlite3.OperationalError`) and re-raises the original exception. It does not catch `BaseException` (e.g., `KeyboardInterrupt`/`SystemExit`). It is a guarded write entry point: the gate is consulted before the `BEGIN` is issued (see 4d).

### 4d. Write gate

The db layer honors a process-wide write gate created by the agent layer: the db layer does not own the gate, it refuses writes when the gate says shutdown has begun. The gate has three states — `open`, `closing`, and `closed`. A write attempted while `closing` without authorization, or while `closed`, raises `WriteGateClosed` before any statement is prepared, so a refused write never allocates a cursor or opens a transaction, and is counted as a refused write before the exception is raised; a caller that swallows the exception is still in the count. The shutdown-owned writes (the snapshot, checkpoint, and persist steps) run inside a short-lived authorized context the gate provides: writes are permitted only for the duration of that block, the authorization does not outlive it, and it does not reach a thread that was not started inside it. Reads are never gated and succeed in every state, which is what lets the checkpoint and snapshot steps keep reading after the gate closes. The refusal count is reported by the shutdown report.

### 4e. Failed close

A failure raised by `conn.close()` is logged as a warning and contained, and `conn` is reset, so the shutdown steps that run after the close still run.

---

## Keywords

- shared
- db
- dbconfig
- sqlitehelper
- layer-structure
- write-gate
