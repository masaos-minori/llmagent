## Goal

Dispatch the `retention` action to the service run method, so the command layer holds no policy decision (REQ-012; AC-07).

## Scope
**Release unit**: run path

## Assumptions

- The handler takes no parsed arguments: the retention values come from `self._ctx.cfg.memory`. Step 3b correction: the handler does not read `cfg.memory` today — `_service_for_call` builds the service from `cfg.db` and `cfg.maintenance` only (`scripts/agent/commands/db_session_ops.py:36-42`) — so this row is the first place the Memory section reaches this handler, and there is nothing to validate here.
- The handler returns the typed result and emits no line, as the module docstring states (`scripts/agent/commands/db_session_ops.py:2-7`, REQ-004); the caller reports the job id and the terminal state.

## Design decisions

- A one-line handler mirroring `purge`'s service call (`scripts/agent/commands/db_session_ops.py:58-80`, the call itself at `:75-80`) minus the argument parsing, because no `ArgSpec` exists for this subcommand (Plan row 13).
- The policy is passed as the typed input the engine expects, built from the config fields; the handler does not compute eligibility.

## Alternatives considered

- Parsing `--batch-size` or `--period` flags here: rejected, those values are validated configuration fields (Plan rows 2, 4, 5), and a per-call override would break the cross-field bound.

## Implementation
### Target file
`scripts/agent/commands/db_session_ops.py`

### Procedure
- Add `retention(self, *, stop: threading.Event | None = None) -> RetentionRunResult` after `purge` (`scripts/agent/commands/db_session_ops.py:58-80`), calling `self._service_for_call().run_retention(policy, stop=stop)`.
- Extend the class docstring operation list (`scripts/agent/commands/db_session_ops.py:28`) with `retention`, since that line enumerates the operations this handler owns.
- Import `RetentionRunResult` from `agent.services.models` in the existing import block (`scripts/agent/commands/db_session_ops.py:18-24`).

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
| 1 | Add the `retention` handler and the import | Completed | — | 20261203-132115 | Plan Phase 3 Step 1 executed. Changed file: scripts/agent/commands/db_session_ops.py (3500 B -> 4310 B). retention(self, *, stop) added after recover, building EpisodicRetentionPolicy from the five cfg.memory fields and calling self._service_for_call().run_retention(policy, stop=stop). The class docstring operation list gained retention. Imports: db.episodic_retention for the policy type placed before the agent block, which is the order ruff isort enforces in this repository, and RetentionRunResult in the existing agent.services.models block. No argument parsing, so no CommandValidationError path. |
| 2 | Run the dispatch and command tests | Completed | — | 20261203-132115 | Depends on Plan rows 10, 15, 23 Step 2 executed: ruff format and check pass, mypy primary scope Success (682 files), lint-imports 9 kept 0 broken, check_module_size OK. Targeted pytest over tests/agent/commands/test_command_blocking_offload.py and tests/agent/commands/test_agent_cmd_session.py = 122 passed across the four modules run together. The handler is not reachable from the command layer until Plan row 15 dispatches the subcommand, and its assertions are Plan row 23 own target file, so this run shows no regression; the run-path release unit gets one full-suite run at the end of its cycle group. |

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
