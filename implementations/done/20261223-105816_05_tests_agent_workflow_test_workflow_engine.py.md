## Goal
- Cover the cross-task and cross-session cases.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `tests/agent/workflow/test_workflow_engine.py`.

## Assumptions
- Turns of one session run one at a time.
- No DDL change to `workflow.sqlite`.

## Design decisions
- Real store on a temporary database.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`tests/agent/workflow/test_workflow_engine.py`
### Procedure
- Add cases to `TestBuildTurnControlMessage`.
### Method
- Write before the source change and confirm they fail.
### Details
- Earlier completed task of the same session: row younger than the timeout is classified; directive carries the current task id.
- Other session and empty session id: not reported. Non-terminal other task: keeps the timeout. Dispatched row: unreplayable only.
- Recording an existing key from a later task moves the row.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/agent/workflow/test_workflow_engine.py` passes.

## Completion criteria
- The new cross-task cases fail before and pass after the change.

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`, `REQ-006`
- **Source issue**: issues/20261223-003110_wfref003_replay-control-turn-scope.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-012555_wfref003_replay-control-turn-scope.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-105816
- **Related target files**: `tests/agent/workflow/test_workflow_engine.py`
