## Goal
- REQ-001: skip an unmatched explicit file.

## Scope
**Release unit**: N/A: not part of a release unit

- The one target file below.

## Assumptions
- The Plan's assumptions apply.

## Design decisions
- Same place and counting as the exclusion check.

## Alternatives considered
N/A: see the Plan Design section.

## Implementation
### Target file
`scripts/mcp_servers/mdq/index_decision.py`
### Procedure
1. After the exclusion check, reject a file `is_included` does not accept.
### Method
Log a warning and count the path as skipped.
### Details
Apply to files only; a directory keeps its scan.

## Compatibility considerations
N/A: no contract, persistence, or security boundary is widened.

## Security considerations
N/A: no contract, persistence, or security boundary is widened.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/mdq` passes.

## Completion criteria
- Neither tool indexes an unmatched explicit file.

## Out of Scope
- Everything outside the target file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261226-075218 | 20261226-075218 | implemented; affected tests and gates pass |
| 2 | Add or update tests per Validation plan | Completed | 20261226-075218 | 20261226-075218 | implemented; affected tests and gates pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261226-075218 | 20261226-075218 | implemented; affected tests and gates pass |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261226-075218 | 20261226-075218 | implemented; affected tests and gates pass |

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
- **Requirement ID**: REQ-001
- **Source issue**: issues/20261226-074111_mdqincl001_stop-refresh-index-deleting.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-074255_mdqincl001_stop-refresh-index-deleting.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-074640
- **Related target files**: `scripts/mcp_servers/mdq/index_decision.py`
