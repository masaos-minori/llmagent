## Goal

Dispatch the `retention` action to the service run method, so the command layer holds no policy decision (REQ-012; AC-07).

## Scope
**Release unit**: run path

## Assumptions

- The handler takes no parsed arguments: the retention values come from `self._ctx.cfg.memory`, the same config the handler already uses through the service (`scripts/agent/commands/db_session_ops.py:35-41`), so there is nothing to validate here.
- The handler returns the typed result and emits no line, as the module docstring states (`scripts/agent/commands/db_session_ops.py:2-7`, REQ-004); the caller reports the job id and the terminal state.

## Design decisions

- A one-line handler mirroring `purge` (`scripts/agent/commands/db_session_ops.py:68-79`) minus the argument parsing, because no `ArgSpec` exists for this subcommand (Plan row 13).
- The policy is passed as the typed input the engine expects, built from the config fields; the handler does not compute eligibility.

## Alternatives considered

- Parsing `--batch-size` or `--period` flags here: rejected, those values are validated configuration fields (Plan rows 2, 4, 5), and a per-call override would break the cross-field bound.

## Implementation
### Target file
`scripts/agent/commands/db_session_ops.py`

### Procedure
- Add `retention(self, *, stop: threading.Event | None = None) -> RetentionRunResult` after `purge` (`scripts/agent/commands/db_session_ops.py:68-79`), calling `self._service_for_call().run_retention(policy, stop=stop)`.
- Extend the class docstring operation list (`scripts/agent/commands/db_session_ops.py:26`) with `retention`, since that line enumerates the operations this handler owns.
- Import `RetentionRunResult` from `agent.services.models` in the existing import block (`scripts/agent/commands/db_session_ops.py:19-26`).

### Method

- No `parse_command_args` call and no `CommandValidationError` path, because there are no arguments; the handler is a pass-through plus the policy mapping.

### Details

- The policy mapping reads the five config fields from `self._ctx.cfg.memory`; the engine's input type lives in `db/`, so this file constructs it from plain values rather than passing the dataclass itself (the import contract keeps `db` out of `agent`).
- The failure path stays in the engine and service: an engine failure is reported on the result, so the handler does not catch exceptions.

## Compatibility considerations

- The handler is additive; the existing operations and their usage strings are unchanged.

## Security considerations

N/A: dispatch only; approval is decided by the operation profile (Plan row 11) before the run.

## Rollback considerations

N/A: revert the commit.

## Validation plan

| Check | Command | Expected outcome |
|---|---|---|
| Off-loop dispatch | `uv run pytest tests/agent/commands/test_command_blocking_offload.py` | Pass |
| Command dispatch and run record | `uv run pytest tests/agent/commands/test_agent_cmd_session.py` | Pass after Plan row 23 adds the case |
| Toolchain gates | ruff, mypy, targeted pytest, pre-commit (`rules/toolchain.md`) | Pass |
| Module size | `uv run python tools/check_module_size.py` | Stays under the 24576 B gate |

## Completion criteria

`/session retention` reaches the service through this handler with the configured values, and the handler returns the typed result without printing anything.

## Out of Scope

- The job registration and outcome rendering (Plan row 15) and the service method itself (Plan row 10).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the `retention` handler and the import | Pending | — | — | Plan Phase 3 |
| 2 | Run the dispatch and command tests | Pending | — | — | Depends on Plan rows 10, 15, 23 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | N/A: no Unknown or Risk issue file is filed for this row | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-012` (dispatch of the `retention` action)
- **Source issue**: `issues/done/20261127-085933_amem005_episodic-retention-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-235450_amem005_episodic-retention-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-102752
- **Related target files**: `scripts/agent/commands/db_session_ops.py`
