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

DB store module boundaries, the `SQLiteHelper` behavior contract, and its threading boundary. Embedding helpers and memory operations: [db_05](db_05_api_and_operations-protocol-and-backend.md); maintenance: [db_06](db_06_api_and_operations-maintenance-and-rotation.md); recovery, error handling, and verification: [db_07](db_07_api_and_operations-recovery-and-reference.md).

---

## 1a. DB Store Module Boundaries

The DB store layer is split into modules with clear import boundaries. `shared/vector_validation.py` holds the embedding vector contract (element count, numeric element type rejecting booleans, finiteness, float32 range), the single definition of the embedding dimension, and the embedding helpers (`get_embedding_dims`, `get_embedding_bytes`, `validate_embedding_blob`). It lives in `shared` because `db` must not import `rag` and `shared` is the leaf layer both may import. **Rule:** import helpers from `shared.vector_validation`. The `db/store.py` re-export facade was deleted (2026-11-07) and must not be reintroduced.

### How to extend the DB store

The documents/chunks storage path stays in `scripts/rag/ingestion/`. Add embedding helpers to `shared/vector_validation.py` only, without recreating a protocol/implementation pair.

---

## 2. `SQLiteHelper` (`db/helper.py`)

`SQLiteHelper` resolves its DB file from `target` (`DbTarget` member or string; an invalid target raises `ValueError`). Path resolution and the `db_path` bypass of `build_db_config()`, connection options (`write_mode`, `row_factory`, `load_vec`, `reuse_connection`), PRAGMAs, and connection teardown are specified in [db_01 section 4](db_01_architecture_and_schema-overview-and-config.md#4-db-file-structure-and-sqlitehelper). `check_same_thread` can be set per instance (`__init__`) and per open (`open()`); an explicit value passed to `open()` also carries over as the instance setting for subsequent opens.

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
  ordering contract depends on the transaction being held as one unit
  ([db_10](db_10_audit_store.md#append-only-guarantees)). Every other turn-boundary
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
- `close()` is idempotent; close errors are logged as `WARNING` and not raised ([db_01 section 4e](db_01_architecture_and_schema-overview-and-config.md#4e-failed-close)).
- Transaction helpers such as `begin_immediate()`: [db_01 section 4c](db_01_architecture_and_schema-overview-and-config.md#4c-transaction-helpers).

---

## Keywords

- shared
- db
- module-boundaries
