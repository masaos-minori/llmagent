## Goal
- Modify: replace `elif result.persist_as_assistant` with `else`.

## Scope
**Release unit**: change
- One target file: `scripts/agent/workflow_engine_adapter.py`, with its companion tests.

## Assumptions
- _run_execute_stage checks result.action first (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`scripts/agent/workflow_engine_adapter.py`
### Procedure
- Modify: replace `elif result.persist_as_assistant` with `else`.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: `TurnResult.persist_as_assistant` is removed and a `continue` result is always persisted.

### Companion test files
- `tests/agent/workflow/test_adapter_guards.py`
  - Procedure: Modify: drop the `persist_as_assistant` keyword from the two result constructions.
  - Validation: the file's tests pass, or the file is gone when deleted.

## Compatibility considerations
N/A: see the Plan's Risks section.

## Security considerations
N/A: see the Plan's Risks section.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Targeted tests of the changed module, then the repository validation gates.

## Completion criteria
- `rg persist_as_assistant scripts tests` finds nothing and the final-answer persistence tests pass.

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
- **Source issue**: issues/done/20261223-234527_repl004_remove-unused-turn-fields.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-001132_repl004_remove-unused-turn-fields.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-003426
- **Related target files**: `scripts/agent/workflow_engine_adapter.py`, `tests/agent/workflow/test_adapter_guards.py`
