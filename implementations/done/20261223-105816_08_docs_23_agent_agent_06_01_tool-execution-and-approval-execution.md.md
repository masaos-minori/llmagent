## Goal
- Align the page with the session scope and retirement.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `docs/23_agent/agent_06_01_tool-execution-and-approval-execution.md`.

## Assumptions
- Turns of one session run one at a time.
- No DDL change to `workflow.sqlite`.

## Design decisions
- Edit only the affected paragraphs.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`docs/23_agent/agent_06_01_tool-execution-and-approval-execution.md`
### Procedure
- Edit the paragraph.
### Method
- English prose.
### Details
- State that stale rows and recovery cover the session's tasks, that rows of ended tasks are classified at once, and that offered rows are retired to `reconciliation_required` after a completed turn.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run python tools/run_validation_gates.py` passes.

## Completion criteria
- No sentence says the rows are read per task.

## Out of Scope
- MCP dedup store behavior; tool execution; DDL changes; task resumption.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — |  |
| 2 | Run the documentation checkers (`uv run python tools/run_validation_gates.py`) | Completed | — | — |  |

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
- **Requirement ID**: `REQ-007`
- **Source issue**: issues/20261223-003110_wfref003_replay-control-turn-scope.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-012555_wfref003_replay-control-turn-scope.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-105816
- **Related target files**: `docs/23_agent/agent_06_01_tool-execution-and-approval-execution.md`
