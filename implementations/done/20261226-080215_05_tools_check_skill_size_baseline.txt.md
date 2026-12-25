## Goal
Keep the size baseline consistent with the shortened workflow file (REQ-001).

## Scope
**Release unit**: phase8-text
- This document changes `tools/check_skill_size_baseline.txt` only.

## Assumptions

- The other Frozen Plans that target `skills/git-commit-and-sync/` change different sections (compatible); the session worktree Plan is implemented after this one.
- The owner must approve the permission change in `AGENTS.md` before implementation starts.
- Rebase merging is allowed by the repository (Needs confirmation; the route stops if it is not).

## Design decisions
- The baseline only shrinks.

## Alternatives considered
N/A: decided in the Plan.

## Implementation
### Target file
`tools/check_skill_size_baseline.txt`
### Procedure
1. Run `wc -c skills/git-commit-and-sync/workflow.md` after the Phase 8 change.
2. At or below 20480 B: delete the line of `skills/git-commit-and-sync/workflow.md`. Above it: lower the recorded size to the measured value.
### Method
Single-line edit.
### Details
- Change no other line, except the comment block that describes only the deleted row.

## Compatibility considerations
N/A: instruction text only.

## Security considerations
N/A: no new secret handling in this file.

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run python tools/check_skill_size.py`
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- `uv run python tools/check_skill_size.py` reports no violation and no stale entry.

## Out of Scope

- CI job contents and repository settings.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the change in Implementation | Completed | — | — |  |
| 2 | Run the validation plan | Completed | — | — |  |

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
- **Source issue**: issues/20261226-074449_cigate001_require-ci-before-master.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-075324_cigate001_require-ci-before-master.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-080215
- **Related target files**: `tools/check_skill_size_baseline.txt`
