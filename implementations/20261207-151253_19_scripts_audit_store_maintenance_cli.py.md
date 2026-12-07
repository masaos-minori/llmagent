## Goal
- Give operators the four maintenance commands over the maintenance socket, so retention and verification run through typed commands and never through raw SQL (REQ-008, AC-8).

## Scope
**Release unit**: N/A: not part of a release unit

- The new module `scripts/audit_store/maintenance_cli.py` (new): the command set, the client connection, and the printed result. The frame codec and the reply code set are reused unchanged.

## Assumptions
- The commands run in the operator's shell as `python -m audit_store.maintenance_cli <command> [arguments]`; there is no REPL command here, so `rules/coding.md`'s command registry is not involved.
- The client is blocking, as `scripts/audit_store/socket_writer.py` is: one connection, one request, one reply.
- The socket path is resolved by the same rule as the runtime client: the environment override, otherwise the shared constant, with the maintenance socket derived from the runtime path in the same run directory.

## Design decisions
- Command names equal the protocol kinds: `purge`, `verify`, `hold`, `release`, so there is no alias layer that could drift from the kind set.
- Arguments are typed positional or named options mapped to the protocol's typed fields; nothing is passed as a string that could be read as SQL (AC-8).
- The CLI prints the reply fields as they are, with the refusal code when the reply is an error, and exits non-zero on any error reply. There is no local interpretation of a finding.

## Alternatives considered
- A REPL command in the agent: rejected, the audit store is reached only through the Writer's socket and the agent has no SQL access (ADR-018); an operator command belongs in the Writer package.
- Reusing `scripts/audit_store/client.py`'s `AuditWriter` protocol: rejected, that protocol is append and status only, and adding maintenance methods to it would give every client process a maintenance capability.

## Implementation
### Target file
`scripts/audit_store/maintenance_cli.py` (new)
### Procedure
- Module docstring: the four commands, that they speak the maintenance protocol, and that no command carries SQL.
- `resolve_maintenance_socket_path` (new): the environment override, otherwise the shared constant with the maintenance suffix.
- `parse_command` (new): command and arguments; an unknown command or a missing required argument is refused before connecting.
- `run_command` (new): connect, send one frame built from `scripts/audit_store/maintenance_protocol.py`, read the reply, print counts and findings, and return the exit code.
- `main` (new): parse, run, print the refusal code name for an error reply, return the exit code.
### Method
- Import the codec helpers from `audit_store.ipc_protocol` and the kinds from `audit_store.maintenance_protocol`; the `.importlinter` contract holds because `audit_store` is a leaf that imports `shared` only.
- The connection uses `socket.AF_UNIX` with the configured request timeout, so a hung Writer cannot hold an operator command open.
### Details
- Exit codes: 0 for an ok reply; 1 for an error reply; 2 when the socket cannot be reached. The names match the entry point's convention.
- `hold` prints the recorded hold identifier and scope; `release` prints the removed hold identifier; `purge` prints the deleted, blocked and batch counts; `verify` prints one line per finding.

## Compatibility considerations
- No document change is required here beyond the store document's operator section, which is its own Plan row.
- The command names must match `scripts/audit_store/maintenance_protocol.py`'s kind set, so the two rows land in the same phase.

## Security considerations
- The peer is checked against the maintenance allow-list at the connection layer, so an operator outside it gets `unauthorized` before any argument is read.
- No SQL text is built in this module; the request is a typed payload.

## Rollback considerations
- Revert the commit; the module is new, so removal is one file deletion.

## Validation plan
- `uv run pytest tests/audit_store/test_maintenance_cli.py -q` — the four commands against a stand-in maintenance server, an unknown command, a missing argument, and each error reply code.
- `uv run ruff format`, `uv run ruff check`, `uv run mypy` on this file; `uv run bandit -r scripts/ -c pyproject.toml` reports no new finding.
- `uv run lint-imports` keeps the layer contract.

## Completion criteria
- Each command sends exactly its kind with its typed arguments and prints the reply, and no path through this module accepts a statement string (AC-8).

## Out of Scope
- The maintenance connection, the purge and verification algorithms, and the second listener.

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
- **Requirement ID**: `REQ-008` (operator commands are fixed typed commands, no raw SQL)
- **Source issue**: `issues/20261207-100130_auditops001_audit-retention-integrity.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-112218_auditops001_audit-retention-integrity.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-151253
- **Related target files**: `scripts/audit_store/maintenance_cli.py`, `tests/audit_store/test_maintenance_cli.py`

### Companion test files
- `tests/audit_store/test_maintenance_cli.py` (new)
  - Procedure: model it on `tests/audit_store/test_socket_writer.py`, which uses a threaded stand-in server; cover each command's request payload, an unknown command, a missing required argument, and the exit code for each error reply code.
  - Validation: `uv run pytest tests/audit_store/test_maintenance_cli.py -q` passes.
