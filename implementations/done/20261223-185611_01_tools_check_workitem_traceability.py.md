## Goal
Implement REQ-001, REQ-002, REQ-003 of the Plan for this file.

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
`tools/check_workitem_traceability.py`

### Procedure
When file arguments are given, have `main` load only the named work-item documents, plus both plan directories for an active Issue and both procedure directories for an active Plan, keeping the current order. Leave `collect_findings` unchanged.

### Method
Edit in place, smallest change.

### Details
See the Plan's Requirements and Acceptance Criteria for REQ-001, REQ-002, REQ-003.

### Companion test files
- `tests/tools/test_check_workitem_traceability.py`
  - Procedure: Add scoped-versus-full equality cases and a test of which documents are read.
  - Validation: Run the file.

## Compatibility considerations
N/A: no public interface or persisted data changes.

## Security considerations
N/A: no trust boundary changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/tools/test_check_workitem_traceability.py -q`

## Completion criteria
- The validation command passes and the Plan's criteria for REQ-001, REQ-002, REQ-003 hold.

## Out of Scope
- The Plan's Out-of-Scope items.

- Files other than the target and its companions.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-190306 | 20261223-190306 | Verified: 60 tests passed; --file on a procedure 0.8 s (was 7.3 s); output identical to the previous revision for 6 documents; gates pass. Trimmed docstring history to stay under the module size limit. |
| 2 | Add or update tests per Validation plan | Completed | 20261223-190306 | 20261223-190306 | Verified: 60 tests passed; --file on a procedure 0.8 s (was 7.3 s); output identical to the previous revision for 6 documents; gates pass. Trimmed docstring history to stay under the module size limit. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-190306 | 20261223-190306 | Verified: 60 tests passed; --file on a procedure 0.8 s (was 7.3 s); output identical to the previous revision for 6 documents; gates pass. Trimmed docstring history to stay under the module size limit. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261223-190306 | 20261223-190306 | Verified: 60 tests passed; --file on a procedure 0.8 s (was 7.3 s); output identical to the previous revision for 6 documents; gates pass. Trimmed docstring history to stay under the module size limit. |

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
- **Requirement ID**: REQ-001, REQ-002, REQ-003
- **Source issue**: issues/20261223-174400_wfeff001_traceability-file-scope.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-182646_wfeff001_traceability-file-scope.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-185611
- **Related target files**: `tools/check_workitem_traceability.py`, `tests/tools/test_check_workitem_traceability.py`
