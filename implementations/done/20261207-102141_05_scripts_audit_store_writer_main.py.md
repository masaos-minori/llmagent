## Goal
Create the runnable Writer entry point with startup refusal, socket directory and stale-socket handling, SIGTERM drain and a readiness check mode (REQ-004).

## Scope
**Release unit**: N/A: not part of a release unit
One new module in `scripts/audit_store/`, run as a module. Its behavior is verified by the Plan's real-socket integration test row.

## Assumptions
- The Plan's phases apply in order (protocol and configuration, server and entry point, client Writer and bindings, service scripts, documents, verification), so a row may rely on every earlier row of the Plan. The new module imports only the standard library, `orjson` and other `audit_store` modules, so the `audit_store` layer contract in `.importlinter` holds.
- Exit codes: 0 for a clean stop or a successful check, 1 for a refused store (the typed state is printed), 2 when a live Writer already owns the socket, 3 when the check finds no Writer.
- The socket path comes from the shared resolver of the socket-backed client module (the environment override or the constant); this entry point may also take a `--socket` option for sandboxes and tests.
- Directory and socket permissions follow ADR-018: the run directory owner-only (0700) and the socket 0600; the store directory and file permissions are the deploy script's and the store's concern.

## Design decisions
- A stale socket is removed only when a `status` probe finds no listener; a live listener makes the start fail with exit code 2, so two Writers never share a socket.
- The socket file is created with a restrictive umask and then chmod to 0600.
- SIGTERM and SIGINT stop accepting, drain the queue through the server `stop`, remove the socket file and exit 0.
- A refused store (`AuditStoreIdentityError`) is printed with its state name and exits 1 before any socket exists, so clients see an unreachable Writer.

## Alternatives considered
Starting the Writer inside the Agent process was rejected by ADR-018 (one write owner, separate process).

## Implementation
### Target file
`scripts/audit_store/writer_main.py` (new)
### Procedure
1. Create `scripts/audit_store/writer_main.py` with `parse_args` (new) for `--config`, `--socket` and `--check`, `prepare_socket_dir` (new), `remove_stale_socket` (new), `run_check` (new) and `main` (new) returning the exit code.
2. `main` loads the configuration, prepares the socket directory, removes a stale socket or refuses on a live one, builds the server, starts it (printing the typed state and returning 1 on `AuditStoreIdentityError`), installs the SIGTERM and SIGINT handlers and runs until stopped.
3. `run_check` sends a `status` request with the request timeout and returns 0 only when a Writer answers with the store open.
4. Add the `if __name__ == "__main__"` guard so `python -m audit_store.writer_main` runs it.

### Method
Use `asyncio.run` for the server lifetime and `loop.add_signal_handler` for the signals; `run_check` uses the blocking client reader of the protocol module with a short socket timeout and never raises (it returns the exit code).

### Details
- The probe for a stale socket is a connect attempt with a short timeout; `ConnectionRefusedError` or `FileNotFoundError` means stale.
- The refusal message prints the state name from `REFUSAL_STATES` and never a path.
- The module is small enough to stay under the 32768 B module-size gate.

## Compatibility considerations
N/A: new entry point; nothing calls it until the service script starts it.

## Security considerations
Owner-only run directory and socket; a stale-socket removal cannot take a live Writer's socket; the typed refusal prints no path or secret; no network listener is opened.

## Rollback considerations
N/A: revert the commit; a running Writer is stopped by the operator, which is outside the repository.

## Validation plan
- `uv run ruff format`, `uv run ruff check`, `uv run mypy` and `uv run bandit` on the module (a Unix socket and a `chmod` are expected review points).
- `uv run pytest tests/integration/test_audit_writer_roundtrip.py -q` after the integration test row is applied.
- `uv run lint-imports`.
- `git add -N` the new file, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- A refused store stops the entry point with the typed state and creates no socket or empty store (REQ-004).
- A stale socket is replaced and a live one is not; the socket is 0600 in a 0700 directory (REQ-004).
- SIGTERM drains and exits 0, and `--check` exits 0 only when a Writer answers (REQ-004).

## Out of Scope
- The server internals (previous row) and the service script start order (the deploy rows).
- Any retention, backup or maintenance command.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261207-110826 | 20261207-110826 | Deviation: os.umask(0o077) added so the store files are owner-only; unreadable or corrupt store files are refused with a typed message; tests/audit_store/test_writer_main.py added for the diff-coverage gate (the integration test covers the process behavior). |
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
- **Requirement ID**: REQ-004 (the Writer entry point and socket lifecycle)
- **Source issue**: `issues/20261207-093603_auditwriter001_audit-writer-process-ipc.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-095623_auditwriter001_audit-writer-process-ipc.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-102141
- **Related target files**: `scripts/audit_store/writer_main.py`
