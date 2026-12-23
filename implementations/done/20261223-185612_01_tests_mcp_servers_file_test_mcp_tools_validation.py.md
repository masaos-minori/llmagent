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
`tests/mcp_servers/file/test_mcp_tools_validation.py`

### Procedure
Pass the process to `_wait_for_health`, stop waiting when it has exited, and put its last stderr line in the skip message of `mcp_server`. Add one test for the early return.

### Method
Edit in place, smallest change.

### Details
See the Plan's Requirements and Acceptance Criteria for REQ-001, REQ-002, REQ-003.

## Compatibility considerations
N/A: no public interface or persisted data changes.

## Security considerations
N/A: no trust boundary changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/file/test_mcp_tools_validation.py -q -rs --durations=10`

## Completion criteria
- The validation command passes and the Plan's criteria for REQ-001, REQ-002, REQ-003 hold.

## Out of Scope
- The Plan's Out-of-Scope items.

- Files other than the target and its companions.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-190340 | 20261223-190340 | Verified: 4 passed, 4 skipped in 6.26 s (was 63.67 s); skip messages name the cause; gates pass. |
| 2 | Add or update tests per Validation plan | Completed | 20261223-190340 | 20261223-190340 | Verified: 4 passed, 4 skipped in 6.26 s (was 63.67 s); skip messages name the cause; gates pass. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-190340 | 20261223-190340 | Verified: 4 passed, 4 skipped in 6.26 s (was 63.67 s); skip messages name the cause; gates pass. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261223-190340 | 20261223-190340 | Verified: 4 passed, 4 skipped in 6.26 s (was 63.67 s); skip messages name the cause; gates pass. |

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
- **Source issue**: issues/20261223-174401_wfeff002_mcp-tools-fixture-skip.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-182949_wfeff002_mcp-tools-fixture-skip.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-185612
- **Related target files**: `tests/mcp_servers/file/test_mcp_tools_validation.py`
