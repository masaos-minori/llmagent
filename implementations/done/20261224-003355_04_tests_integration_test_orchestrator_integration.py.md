## Goal
- Modify: delete the two `allowed_tools` override tests.

## Scope
**Release unit**: change
- One target file: `tests/integration/test_orchestrator_integration.py`.

## Assumptions
- test_handle_turn_allowed_tools_override_applied and the restore test (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`tests/integration/test_orchestrator_integration.py`
### Procedure
- Modify: delete the two `allowed_tools` override tests.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: Neither `Orchestrator` nor `WorkflowEngineAdapter` accepts or applies an `allowed_tools` override.

## Compatibility considerations
N/A: see the Plan's Risks section.

## Security considerations
N/A: see the Plan's Risks section.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Targeted tests of the changed module, then the repository validation gates.

## Completion criteria
- `rg -e '_tool_override' -e '_allowed_tools' scripts tests` finds no override reference.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261224-011055 | 20261224-011055 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261224-011055 | 20261224-011055 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261224-011055 | 20261224-011055 |  |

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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/done/20261223-234525_repl002_remove-turn-tool-override.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-001119_repl002_remove-turn-tool-override.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-003355
- **Related target files**: `tests/integration/test_orchestrator_integration.py`
