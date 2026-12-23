## Goal
- Add the restart case where the row belongs to an earlier task of the same session.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `tests/integration/test_replay_directive_across_restart.py`.

## Assumptions
- Turns of one session run one at a time.
- No DDL change to `workflow.sqlite`.

## Design decisions
- Reuse the crashed-child harness.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`tests/integration/test_replay_directive_across_restart.py`
### Procedure
- Add one case that plants rows under an earlier task and reissues from a new task.
### Method
- Real `tasks` rows for both tasks with the same session id.
### Details
- The reissued call carries the original id and, once recorded, the row belongs to the new task.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/integration/test_replay_directive_across_restart.py` passes.

## Completion criteria
- The case passes in a restarted process.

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
- **Requirement ID**: `REQ-001`, `REQ-004`
- **Source issue**: issues/20261223-003110_wfref003_replay-control-turn-scope.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-012555_wfref003_replay-control-turn-scope.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-105816
- **Related target files**: `tests/integration/test_replay_directive_across_restart.py`
