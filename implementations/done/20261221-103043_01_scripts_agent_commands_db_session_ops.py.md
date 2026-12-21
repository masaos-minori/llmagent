## Goal
- Remove the swallowed-error branch of `DbSessionOps.purge` that returns a zero `DbPurgeResult` for an invalid argument and so makes the job framework record a phantom completed run. `DbSessionOps` exposes one parse step for the purge arguments (REQ-003), `purge` takes the parsed values and only calls the service, and valid purge behavior is unchanged (REQ-004).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `purge` in `scripts/agent/commands/db_session_ops.py` and one new parse method; the dispatcher side is the row-2 document of this Plan.
- Plan: `plans/20261221-095139_cmdrev001_purge-phantom-completion.md`, row 1.

## Assumptions
- Order: implement this document and the dispatcher document (`implementations/20261221-103043_02_scripts_agent_commands_cmd_session.py.md`) in one change set; after only this one the dispatcher would call the old `purge(rest, ...)` signature. Implement this file first, then the dispatcher, then the tests.
- The only production caller of `purge` is the `purge` entry of `db_dispatch` in `cmd_session.py` (`rg "\.purge\(" scripts` shows only the dispatcher call and the service call here); tests reach it through `_cmd_session`.
- Compatible overlap: the cmdrev006 Plan adds a stats passthrough to this class in its own procedure; the edits touch different methods and do not contradict each other.
- Rejected on repository evidence in the Plan: letting the validation error propagate out of `purge`, because the job is already registered and approval already asked, so it would end `FAILED`.
- After the change `CommandValidationError` may no longer be referenced in this module (it is raised by `parse_int_arg`); remove the import only if `ruff` reports it unused.

## Design decisions
- Add `parse_purge_args(self, rest: str) -> tuple[int | None, int | None]` that runs the two existing `parse_int_arg` calls (usage `/session purge …`; `minimum=1` and `minimum=0`) and lets `CommandValidationError` propagate.
- `purge(self, max_sessions: int | None, max_age_days: int | None, *, stop: threading.Event | None = None) -> DbPurgeResult` calls the service with the same `current_session_id` and `stop` as before.

## Alternatives considered
- A `DbPurgeResult` "not run" marker was rejected as unnecessary once the zero-result path no longer exists (Plan UNK-01).

## Implementation
### Target file
`scripts/agent/commands/db_session_ops.py`

### Procedure
1. Add `parse_purge_args` (new) above `purge`, moving `parse_command_args(rest.split())` and the two `parse_int_arg` calls into it unchanged, without the `try` and `except`.
2. Change `purge` to take `max_sessions` and `max_age_days`, delete the parsing, the `except CommandValidationError` branch and the `self._out.write_validation_error` call, and return `self._service_for_call().purge(max_sessions, max_age_days, current_session_id=self._ctx.session.session_id, stop=stop)`.
3. Update the docstrings: `parse_purge_args` (new) states it raises `CommandValidationError` for an invalid option; `purge` states it receives parsed values.
4. Run `ruff check` and delete the `CommandValidationError` import only if it reports it unused.

### Method
- Keep the option names `max-sessions` and `max-age-days` and the usage string exactly as they are, so the user-visible rejection text stays `[usage] /session purge …`.

### Details
- Do not change `_service_for_call`, the service constructor, or any other method.

## Compatibility considerations
- `purge`'s parameters change from `rest: str` to parsed values; its only production caller is updated by the row-2 document, and the tests call it through `_cmd_session`. Valid-path behavior (same service arguments, same job states, same cancellation) is unchanged.

## Security considerations
N/A: validation is unchanged in rules and now runs earlier; no new input source.

## Rollback considerations
N/A: revert the commit together with the dispatcher change.

## Validation plan
- `uv run pytest tests/agent/commands/test_agent_cmd_session.py tests/agent/commands/test_command_blocking_offload.py -q`
- `uv run ruff check scripts/agent/commands/db_session_ops.py` and `uv run mypy scripts/agent/commands/db_session_ops.py`
- `uv run lint-imports`

## Completion criteria
- `purge` no longer catches `CommandValidationError` and never returns a zero result for invalid arguments.
- `parse_purge_args` (new) raises for a non-numeric, bare-flag, or out-of-range value and returns the parsed pair otherwise.

## Out of Scope
- The maintenance-job framework, the `DbPurgeResult` shape, other maintenance commands' argument handling.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `parse_purge_args` (new) and reduce `purge` to the service call | Completed | 20261221-183000 | 20261221-183518 | Changed: scripts/agent/commands/db_session_ops.py; CommandValidationError import removed because ruff reported it unused after the branch deletion; landed with document 02 in one change set |
| 2 | Tests are updated by the row-3 document (`test_agent_cmd_session.py`) | Completed | 20261221-183000 | 20261221-183518 | Executed through document 03 (three invalid-argument tests strengthened) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261221-183000 | 20261221-183518 | Gates Pass (ruff, mypy, lint-imports); targeted files 88 passed; batch-end full suite 20302 passed / 1 skipped, diff coverage 100% |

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
- **Requirement ID**: `REQ-003` (one parse step; no swallowed-error branch), `REQ-004` (valid purge behavior unchanged)
- **Source issue**: issues/20261221-031935_cmdrev001_purge-phantom-completion.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-095139_cmdrev001_purge-phantom-completion.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-103043
- **Related target files**: `scripts/agent/commands/db_session_ops.py`
