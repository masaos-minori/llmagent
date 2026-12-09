---
title: "DB API and Operations — Module Boundaries and Helper"
area: shared
tags:
  - shared
  - db
  - module-boundaries
related:
  - db_05_api_and_operations-protocol-and-backend.md
  - db_06_api_and_operations-maintenance-and-rotation.md
  - db_01_architecture_and_schema-overview-and-config.md
---
# DB API and Operations

- Schema → [db_01_architecture_and_schema-overview-and-config.md](db_01_architecture_and_schema-overview-and-config.md)

## 1. Purpose

To document the `SQLiteHelper` behavior contract, the protocol groups and implementations in `db/store_protocols.py` and `db/store_impl.py`, memory-related table operations, maintenance functions, recovery procedures in case of corruption, error handling, and operational verification plans.

---

## 1a. DB Store Module Boundaries

The DB store layer is split into modules with clear import boundaries. `db/store_protocols.py` holds the protocol definitions for storage contracts and the embedding helpers (`get_embedding_dims`, `get_embedding_bytes`, `validate_embedding_blob`) — import contracts and helpers from here. The embedding vector contract itself (element count, numeric element type rejecting booleans, finiteness, float32 range) lives in `shared/vector_validation.py`, because `db` must not import `rag` and `shared` is the leaf layer both may import; the dimension stays defined only here and is passed to the shared helper as an argument. `db/store_impl.py` provides the concrete SQLite implementations — import implementations from here. **Rule:** Contracts and helpers come from `db.store_protocols`; SQLite implementations come from `db.store_impl`. The `db/store.py` re-export facade was deleted (2026-11-07) and must not be reintroduced.

### How to extend the DB store

Add the `Protocol` to `db/store_protocols.py` and implement it in `db/store_impl.py`. Caller code imports contracts and helpers from `db.store_protocols` and implementations from `db.store_impl`.

---

## 2. `SQLiteHelper` (`db/helper.py`)

`SQLiteHelper` resolves its DB file from `target` (`DbTarget` member or string; an invalid target raises `ValueError`). Path and settings come from `build_db_config()` unless `db_path` is passed explicitly, in which case `build_db_config()` is bypassed entirely and `sqlite_vec_so` / `sqlite_timeout` / `sqlite_busy_timeout_ms` are taken from the arguments, so MCP servers can self-contain DB configuration without reading `agent.toml`. Connection options (`write_mode`, `row_factory`, `load_vec`, `reuse_connection`, `check_same_thread`) and the PRAGMAs applied on every open are specified in [db_01 section 4](db_01_architecture_and_schema-overview-and-config.md#4-db-file-structure-and-sqlitehelper); the `load_vec` default depends on the target and `sqlite_vec_so`. `open()` owns the single connection teardown: a post-connect failure closes the connection it was configuring before the exception propagates, an explicit `load_vec=True` without a configured `sqlite_vec_so` raises before connecting, and a re-open without `reuse_connection` closes the connection it replaces. `check_same_thread` can be set per instance (`__init__`) and per open (`open()`); an explicit value passed to `open()` also carries over as the instance setting for subsequent opens.

### Threading boundary

- Default rule: a helper connection is opened, used, and closed on one thread
  (connection-per-call). `check_same_thread=True` enforcement stays in force
  for all non-turn paths; touching a connection from a thread other than its
  creating thread raises `sqlite3.ProgrammingError`.
- Turn-boundary writes (`agent/turn_persistence.py` delegating to
  `agent/session_message_repo.py`) execute on worker threads via
  `asyncio.to_thread`. Each repository call opens its own short-lived
  connection and uses it inside the same worker thread; sequential awaits in
  the boundary preserve within-turn write ordering. The event loop never
  executes turn-path SQLite calls.
- Single authorized exception: a connection intentionally reused across
  threads must be opened with `check_same_thread=False` and used
  sequentially only, never concurrently. No turn-boundary connection is reused
  across threads today; the per-call pattern inside the worker thread is what
  ships.

The session persistence boundary these rules apply to is described in
[agent_04_03](../23_agent/agent_04_03_state-and-persistence-platform-databases.md).

Error semantics:
- `execute()` raises `RuntimeError` when no connection is open and `ValueError` for an empty `sql`.
- `executescript()` commits pending transactions before execution.
- `commit()` logs `ERROR` and re-raises `sqlite3.OperationalError`.
- `close()` is idempotent; close errors are logged as `WARNING` and not raised.
- Context-manager methods such as `begin_immediate()` provide atomic transaction control.

---

## Keywords

- shared
- db
- module-boundaries
