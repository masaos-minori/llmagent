## Goal
- Define the verifier procedure.

## Scope
**Release unit**: N/A: not part of a release unit
- In: `skills/code-implementation/workflow-edge.md`. Out: every other file.

## Assumptions
- Requirements: REQ-003.

- Plan claims were checked against the repository on 2026-12-26; corrections are recorded in the Plan.
- Overlapping Frozen Plans change different sections of the shared files (compatible); the Plan order is the fix order.

## Design decisions
- After validation and tests, a separate agent gets the Plan path and the changed files, not the executor's conclusions; fix findings; report `run` or `skipped: {reason}`.

## Alternatives considered
N/A: the Plan fixes the approach.

## Implementation
### Target file
`skills/code-implementation/workflow-edge.md`
### Procedure
- Add the section `Independent verification`.
### Method
- Edit in place, following the surrounding style.
### Details
- After validation and tests, a separate agent gets the Plan path and the changed files, not the executor's conclusions; fix findings; report `run` or `skipped: {reason}`.

## Compatibility considerations
N/A: existing Plans and callers stay valid.

## Security considerations
N/A: repository tooling and instructions only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/run_validation_gates.py; uv run python tools/check_skill_size.py`

## Completion criteria
- Define the verifier procedure.

## Out of Scope
- Behavior not named by REQ-003.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261226-124605 | 20261226-124605 | Implemented and verified by the gates and tests of this cycle |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261226-124605 | 20261226-124605 | Implemented and verified by the gates and tests of this cycle |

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
- **Requirement ID**: REQ-003
- **Source issue**: issues/20261226-074454_verifyind001_independent-check-by-risk.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-075405_verifyind001_independent-check-by-risk.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-123721
- **Related target files**: `skills/code-implementation/workflow-edge.md`
