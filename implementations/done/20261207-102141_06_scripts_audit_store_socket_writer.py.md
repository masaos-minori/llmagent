## Goal
Create the socket-backed `AuditWriter` implementation and the socket path resolver that replace `UnavailableWriter` at the two binding sites (REQ-005, REQ-006). New module with its tests as a companion.

## Scope
**Release unit**: N/A: not part of a release unit
One new module in `scripts/audit_store/` and `tests/audit_store/test_socket_writer.py` (new). The two binding sites are the next two rows.

## Assumptions
- The Plan's phases apply in order (protocol and configuration, server and entry point, client Writer and bindings, service scripts, documents, verification), so a row may rely on every earlier row of the Plan. The new module imports only the standard library, `orjson` and other `audit_store` modules, so the `audit_store` layer contract in `.importlinter` holds.
- The class satisfies the existing `AuditWriter` protocol in `scripts/audit_store/client.py` (`append`, `is_available`, `caller_identity`) without changing it, and raises `AuditUnavailableError` for every failure, so callers see today's fail-closed behavior when no Writer runs.
- `AuditClient.append` calls `is_available` before `caller_identity`, and `caller_identity` must be the identity the Writer returned in `hello`; the Writer then overwrites the derived field anyway.
- MCP child processes do not inherit AUDIT_WRITER_SOCKET (their environment is built from a fixed allow-list), so the constant is what they use; the override reaches the Agent and tests only.

## Design decisions
- Connect on demand with the shared request timeout; keep one connection per client and reconnect after any failure; `hello` is sent once per connection and its identity cached.
- `is_available` performs a `status` exchange and caches the answer for a short window (STATUS_CACHE_SECONDS) so the call boundary and the health body stay cheap.
- A frame, timeout, connection, protocol or typed refusal error from the Writer raises `AuditUnavailableError` with a short non-sensitive message; `unauthorized` maps to `UnauthenticatedCallerError`-free refusal too (still `AuditUnavailableError`) so no path can proceed on a refusal.
- resolve_socket_path returns the environment override when set, otherwise the shared constant.

## Alternatives considered
A persistent background connection thread was rejected as unnecessary complexity for a single-operator host; per-call connection was rejected for latency on every audit append.

## Implementation
### Target file
`scripts/audit_store/socket_writer.py` (new)
### Procedure
1. Create `scripts/audit_store/socket_writer.py` with `STATUS_CACHE_SECONDS` (new), `resolve_socket_path` (new) and the class `SocketWriter` (new) implementing `append`, `is_available`, `caller_identity` and `close`.
2. `append` encodes the event with the protocol module, sends it, reads the reply under the timeout, returns the record hash on success and raises `AuditUnavailableError` for every refusal or failure.
3. `caller_identity` returns the identity learned by `hello` and the empty string when no connection can be made, which `AuditClient` already treats as unauthenticated.
4. Create the companion test file covering identity from `hello`, a timeout, each failure mapped to `AuditUnavailableError`, and the availability cache.

### Method
Blocking `socket` with `settimeout`; the frame helpers come from the protocol module; no threads. A lock guards the connection so concurrent callers in one process serialize on it.

### Details
- The cache window is short (one second) so a Writer restart is noticed quickly.
- No event content is logged on a failure.

### Companion test files
- `tests/audit_store/test_socket_writer.py` (new)
  - Procedure: against a stand-in server on a temporary socket, cover identity from `hello`, a reply timeout, a closed connection, each typed refusal mapped to `AuditUnavailableError`, and the availability cache window.
  - Validation: `uv run pytest tests/audit_store/test_socket_writer.py -q` passes with at least one collected test.

## Compatibility considerations
Implements the existing `AuditWriter` protocol unchanged; `UnavailableWriter` stays as the explicit state and for tests.

## Security considerations
Identity is whatever the Writer reports, never a caller-declared value; failures raise the typed error so an audit-required operation is denied; no event content or path is logged.

## Rollback considerations
N/A: revert the commit together with the two binding rows; the previous binding restores today's behavior.

## Validation plan
- `uv run ruff format`, `uv run ruff check`, `uv run mypy` and `uv run bandit` on the module and the test file.
- `uv run pytest tests/audit_store/test_socket_writer.py tests/audit_store/test_client.py -q`.
- `uv run lint-imports`.
- `git add -N` each new file, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The class implements the `AuditWriter` protocol and raises `AuditUnavailableError` for every failure (REQ-005).
- The identity comes from the Writer and every call is bounded by the timeout (REQ-005).
- The resolver returns the override or the constant (REQ-006).

## Out of Scope
- The two binding sites (next two rows) and the integration test.
- Any change to `AuditClient` or the `AuditWriter` protocol.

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
- **Requirement ID**: REQ-005 and REQ-006 (the socket-backed client Writer and the socket path resolver)
- **Source issue**: `issues/20261207-093603_auditwriter001_audit-writer-process-ipc.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-095623_auditwriter001_audit-writer-process-ipc.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-102141
- **Related target files**: `scripts/audit_store/socket_writer.py`, `tests/audit_store/test_socket_writer.py`
