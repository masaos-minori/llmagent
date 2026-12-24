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

To document the `SQLiteHelper` behavior contract, the embedding helpers in `shared/vector_validation.py`, memory-related table operations, maintenance functions, recovery procedures in case of corruption, error handling, and operational verification plans.

---

## 1a. DB Store Module Boundaries

The DB store layer is split into modules with clear import boundaries. `shared/vector_validation.py` holds the embedding vector contract (element count, numeric element type rejecting booleans, finiteness, float32 range), the single definition of the embedding dimension, and the embedding helpers (`get_embedding_dims`, `get_embedding_bytes`, `validate_embedding_blob`) — import helpers from there. It lives in `shared` because `db` must not import `rag` and `shared` is the leaf layer both may import. **Rule:** Helpers come from `shared.vector_validation`. The `db/store.py` re-export facade was deleted (2026-11-07) and must not be reintroduced.

### How to extend the DB store

The documents/chunks storage path stays in `scripts/rag/ingestion/`. Add embedding helpers to `shared/vector_validation.py` only, without recreating a protocol/implementation pair. Caller code imports helpers from `shared.vector_validation`.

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
  `shared/store_offload.py`'s dedicated single worker (`run_store_call`). Each repository call
  opens its own short-lived
  connection and uses it inside the same worker thread; sequential awaits in
  the boundary preserve within-turn write ordering. The event loop never
  executes turn-path SQLite calls: the workflow turn path (`agent/workflow/workflow_engine.py`,
  `agent/workflow_engine_adapter.py`, `agent/tool_runner.py`) awaits its store writes and audit
  appends through an offloaded call, so the loop runs no SQLite call and no Writer exchange.
  Store offload uses one single worker rather than the default multi-worker pool, so submission
  order is completion order and the scheduler's plan order stays observable at execution time.
  One named exception: the adapter's exit-status write at the cancellation boundary runs
  synchronously, because the status row must be committed before `CancelledError` propagates.
- Single authorized exception: a connection intentionally reused across
  threads must be opened with `check_same_thread=False` and used
  sequentially only, never concurrently. Four instances ship this exception: the two below,
  `shared/mcp_dedup.py`'s `DedupStore`, and the EventBus connection (`eventbus/db_conn.py`), which
  serializes its use through its database lock.
  The two below are described here:
  `agent/workflow/state_store.py`'s `StateStore` holds its per-instance operation lock per
  connection operation on the workflow turn path; `audit_store/store.py`'s `AuditStore` holds its
  per-instance operation lock for the whole append transaction, so an append reaching the store from
  `agent.tool_audit`'s dedicated append worker is serialized rather than concurrent — the append
  ordering contract depends on the transaction being held as one unit. Every other turn-boundary
  write keeps the per-call pattern inside the worker thread.
- Audit appends use one dedicated single-worker executor owned by
  `agent.tool_audit`. The sync writer entry submits the blocking client exchange to that worker
  and waits for its result; the async entry awaits the submission. With exactly one worker,
  appends submitted in order arrive at the Writer in submission order, including the appends of a
  gathered tool group, and the append arrival order is the ordering contract the audit `seq`
  assignment depends on. The recorded posture decision is offload on that worker, not an exception
  to the loop rule. The turn_start, turn_end, tool-approval, stage-completed, and session-title
  fallback appends use the async entry. A cancelled caller does not cancel a submitted append; a
  failure that arrives after the cancellation is counted and reported.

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
