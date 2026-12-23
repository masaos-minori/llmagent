## Goal
- Modify: make the seed helper's owner and lease required and remove the lease-less comment.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `tests/agent/workflow/test_workflow_state_store.py`.

## Assumptions
- _insert_task_and_attempt; TestStaleRecoveryConcurrency comment (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`tests/agent/workflow/test_workflow_state_store.py`
### Procedure
- Modify: make the seed helper's owner and lease required and remove the lease-less comment.
### Method
- Direct edit of the file.
### Details
- `REQ-002`: No lease-less wording remains in the workflow sources or recovery tests.

## Compatibility considerations
N/A: see the Plan's Risks section.

## Security considerations
N/A: see the Plan's Risks section.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Targeted tests of the changed module, then the repository validation gates.

## Completion criteria
- `rg -ni -e lease-less -e no-lease scripts/agent/workflow tests/agent/workflow` finds nothing.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261224-015620 | 20261224-015620 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261224-015620 | 20261224-015620 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261224-015620 | 20261224-015620 |  |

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
- **Requirement ID**: `REQ-002`
- **Source issue**: issues/done/20261223-235210_workflow001_remove-leaseless-recovery-branch.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-002403_workflow001_remove-leaseless-recovery-branch.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-004007
- **Related target files**: `tests/agent/workflow/test_workflow_state_store.py`
