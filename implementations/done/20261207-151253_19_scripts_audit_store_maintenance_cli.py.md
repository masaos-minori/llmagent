## Goal
- Give operators the four maintenance commands over the maintenance socket, so retention and verification run through typed commands and never through raw SQL (REQ-008, AC-8).

## Scope
**Release unit**: N/A: not part of a release unit

- The new module `scripts/audit_store/maintenance_cli.py` (new): the command set, the client connection, and the printed result. The frame codec and the reply code set are reused unchanged.

## Assumptions
- The commands run in the operator's shell as `python -m audit_store.maintenance_cli <command> [arguments]`; there is no REPL command here, so the command registry is not involved. Citation corrected by Step 3b verification on 2026-12-07: `rules/coding.md` has no command registry; the registry is the agent's slash-command registry in `scripts/agent/commands/command_defs_list.py` (`docs/23_agent/agent_07_10_cli-and-commands-slash-commands-memory-other.md`). The conclusion holds: this module is a process entry point, not a slash command.
- The client is blocking, as `scripts/audit_store/socket_writer.py` is: one connection, one request, one reply.
- The socket path is resolved by the same rule as the runtime client: the environment override, otherwise the shared constant, with the maintenance socket derived from the runtime path in the same run directory. Verification finding of 2026-12-07: the CLI takes no path option, so the derivation applies to the runtime path the environment names. A Writer started with `--maintenance-socket` naming a path other than the derived default is therefore not reachable from this module; no option was added, because this procedure defines the resolution rule and not an option. Recorded for the owner, since the entry point does have `--maintenance-socket`.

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
- The connection uses `socket.AF_UNIX` with the configured request timeout, so a hung Writer cannot hold an operator command open. Verification finding of 2026-12-07: this module has no configuration path, so `ipc_protocol.DEFAULT_REQUEST_TIMEOUT_SECONDS`, the value `request_timeout_seconds` defaults to, is the default argument and the timeout is a parameter so a test can drive a hang.
### Details
- Exit codes: 0 for an ok reply; 1 for an error reply; 2 when the socket cannot be reached. The names match the entry point's convention. Amendment 2026-12-07 (Step 3b verification): a usage refusal (unknown command, missing required argument, disallowed argument, bad scope) also exits 1, because it is the same kind of refusal as an error reply and argparse's own exit code 2 would collide with the unreachable code here, so argparse is used with `exit_on_error=False` and the refusal reaches `main` as an exception. A protocol failure during the exchange, where the peer answers outside the protocol, is a transport failure and exits 2, as the runtime client treats an unreachable Writer.
- `hold` prints the recorded hold identifier and scope; `release` prints the removed hold identifier; `purge` prints the deleted, blocked and batch counts; `verify` prints one line per finding. Amendment 2026-12-07 (Step 3b verification): `REPLY_FIELDS` carries counts and findings only, so the reply has no identifier field. `release` prints the identifier the command named, which `release` always requires. `hold` prints the identifier the command named, or states that the Writer assigned one when the command did not name it, because the protocol requires only the scope for a hold and the server generates the identifier in that case. The print cannot show an identifier the reply does not carry.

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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-07 | 2026-12-07 | Implemented as the new module `scripts/audit_store/maintenance_cli.py`: the four commands map to the four protocol kinds and the exit codes are 0/1/2 as named; `parse_command` uses `mp.MAINTENANCE_ARGS` for the option names and `mp.parse_maintenance_request` for the kind set, required arguments, and scope grammar, so there is no command-name list and no argument rule of its own; the payload is built from the request dataclass, which is the rule's output, not from raw argv. Verification findings written into the procedure: the command-registry citation, the exit code for a usage refusal, and the printed identifier for `hold` (see Assumptions and Design decisions). One consequence is recorded here, not changed: the module has no path option, so the resolver follows the environment variable; a Writer started with `--maintenance-socket` naming a path other than the derived default cannot be reached from this module. |
| 2 | Add or update tests per Validation plan | Completed | 2026-12-07 | 2026-12-07 | New file `tests/audit_store/test_maintenance_cli.py`, modelled on `tests/audit_store/test_socket_writer.py` with the same threaded stand-in server, bound at the path the resolver derives from the environment override. Covers each command's request payload, the printed reply fields, the refusals that happen before any connection (unknown command, missing required argument, scope outside the grammar, argument outside the command), the exit code for every code in `proto.REPLY_ERRORS`, an absent socket, a peer that answers nothing, and a hang past the timeout. 23 tests pass. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-07 | 2026-12-07 | ruff format and check pass on the module and on this test file; mypy clean on both (`--no-namespace-packages`); bandit reports no finding on this file; `wc -c` below the 32768 B gate. `uv run lint-imports` keeps the layer contract, `check_test_taxonomy.py` reports no findings, `check_db_separation.py` exits 0. pytest: 23 passed for this file, 299 passed for tests/audit_store. diff-cover runs once at the end of the batch. `check_workitem_structure.py` reports no findings. `detect_stale_references.py` reports `new_target_exists` for the target this procedure declares new, which is the state every archived row-7 procedure has after implementation (the same finding appears for `scripts/audit_store/maintenance_protocol.py`); the procedure was verified clean at generation time, before the file existed, so the finding is not staleness here. |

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
