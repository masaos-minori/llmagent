## Goal
Create the frame codec, the request kinds and the typed replies that the Writer server and the socket-backed client Writer share (REQ-001). New module with its protocol test as a companion.

## Scope
**Release unit**: N/A: not part of a release unit
One new module in `scripts/audit_store/` and `tests/audit_store/test_ipc_protocol.py` (new). No socket handling: this module is pure encode and decode plus constants.

## Assumptions
- The Plan's phases apply in order (protocol and configuration, server and entry point, client Writer and bindings, service scripts, documents, verification), so a row may rely on every earlier row of the Plan. The new module imports only the standard library, `orjson` and other `audit_store` modules, so the `audit_store` layer contract in `.importlinter` holds.
- Approved values (Plan background): maximum frame 16384 bytes, request timeout 5 seconds, socket `/opt/llm/run/audit_writer.sock`; `MAX_EVENT_BYTES` is 8192 in `scripts/audit_store/events.py`, so the default frame leaves room for the envelope.
- The socket path constant and its environment override name live here, because the Writer entry point and the client Writer both need them; the resolver function lives in the socket-backed client module (Plan row 6).
- The event travels as the `AuditEvent` dataclass fields; `AuditEvent` and `validate_event` are unchanged.

## Design decisions
- Frame: a 4-byte big-endian unsigned length followed by an `orjson` payload; the length is checked against the maximum before the body is read, so an oversized frame is refused without buffering it.
- Messages are JSON objects with a `kind` of `hello`, `append` or `status`; a reply is `{"ok": true, ...}` or `{"ok": false, "error": <code>}` with the code drawn from one closed set (queue_full, `unauthorized`, frame_too_large, invalid_event, store_refused, bad_request).
- The protocol carries no delete, update, query or maintenance kind, which keeps the runtime path append-only by construction.
- Provide both an asyncio reader (for the server) and a blocking socket reader (for the client) over the same codec so framing has one definition.

## Alternatives considered
HTTP and a library writer are rejected by ADR-018; newline-delimited JSON was rejected because it has no size bound before the body is read.

## Implementation
### Target file
`scripts/audit_store/ipc_protocol.py` (new)
### Procedure
1. Create `scripts/audit_store/ipc_protocol.py` with the constants `PROTOCOL_VERSION` (new), `DEFAULT_SOCKET_PATH` (new), `SOCKET_ENV_VAR` (new), `DEFAULT_MAX_FRAME_BYTES` (new) and `DEFAULT_REQUEST_TIMEOUT_SECONDS` (new), the request kinds `KIND_HELLO` (new), `KIND_APPEND` (new) and `KIND_STATUS` (new), and the reply codes `ERR_QUEUE_FULL` (new), `ERR_UNAUTHORIZED` (new), `ERR_FRAME_TOO_LARGE` (new), `ERR_INVALID_EVENT` (new), `ERR_STORE_REFUSED` (new) and `ERR_BAD_REQUEST` (new) with the closed set `REPLY_ERRORS` (new).
2. Add the exceptions `ProtocolError` (new) and `FrameTooLargeError` (new), and the functions `encode_frame` (new), `decode_payload` (new), `ok_reply` (new), `error_reply` (new), `event_to_payload` (new), `event_from_payload` (new), the asyncio reader `read_frame` (new) and the blocking reader `recv_frame` (new).
3. Create the companion test file covering round trips, the size limit, malformed payloads and every reply code.

### Method
Pure functions over bytes and dictionaries. event_to_payload uses the dataclass fields of `AuditEvent` and event_from_payload rebuilds it, raising `ProtocolError` for an unknown or missing field. Reader functions raise FrameTooLargeError before reading the body when the declared length exceeds the maximum.

### Details
- event_from_payload MUST NOT call `validate_event`; validation stays with the Writer server (Plan row 4) and the client (`AuditClient.append`).
- A zero-length or truncated frame raises `ProtocolError`; the server maps it to bad_request and closes the connection.

### Companion test files
- `tests/audit_store/test_ipc_protocol.py` (new)
  - Procedure: round-trip encode and decode, frame size limit checked before the body is read, malformed and truncated frames, event payload round trip, and the closed reply-code set.
  - Validation: `uv run pytest tests/audit_store/test_ipc_protocol.py -q` passes with at least one collected test.

## Compatibility considerations
N/A: new module; no existing caller. The reply codes are a new closed vocabulary private to the IPC and are not added to `ERROR_CODES`.

## Security considerations
The size check before the body read bounds memory per frame; payloads are parsed with `orjson` only and never evaluated; no secret is carried beyond the event the contract already allows.

## Rollback considerations
N/A: revert the commit (new files only).

## Validation plan
- `uv run ruff format`, `uv run ruff check`, `uv run mypy` and `uv run bandit` on the new module and the test file.
- `uv run pytest tests/audit_store/test_ipc_protocol.py -q`.
- `uv run lint-imports` confirms the `audit_store` layer contract.
- `git add -N` each new file, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The module defines the frame codec, the three request kinds and the closed reply set, with no delete, update or query kind (REQ-001).
- An oversized frame is refused before its body is read (REQ-001).
- The companion test passes and the layer contract holds (REQ-001).

## Out of Scope
- The server, the client Writer and any socket handling.
- Any change to `AuditEvent`, `validate_event` or `ERROR_CODES`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261207-110826 | 20261207-110826 | validated: ruff, mypy, bandit, lint-imports, targeted tests, full suite (1 inherited failure outside this plan), diff-cover 98% |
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
- **Requirement ID**: REQ-001 (frame protocol shared by the Writer and its clients)
- **Source issue**: `issues/20261207-093603_auditwriter001_audit-writer-process-ipc.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-095623_auditwriter001_audit-writer-process-ipc.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-102141
- **Related target files**: `scripts/audit_store/ipc_protocol.py`, `tests/audit_store/test_ipc_protocol.py`
