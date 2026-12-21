## Goal
- Validate the `/session purge` arguments in the dispatcher before `_run_maintenance_job` registers a job, so an invalid form registers no job and shows no approval prompt (REQ-001), keeps the `[usage] /session purge …` rejection (REQ-002), and leaves valid purge behavior unchanged (REQ-004).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: a new coroutine `_session_purge` (new) in `scripts/agent/commands/cmd_session.py` and the `purge` entry of `db_dispatch`.
- Plan: `plans/20261221-095139_cmdrev001_purge-phantom-completion.md`, row 2.

## Assumptions
- Order: implement after the `db_session_ops.py` document (`implementations/20261221-103043_01_scripts_agent_commands_db_session_ops.py.md`), which adds `parse_purge_args` and changes `purge`'s parameters.
- Compatible overlaps (the cmdrev004 and cmdrev006 Plans also target this file): cmdrev004 deletes one assert in `_session_list`; cmdrev006 replaces the construction in `_db_session_stats` and its import. This document edits the `purge` dispatch entry and adds one method. The edits are in different regions; re-read the file before editing since earlier edits shift line numbers.
- `CommandValidationError` and `DbSessionOps` are already imported in this module (the in-file precedent is `_session_list`, which catches the error and calls `self._out.write_validation_error("/session list [n]")`).
- `rest` is a local of `_cmd_session` shared with `checkpoint` and `recover`, so the new coroutine receives it as a parameter.

## Design decisions
- Shape: `_session_purge(self, rest: str) -> None` calls `self._db_session_ops.parse_purge_args(rest)`; on `CommandValidationError` it writes `self._out.write_validation_error("/session purge …")` and returns; otherwise `await self._run_maintenance_job("purge", StoreTarget.SESSION, lambda stop: self._db_session_ops.purge(max_sessions, max_age_days, stop=stop))`.
- The `db_dispatch["purge"]` entry becomes `lambda: self._session_purge(rest)`.

## Alternatives considered
- Propagating the error to the command registry's error emitter was rejected: the job is already registered and approval already asked, so it would end `FAILED` with a job record.

## Implementation
### Target file
`scripts/agent/commands/cmd_session.py`

### Procedure
1. Add `_session_purge` (new) next to `_run_maintenance_job` with the behavior above and a docstring saying it validates before a job exists.
2. Replace the `"purge": lambda: self._run_maintenance_job(...)` entry of `db_dispatch` with `"purge": lambda: self._session_purge(rest)`.

### Method
- Use the exact usage text `"/session purge …"` that `parse_int_arg` and the old branch used, so the printed `[usage]` line is identical.

### Details
- Do not change `_run_maintenance_job`, the other dispatch entries, or the approval flow.

## Compatibility considerations
- User-visible output for invalid input is unchanged (`[usage] /session purge …`) but no job line or approval prompt appears; valid input behaves as before.

## Security considerations
N/A: the same validation rules, now applied before registration.

## Rollback considerations
N/A: revert the commit together with the `db_session_ops.py` change.

## Validation plan
- `uv run pytest tests/agent/commands/test_agent_cmd_session.py tests/agent/commands/test_command_blocking_offload.py -q`
- `uv run ruff check scripts/agent/commands/cmd_session.py` and `uv run mypy scripts/agent/commands/cmd_session.py`
- `uv run lint-imports`

## Completion criteria
- `/session purge` with an invalid argument registers no job, asks no approval, and prints `[usage] /session purge …`.
- `/session purge` with valid arguments still runs through `_run_maintenance_job` with the same service arguments.

## Out of Scope
- The job registry internals and other maintenance commands.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `_session_purge` (new) and point the `purge` dispatch entry at it | Completed | 20261221-183000 | 20261221-183518 | Changed: scripts/agent/commands/cmd_session.py; _session_purge added after _run_maintenance_job, purge dispatch entry replaced; executed after document 01 |
| 2 | Tests are updated by the row-3 document (`test_agent_cmd_session.py`) | Completed | 20261221-183000 | 20261221-183518 | Executed through document 03 |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261221-183000 | 20261221-183518 | Gates Pass; 88 passed; batch-end full suite 20302 passed / 1 skipped, diff coverage 100% |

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
- **Requirement ID**: `REQ-001` (validate before registration), `REQ-002` (the usage rejection is unchanged), `REQ-004` (valid purge behavior unchanged)
- **Source issue**: issues/20261221-031935_cmdrev001_purge-phantom-completion.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-095139_cmdrev001_purge-phantom-completion.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-103043
- **Related target files**: `scripts/agent/commands/cmd_session.py`
