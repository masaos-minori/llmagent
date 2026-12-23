## Goal
Implement REQ-004 of the Plan for this file.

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
`skills/plan-to-implementation-procedure/workflow.md`

### Procedure
Replace the manual Release unit bullet with the automatic rule and state which new-name bookkeeping is automatic.

### Method
Edit in place, smallest change.

### Details
See the Plan's Requirements and Acceptance Criteria for REQ-004.

## Compatibility considerations
N/A: no public interface or persisted data changes.

## Security considerations
N/A: no trust boundary changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- The validation command passes and the Plan's criteria for REQ-004 hold.

## Out of Scope
- The Plan's Out-of-Scope items.

- Files other than the target and its companions.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-190505 | 20261223-190505 | Verified: 111 tests passed, gates pass, workflow.md within its ceiling. |
| 2 | Add or update tests per Validation plan | Completed | 20261223-190505 | 20261223-190505 | Verified: 111 tests passed, gates pass, workflow.md within its ceiling. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-190505 | 20261223-190505 | Verified: 111 tests passed, gates pass, workflow.md within its ceiling. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261223-190505 | 20261223-190505 | Verified: 111 tests passed, gates pass, workflow.md within its ceiling. |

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
- **Requirement ID**: REQ-004
- **Source issue**: issues/20261223-174404_wfeff005_procedure-bookkeeping-auto.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-183002_wfeff005_procedure-bookkeeping-auto.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-185614
- **Related target files**: `skills/plan-to-implementation-procedure/workflow.md`
