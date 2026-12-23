## Goal
- Match the workflow.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `skills/plan-to-implementation-procedure/quickref.md`.

## Assumptions
- The Plan claims about this file were checked against the current source before writing.

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`skills/plan-to-implementation-procedure/quickref.md`
### Procedure
- Move the two commands to item 3b.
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
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- Item 3a no longer runs them.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-213037 | 20261223-213037 | Implemented and validated |
| 2 | Run the documentation checkers (`uv run python tools/run_validation_gates.py`) | Completed | 20261223-213037 | 20261223-213037 | Implemented and validated |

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
- **Requirement ID**: `REQ-001`, `REQ-002`
- **Source issue**: issues/20261223-192400_wfimp006_repeated-procedure-checks.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-194626_wfimp006_repeated-procedure-checks.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-213024
- **Related target files**: `skills/plan-to-implementation-procedure/quickref.md`
