## Goal
- State that `direct` is the default and every Plan records its task path.

## Scope
**Release unit**: N/A: not part of a release unit
- In: `skills/issue-to-plan/SKILL.md`. Out: every other file.

## Assumptions
- Requirements: REQ-003.

- Plan claims were checked against the repository on 2026-12-26; corrections are recorded in the Plan.
- Overlapping Frozen Plans change different sections of the shared files (compatible); the Plan order is the fix order.

## Design decisions
- Keep the pointer to the edge section.

## Alternatives considered
N/A: the Plan fixes the approach.

## Implementation
### Target file
`skills/issue-to-plan/SKILL.md`
### Procedure
- Replace the routing sentence under `### [Path A] Small Task`.
### Method
- Edit in place, following the surrounding style.
### Details
- Keep the pointer to the edge section.

## Compatibility considerations
N/A: existing Plans and callers stay valid.

## Security considerations
N/A: repository tooling and instructions only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/run_validation_gates.py; uv run python tools/check_skill_size.py`

## Completion criteria
- State that `direct` is the default and every Plan records its task path.

## Out of Scope
- Behavior not named by REQ-003.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261226-124405 | 20261226-124405 | Implemented and verified by the gates and tests of this cycle |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261226-124405 | 20261226-124405 | Implemented and verified by the gates and tests of this cycle |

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
- **Source issue**: issues/20261226-074451_artsize001_widen-direct-route.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-075401_artsize001_widen-direct-route.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-123702
- **Related target files**: `skills/issue-to-plan/SKILL.md`
