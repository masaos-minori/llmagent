## Goal
- Define the `Security-Fix:` trailer.

## Scope
**Release unit**: N/A: not part of a release unit
- In: `skills/git-commit-and-sync/workflow-edge.md`. Out: every other file.

## Assumptions
- Requirements: REQ-005.

- Plan claims were checked against the repository on 2026-12-26; corrections are recorded in the Plan.
- Overlapping Frozen Plans change different sections of the shared files (compatible); the Plan order is the fix order.

## Design decisions
- One line in the commit trailer block, for a commit that fixes a security defect.

## Alternatives considered
N/A: the Plan fixes the approach.

## Implementation
### Target file
`skills/git-commit-and-sync/workflow-edge.md`
### Procedure
- Add a section for the trailer.
### Method
- Edit in place, following the surrounding style.
### Details
- One line in the commit trailer block, for a commit that fixes a security defect.

## Compatibility considerations
N/A: existing Plans and callers stay valid.

## Security considerations
N/A: repository tooling and instructions only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/run_validation_gates.py; uv run python tools/check_skill_size.py`

## Completion criteria
- Define the `Security-Fix:` trailer.

## Out of Scope
- Behavior not named by REQ-005.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261226-124427 | 20261226-124427 | Implemented and verified by the gates and tests of this cycle |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261226-124427 | 20261226-124427 | Implemented and verified by the gates and tests of this cycle |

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
- **Requirement ID**: REQ-005
- **Source issue**: issues/20261226-074452_planclose001_close-status-and-deploy.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-075402_planclose001_close-status-and-deploy.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-123710
- **Related target files**: `skills/git-commit-and-sync/workflow-edge.md`
