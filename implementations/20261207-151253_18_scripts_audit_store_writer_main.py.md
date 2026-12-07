## Goal
- Give the Writer entry point its second socket and the exit code that reports a failed startup verification, so an operator can see why a Writer with a broken chain refuses to start (REQ-002, REQ-004; AC-2, AC-4).

## Scope
**Release unit**: N/A: not part of a release unit

- `scripts/audit_store/writer_main.py`: the second socket path, its directory and stale-socket handling, the `--maintenance-socket` option, and one new exit code.
- The existing exit codes 0 to 3, the probe behavior and the signal handling are not changed. The file exists at the evidence revision, so this is a Modify row, not a Create row.

## Assumptions
- The run directory is shared by both sockets, so `prepare_socket_dir` (line 54) is called once with either path and its owner-only mode rule applies to both.
- A stale maintenance socket is removed by the same rule as the runtime socket: only when nothing answers on it, so a live Writer is never displaced (exit code 2 still applies).
- A failed startup verification reports through the existing refusal code 1 rather than a new code, because the Plan's exit-code requirement is satisfied by the documented refusal; the new code is reserved for the case the operator must distinguish from an identity refusal. The choice is recorded as a decision below.

## Design decisions
- `EXIT_INTEGRITY_FAILURE` (new) with value 4, so a broken chain is distinguishable from a missing, drifted or corrupt store (exit 1) in a shell check. The module docstring's exit-code list gains the entry.
- `--maintenance-socket` (new) takes an optional path; when absent the maintenance socket is the runtime socket path with the `.maintenance` suffix in the same run directory, so an operator does not have to configure two paths for the common case.
- `remove_stale_socket` and `prepare_socket_dir` are called per path rather than duplicated, so the permission and staleness rules stay in one place.

## Alternatives considered
- Reuse exit code 1 for a verification failure: rejected, the operator needs to tell "the store shape is refused" from "the chain is broken", and the shell contract is the only observable surface here.
- A separate configuration key for the maintenance socket path: rejected, the socket path is not a configuration key in this repository's convention; the shared constant and the command-line option are the contract.

## Implementation
### Target file
`scripts/audit_store/writer_main.py`
### Procedure
- Add `EXIT_INTEGRITY_FAILURE` (new) with value 4 and update the docstring's exit-code line.
- `parse_args` (line 43): add `--maintenance-socket`.
- `main`: call `prepare_socket_dir` for the runtime path and the maintenance path, call `remove_stale_socket` for both, and refuse with exit 2 when either is live.
- `run_check` (line 98): unchanged for the runtime socket; when `--check` is used with a maintenance socket, the probe reports the last verification result from the status reply and exit 4 when it is a failure.
- Print the integrity failure to stderr with the stream and sequence, the same shape as the existing refusal print.
### Method
- The entry point owns socket lifecycle and exit codes only; verification itself runs in the worker through `scripts/audit_store/integrity.py`, so no algorithm is added here.
- `run_check` uses `scripts/audit_store/ipc_protocol.py`'s `status` kind, so the maintenance check does not need a maintenance kind on the runtime socket.
### Details
- The docstring's `Run as` line gains the new option.
- The maintenance socket file is created 0600 by the server, as the runtime socket is.

## Compatibility considerations
- `tests/audit_store/test_writer_main.py` keeps the diff-coverage gate for this file; its row is the companion below.
- The exit-code list is a documented contract; the change must be reflected in the same commit as the test update.

## Security considerations
- The owner-only run directory rule is applied to both sockets, so a maintenance socket cannot be created in a directory others can enter.

## Rollback considerations
- Revert the commit; the option and the exit code disappear together.

## Validation plan
- `uv run pytest tests/audit_store/test_writer_main.py -q` — the second socket lifecycle (create, stale removal, live refusal) and exit code 4.
- `uv run ruff format`, `uv run ruff check`, `uv run mypy` on this file.

## Completion criteria
- The entry point prepares and cleans both sockets, refuses a live Writer on either, and reports a failed startup verification with exit code 4 before any socket serves.

## Out of Scope
- The maintenance listener itself, the authorizer, and the operator commands.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | |
| 2 | Add or update tests per Validation plan | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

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
- **Requirement ID**: `REQ-002` (the maintenance socket's lifecycle), `REQ-004` (the exit code for a failed startup verification)
- **Source issue**: `issues/20261207-100130_auditops001_audit-retention-integrity.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-112218_auditops001_audit-retention-integrity.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-151253
- **Related target files**: `scripts/audit_store/writer_main.py`, `tests/audit_store/test_writer_main.py`

### Companion test files
- `tests/audit_store/test_writer_main.py`
  - Procedure: add the second socket's directory and stale-socket cases, the live-writer refusal on the maintenance socket, and the exit code 4 path through `run_check` with a status reply that reports a verification failure.
  - Validation: `uv run pytest tests/audit_store/test_writer_main.py -q` passes.
