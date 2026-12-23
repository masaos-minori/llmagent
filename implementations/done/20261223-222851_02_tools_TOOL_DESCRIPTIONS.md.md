## Goal
- Record the retirement.

## Scope
**Release unit**: retire
- One file: `tools/TOOL_DESCRIPTIONS.md`.

## Assumptions
- The Plan claims about this file were checked against the current source before writing.

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`
### Procedure
- Remove the Index row and reword the decision row without backticking the deleted name.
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
- AC-2 holds.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-232504 | 20261223-232504 |  |
| 2 | Run the documentation checkers (`uv run python tools/run_validation_gates.py`) | Completed | 20261223-232504 | 20261223-232504 |  |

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
- **Source issue**: issues/20261223-213948_toolret002_retire-status-row-repair.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-215956_toolret002_retire-status-row-repair.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-222851
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
