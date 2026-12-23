## Goal
Implement REQ-002 of the Plan for this file.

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
`skills/python-test-and-fix/workflow.md`

### Procedure
Replace the verbose flag in the flaky and replay commands.

### Method
Edit in place, smallest change.

### Details
See the Plan's Requirements and Acceptance Criteria for REQ-002.

## Compatibility considerations
N/A: no public interface or persisted data changes.

## Security considerations
N/A: no trust boundary changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- The validation command passes and the Plan's criteria for REQ-002 hold.

## Out of Scope
- The Plan's Out-of-Scope items.

- Files other than the target and its companions.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-190713 | 20261223-190713 | Verified: tests/tools 3846 passed with progress-line output; summarize_pytest_failures and compare_test_baseline read a failing run; gates pass. |
| 2 | Add or update tests per Validation plan | Completed | 20261223-190713 | 20261223-190713 | Verified: tests/tools 3846 passed with progress-line output; summarize_pytest_failures and compare_test_baseline read a failing run; gates pass. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-190713 | 20261223-190713 | Verified: tests/tools 3846 passed with progress-line output; summarize_pytest_failures and compare_test_baseline read a failing run; gates pass. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261223-190713 | 20261223-190713 | Verified: tests/tools 3846 passed with progress-line output; summarize_pytest_failures and compare_test_baseline read a failing run; gates pass. |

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
- **Requirement ID**: REQ-002
- **Source issue**: issues/20261223-174402_wfeff003_pytest-addopts-verbose.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-183009_wfeff003_pytest-addopts-verbose.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-185615
- **Related target files**: `skills/python-test-and-fix/workflow.md`
