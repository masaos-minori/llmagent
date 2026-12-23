## Goal
- Cover retirement on a completed turn and none on a halted turn.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `tests/agent/workflow/test_adapter_guards.py`.

## Assumptions
- Turns of one session run one at a time.
- No DDL change to `workflow.sqlite`.

## Design decisions
- Drive the real adapter over a mocked store.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`tests/agent/workflow/test_adapter_guards.py`
### Procedure
- Add two cases.
### Method
- Assert the store calls.
### Details
- Completed turn calls `retire_replay_directives` with the offered ids; halted turn does not call it; a failing retirement does not fail the turn.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/agent/workflow/test_adapter_guards.py` passes.

## Completion criteria
- Both outcomes are asserted.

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
- **Related target files**: `tests/agent/workflow/test_adapter_guards.py`
