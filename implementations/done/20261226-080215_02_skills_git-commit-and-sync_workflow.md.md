## Goal
Point Phase 8 at the pull request route (REQ-001, REQ-002: no direct push, gated merge).

## Scope
**Release unit**: phase8-text
- This document changes `skills/git-commit-and-sync/workflow.md` only.

## Assumptions

- The other Frozen Plans that target `skills/git-commit-and-sync/` change different sections (compatible); the session worktree Plan is implemented after this one.
- The owner must approve the permission change in `AGENTS.md` before implementation starts.
- Rebase merging is allowed by the repository (Needs confirmation; the route stops if it is not).

## Design decisions
- Stop conditions stay in the main file; commands move out.

## Alternatives considered
N/A: decided in the Plan.

## Implementation
### Target file
`skills/git-commit-and-sync/workflow.md`
### Procedure
1. In `## Phase 8: Push`, keep the first paragraph and the "MUST NOT proceed to `git push` at all if" list.
2. Delete the `git push` code block, the missing-upstream suggestion, the unresolved-target paragraph, the rejection paragraph, and `### Transient non-fast-forward rejection (no retry)`.
3. Insert the pointer below in their place.
### Method
Replace text; do not add a section.
### Details
- Pointer: read the "Phase 8: pull request route" section of `skills/git-commit-and-sync/workflow-edge.md` and follow it; if no upstream exists, stop and report; a rejected push is reported with its message and is never retried or forced.
- Keep the pointer under 300 B so the file ends below 20480 B.
- In the list, read "push" as the branch push of the route.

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
- Phase 8 holds no push command.
- The four stop conditions of the list remain.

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
- **Requirement ID**: REQ-001, REQ-002
- **Source issue**: issues/20261226-074449_cigate001_require-ci-before-master.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-075324_cigate001_require-ci-before-master.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-080215
- **Related target files**: `skills/git-commit-and-sync/workflow.md`
