## Goal
- Add the facade method that retires offered directive rows under the operation lock.

## Scope
**Release unit**: session-replay
- One file: `scripts/agent/workflow/state_store.py`.

## Assumptions
- Turns of one session run one at a time.
- No DDL change to `workflow.sqlite`.
- Plans wfref006 and wfref007 also touch the terminal-status constant; wfref007 plans the same public name.

## Design decisions
- Thin pass-through like the neighbouring tool-call methods.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`scripts/agent/workflow/state_store.py`
### Procedure
- Add `retire_replay_directives` (new); replace the private terminal tuple with the constant from `models.py`.
### Method
- Hold `_op_lock`.
### Details
- `retire_replay_directives(call_ids: list[str]) -> int` returns the number of rows retired.
- Delete `_TERMINAL_TASK_STATUSES` and its keep-in-sync comment.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/agent/workflow tests/agent/test_mcp_call_recovery.py tests/integration/test_replay_directive_across_restart.py tests/integration/test_call_state_crash_injection_across_processes.py` passes.
- `uv run ruff check scripts/ tests/`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports` report nothing.

## Completion criteria
- The adapter can retire rows through the store.

## Out of Scope
- MCP dedup store behavior; tool execution; DDL changes; task resumption.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — |  |
| 2 | Add or update tests per Validation plan | Completed | — | — |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — |  |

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
- **Requirement ID**: `REQ-005`
- **Source issue**: issues/20261223-003110_wfref003_replay-control-turn-scope.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-012555_wfref003_replay-control-turn-scope.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-105816
- **Related target files**: `scripts/agent/workflow/state_store.py`
