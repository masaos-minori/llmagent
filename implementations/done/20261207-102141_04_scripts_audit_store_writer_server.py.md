## Goal
Create the asyncio Unix socket server that authenticates callers by peer credentials, queues requests in a bounded queue and commits them through one store worker thread (REQ-003). New module with its tests as a companion.

## Scope
**Release unit**: N/A: not part of a release unit
One new module in `scripts/audit_store/` and `tests/audit_store/test_writer_server.py` (new). The entry point, socket directory handling and the client are other rows.

## Assumptions
- The Plan's phases apply in order (protocol and configuration, server and entry point, client Writer and bindings, service scripts, documents, verification), so a row may rely on every earlier row of the Plan. The new module imports only the standard library, `orjson` and other `audit_store` modules, so the `audit_store` layer contract in `.importlinter` holds.
- `AuditStore(db_path)` creates its SQLite connection in `__init__` with the default thread check, so it is created and used only in the worker thread. `AuditStore.append` returns the record hash after the insert and stream-head update commit, so acknowledging after `append` returns is acknowledging after commit.
- `verify_identity` runs inside `AuditStore.__init__` and raises `AuditStoreIdentityError` for a refused store; the server surfaces it to the entry point.
- SO_PEERCRED is available on this host (`socket.SO_PEERCRED`); the peer-credential reader is injectable so tests supply a stand-in uid.

## Design decisions
- Identity: derive `uid:<n>` from the peer credentials, check the uid against the effective allow-list (`effective_allowed_uids`), answer `hello` with that identity, and recompute `actor_id_hash` (SHA-256 hex of the identity string, the same function the client uses) onto every event before append, overwriting the client's stamp.
- Concurrency: the asyncio loop accepts connections and puts each `append` on a bounded `queue.Queue` of the configured size; a full queue answers queue_full immediately. One worker thread owns the store, takes requests in order, calls `AuditStore.append`, and completes each request's future after commit.
- Refusals map to the typed reply codes of the protocol module: `unauthorized`, frame_too_large, invalid_event (event rejected by `validate_event`), store_refused (store error), bad_request, queue_full.
- `status` replies with whether the store is open, the queue depth and the protocol version; no other information.

## Alternatives considered
A threaded server was rejected because the store connection is thread-bound and asyncio keeps one accept loop; an in-process queue with several store threads was rejected because the store sequence needs one ordered writer.

## Implementation
### Target file
`scripts/audit_store/writer_server.py` (new)
### Procedure
1. Create `scripts/audit_store/writer_server.py` with `peer_uid` (new) reading SO_PEERCRED, `peer_identity` (new) returning `uid:<n>`, `actor_hash` (new), and the class `AuditWriterServer` (new) taking the `WriterConfig`, the socket path and an injectable peer-credential reader.
2. `AuditWriterServer.start` starts the worker thread, waits until the store is open (re-raising `AuditStoreIdentityError` from the worker), then starts the asyncio Unix server; `stop` closes the listener, drains the queue and joins the worker.
3. The connection handler reads frames with the shared reader, authenticates the peer once per connection, and serves `hello`, `append` and `status`; `append` decodes the event, validates it with `validate_event`, overwrites the identity-derived field, enqueues it and replies after the worker completes it.
4. Create the companion test file for authentication, queue_full, commit-then-acknowledge, identity override, refusal states and the single worker thread.

### Method
The worker is a plain function over a `queue.Queue`; each queue item carries the event and a `concurrent.futures.Future`; the handler awaits the future with `asyncio.wrap_future` under the request timeout. A store exception completes the future with store_refused; a `ValueError` from validation is invalid_event.

### Details
- The queue bound and timeout come from `WriterConfig`; the maximum frame size is passed to the shared reader.
- A stand-in peer-credential reader returning a fixed uid lets the tests cover an allowed and a refused peer without a second account.
- The module stays well under the 32768 B module-size gate; split helper functions into the protocol module only if it approaches it.

### Companion test files
- `tests/audit_store/test_writer_server.py` (new)
  - Procedure: with a temporary store and an injected peer reader, cover an allowed and a refused uid, queue_full on a saturated queue, acknowledgment only after commit, the identity override of a client-stamped hash, store refusal states, and that only the worker thread touches the store.
  - Validation: `uv run pytest tests/audit_store/test_writer_server.py -q` passes with at least one collected test.

## Compatibility considerations
N/A: new module; the runtime path stays append-only and no existing caller changes.

## Security considerations
Caller identity comes only from kernel credentials; the allow-list defaults to the Writer's own uid; a client cannot assert another identity because the Writer overwrites the identity-derived field; the request set has no delete, update or query kind; the server never logs event contents.

## Rollback considerations
N/A: revert the commit (new files); nothing runs until the entry point and the service script start it.

## Validation plan
- `uv run ruff format`, `uv run ruff check`, `uv run mypy` and `uv run bandit` on the module and the test file.
- `uv run pytest tests/audit_store/test_writer_server.py -q`.
- `uv run lint-imports`.
- `git add -N` each new file, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- A non-allow-listed peer is refused and a full queue answers queue_full (REQ-003).
- An event is acknowledged only after its commit and the client's identity stamp is replaced (REQ-003).
- Only the worker thread opens and uses the store, and a refused store stops `start` with the typed state (REQ-003).

## Out of Scope
- The entry point, the socket directory and stale socket handling (the next row).
- The client Writer, retention, query and any maintenance request.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261207-110826 | 20261207-110826 | Deviation: ensure_store_not_lost() added because AuditStore silently stamps an empty file when the marker exists (INV-05); stop() reordered (drain, then close clients) after the integration test showed a held client connection blocked wait_closed. |
| 2 | Add or update tests per Validation plan | Completed | 20261207-110826 | 20261207-110826 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261207-110826 | 20261207-110826 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-003 (the single write owner of the audit store)
- **Source issue**: `issues/20261207-093603_auditwriter001_audit-writer-process-ipc.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-095623_auditwriter001_audit-writer-process-ipc.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-102141
- **Related target files**: `scripts/audit_store/writer_server.py`, `tests/audit_store/test_writer_server.py`
