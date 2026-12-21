## Goal
- Pin the dispatcher-side validation of `/session purge` (REQ-001, REQ-002): for every invalid form no job is registered, no approval is asked, no `job` line is printed, and `[usage]` is printed.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the three existing invalid-argument purge tests in `tests/agent/commands/test_agent_cmd_session.py`.
- Plan: `plans/20261221-095139_cmdrev001_purge-phantom-completion.md`, row 3. The file is named in the `Related Tests` of two code rows, so it is not a companion and has its own document.

## Assumptions
- Order: implement after the `db_session_ops.py` and `cmd_session.py` documents of this Plan (`implementations/20261221-103043_01_scripts_agent_commands_db_session_ops.py.md`, `implementations/20261221-103043_02_scripts_agent_commands_cmd_session.py.md`).
- Compatible overlap: the cmdrev006 procedure changes the two `/session stats` tests of the same file (the patch target of `DbMaintenanceService`); this document edits only the purge tests.
- `_make_cmd(job_registry=...)` accepts a registry, `cmd._confirm_for_job` is an `AsyncMock`, and `_reported_job` finds a job from a printed `  job <id> <state>` line.

## Design decisions
- Spy on `registry.register` with `MagicMock(wraps=registry.register)` on a real `MaintenanceJobRegistry`, so the assertion is "not called" rather than a count of jobs.
- Assert the approval mock was not awaited and the captured output contains `[usage]` and no line starting with `  job `.

## Alternatives considered
N/A: test additions.

## Implementation
### Target file
`tests/agent/commands/test_agent_cmd_session.py`

### Procedure
1. In `test_purge_non_numeric_max_sessions_rejected` and `test_purge_non_numeric_max_age_days_rejected`, build the command with a registry whose `register` is spied, and add the three assertions: `register` not called, `cmd._confirm_for_job.assert_not_called()`, and the output has `[usage]` and no `  job ` line.
2. In `test_purge_bare_flag_or_negative_rejected` (parametrized over the four forms), add `capsys`, the same spy, and the same assertions.
3. Keep the existing `mock_svc.purge.assert_not_called()` assertions.

### Method
- Read the registry from the cmd with `cmd._ctx.services.job_registry` when asserting, as the neighboring tests do.

### Details
- Do not touch the valid-path purge tests or the stats tests.

## Compatibility considerations
N/A: test-only.

## Security considerations
N/A: test-only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/commands/test_agent_cmd_session.py -k purge -q`
- `uv run ruff check tests/agent/commands/test_agent_cmd_session.py`

## Completion criteria
- Each invalid-form test asserts no registration, no approval, no job line, and the usage line, and fails on the old dispatcher.

## Out of Scope
- Valid-path purge tests, cancellation tests, and the other maintenance commands.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Strengthen the invalid-form purge tests | Completed | 20261221-183000 | 20261221-183518 | Changed: tests/agent/commands/test_agent_cmd_session.py; red-first verified against the pre-change dispatcher (6 failed with the new assertions), green after documents 01/02 landed (11 purge tests passed) |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261221-183000 | 20261221-183518 | Gates Pass; 88 passed; batch-end full suite 20302 passed / 1 skipped, diff coverage 100% |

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
- **Requirement ID**: `REQ-001` (no registration for an invalid form), `REQ-002` (the usage rejection)
- **Source issue**: issues/20261221-031935_cmdrev001_purge-phantom-completion.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-095139_cmdrev001_purge-phantom-completion.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-103043
- **Related target files**: `tests/agent/commands/test_agent_cmd_session.py`
