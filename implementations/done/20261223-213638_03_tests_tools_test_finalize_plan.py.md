## Goal
- Cover each check.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `tests/tools/test_finalize_plan.py`.

## Assumptions
- The Plan claims about this file were checked against the current source before writing.

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`tests/tools/test_finalize_plan.py`
### Procedure
- Add passing and failing cases and update the call list.
### Method
- Direct edit of the file.
### Details
- N/A: the Procedure bullets are complete.

## Compatibility considerations
N/A: no public contract or persisted data changes.

## Security considerations
N/A: no trust boundary changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/tools/test_finalize_plan.py -q`

## Completion criteria
- The tests pass.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-213837 | 20261223-213837 | Implemented and validated |
| 2 | Add or update tests per Validation plan | Completed | 20261223-213837 | 20261223-213837 | Implemented and validated |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-213837 | 20261223-213837 | Implemented and validated |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`
- **Source issue**: issues/20261223-192406_wfimp012_finalize-plan-content-checks.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-194704_wfimp012_finalize-plan-content-checks.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-213638
- **Related target files**: `tests/tools/test_finalize_plan.py`
