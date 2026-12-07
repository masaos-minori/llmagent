## Goal
Create the real-socket integration test: append and acknowledge, concurrent clients, restart, Writer down, corrupt and missing store, stale and live socket, SIGTERM drain, `--check`, and the two binding functions (REQ-003, REQ-004, REQ-006).

## Scope
**Release unit**: N/A: not part of a release unit
One new test file under `tests/integration/`.

## Assumptions
- The Plan's phases apply in order (protocol and configuration, server and entry point, client Writer and bindings, service scripts, documents, verification), so a row may rely on every earlier row of the Plan.
- The test starts the real Writer as a subprocess (`python -m audit_store.writer_main`) with a temporary configuration file, store and socket, so it needs no `/opt/llm` path; it follows the pattern of the cross-process tests already in `tests/integration/`.
- The intent gate mapping of an unavailable Writer is already covered by `tests/agent/test_tool_approval_preflight.py`; this test asserts the typed `AuditUnavailableError` that the gate maps, rather than rebuilding the gate.
- The module carries the integration marker used by its neighbours, so the default unit run excludes it.

## Design decisions
- One module-scoped helper starts and stops a Writer subprocess; each test gets its own temporary directory so tests cannot share a store.
- Build the Agent and MCP clients through `_build_audit_client` and `build_audit_client` with AUDIT_WRITER_SOCKET set by `monkeypatch`, which is what proves the two binding sites reach a real Writer.

## Alternatives considered
Running the server in-process was rejected for the lifecycle cases: signals, exit codes and refusal at startup are only meaningful for a real process.

## Implementation
### Target file
`tests/integration/test_audit_writer_roundtrip.py` (new)
### Procedure
1. Create `tests/integration/test_audit_writer_roundtrip.py` with a Writer-subprocess helper that writes a temporary `audit_writer.toml`, starts the entry point with `--config` and `--socket`, waits for `--check` to succeed and returns a handle with `stop`.
2. Cases for the server: an append returns a record hash that matches the stored chain; several clients append concurrently and every record is acknowledged once; a client-stamped identity is replaced by the Writer's.
3. Cases for the lifecycle: a corrupt store file makes the entry point exit non-zero and create no socket; a store whose install marker exists but whose file is missing is refused and not recreated; a stale socket file is replaced and a live Writer's socket makes a second start exit with code 2; SIGTERM drains queued events and exits 0; `--check` exits 0 only while a Writer runs.
4. Cases for the clients: the Agent client from `_build_audit_client` and an MCP client from `build_audit_client` append to the real Writer; with the Writer stopped, an append raises `AuditUnavailableError`.

### Method
Subprocess plus `monkeypatch` for the environment; poll `--check` with a short timeout instead of sleeping; read the store with `sqlite3` in read-only mode to assert committed rows.

### Details
- The module is long: split helpers into the file's top and keep each test small; if it exceeds the module-size gate split the lifecycle cases into a second file and report it as a Plan amendment.
- Temporary directories are created with owner-only permissions to match the Writer's expectations.

## Compatibility considerations
N/A: test-only.

## Security considerations
N/A: test-only; the test uses temporary paths and the process's own uid.

## Rollback considerations
N/A: revert the commit (new file).

## Validation plan
- `uv run ruff format`, `uv run ruff check` and `uv run mypy` on the file.
- `uv run pytest tests/integration/test_audit_writer_roundtrip.py -q` with at least one collected test, using the integration marker selection the repository defines for `tests/integration/`.
- `git add -N` the new file, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- Every case above passes against the real Writer, including both binding functions and the refusal and lifecycle cases (REQ-003, REQ-004, REQ-006).

## Out of Scope
- The Writer, the clients and the service scripts (their own rows); the intent gate itself.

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
- **Requirement ID**: REQ-003, REQ-004, REQ-006 (real-socket evidence required by ADR-018)
- **Source issue**: `issues/20261207-093603_auditwriter001_audit-writer-process-ipc.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-095623_auditwriter001_audit-writer-process-ipc.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-102141
- **Related target files**: `tests/integration/test_audit_writer_roundtrip.py`
