## Goal
- Modify: add the status cases.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `tests/tools/test_manage_workitem_stage.py`.

## Assumptions
- close tests (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`tests/tools/test_manage_workitem_stage.py`
### Procedure
- Modify: add the status cases.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: `close-implementation` refuses a `Pending`, `In Progress`, or `Blocked` row unless forced with a reason.
- Design (from the Plan): `close-implementation` refuses `In Progress` and `Blocked` rows as well as `Pending`, with the existing `--force --reason` override. Plan archives are not gated: a procedure-route Plan is archived when its procedures are created, and its rows are completed later. Existing archived rows are historical and are not rewritten; `detect-unexecuted-archive --days N` already reads `implementations/done`.

## Compatibility considerations
N/A: see the Plan's Risks section.

## Security considerations
N/A: see the Plan's Risks section.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Targeted tests of the changed module, then the repository validation gates.

## Completion criteria
- Tests cover each status and the forced path.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261224-125951 | 20261224-125951 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261224-125951 | 20261224-125951 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261224-125951 | 20261224-125951 |  |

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
- **Source issue**: issues/20261224-115034_archsteps001_reconcile-archived-open-steps.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-120316_archsteps001_reconcile-archived-open-steps.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-121713
- **Related target files**: `tests/tools/test_manage_workitem_stage.py`
