## Goal
Implement REQ-001 of the Plan for this file.

## Scope
**Release unit**: N/A: not part of a release unit
- The target file and its companions only.

## Assumptions
- The Plan's Design holds.

## Design decisions
- Follow the Plan's Design section.

## Alternatives considered
N/A: the Plan's Design records the choice.

## Implementation
### Target file
`tools/check_test_taxonomy.py`

### Procedure
Add a changed-path option: scan only the named existing test modules, and everything when the project file, the checker, or its baseline is named.

### Method
Edit in place, smallest change.

### Details
See the Plan's Requirements and Acceptance Criteria for REQ-001.

### Companion test files
- `tests/tools/test_check_test_taxonomy.py`
  - Procedure: Add scoped cases.
  - Validation: Run the file.

## Compatibility considerations
N/A: no public interface or persisted data changes.

## Security considerations
N/A: no trust boundary changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/tools/test_check_test_taxonomy.py -q`

## Completion criteria
- The validation command passes and the Plan's criteria for REQ-001 hold.

## Out of Scope
- The Plan's Out-of-Scope items.

- Files other than the target and its companions.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-191613 | 20261223-191613 | Verified: tests/tools 3853 passed, drift and gates pass; wall 14.6 s to 9.5 s. Also edited tools/_workitem_archived_check.py (not a Plan row, recorded in the Plan). |
| 2 | Add or update tests per Validation plan | Completed | 20261223-191613 | 20261223-191613 | Verified: tests/tools 3853 passed, drift and gates pass; wall 14.6 s to 9.5 s. Also edited tools/_workitem_archived_check.py (not a Plan row, recorded in the Plan). |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-191613 | 20261223-191613 | Verified: tests/tools 3853 passed, drift and gates pass; wall 14.6 s to 9.5 s. Also edited tools/_workitem_archived_check.py (not a Plan row, recorded in the Plan). |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261223-191613 | 20261223-191613 | Verified: tests/tools 3853 passed, drift and gates pass; wall 14.6 s to 9.5 s. Also edited tools/_workitem_archived_check.py (not a Plan row, recorded in the Plan). |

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
- **Source issue**: issues/20261223-174405_wfeff006_changed-file-gate-modes.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-183015_wfeff006_changed-file-gate-modes.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-185616
- **Related target files**: `tools/check_test_taxonomy.py`, `tests/tools/test_check_test_taxonomy.py`
