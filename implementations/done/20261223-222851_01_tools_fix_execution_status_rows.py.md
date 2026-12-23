## Goal
- Delete the one-shot repair tool.

## Scope
**Release unit**: retire
- One file: `tools/fix_execution_status_rows.py`.

## Assumptions
- The Plan claims about this file were checked against the current source before writing.

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`tools/fix_execution_status_rows.py`
### Procedure
- `git rm` the file.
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
- `uv run python tools/check_tool_descriptions_sync.py`

## Completion criteria
- AC-1 holds.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-232504 | 20261223-232504 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261223-232504 | 20261223-232504 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-232504 | 20261223-232504 |  |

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
- **Source issue**: issues/20261223-213948_toolret002_retire-status-row-repair.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-215956_toolret002_retire-status-row-repair.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-222851
- **Related target files**: `tools/fix_execution_status_rows.py`
