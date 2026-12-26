## Goal
Except the session's own merged claim branch from the deletion ban (REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit
- This document changes `skills/git-commit-and-sync/SKILL.md` only.

## Assumptions

- Parallel sessions share one clone on one host, so a local branch is visible to each.
- The pull request route is in place; its remote branch name `work/{id}-{short SHA}` does not collide with the local claim `work/{id}`.
- The Plan for close status and deploy changes a different section of `skills/git-commit-and-sync/workflow-edge.md`.
- Removing worktrees and branches left by earlier sessions is not part of this change.

## Design decisions
- A narrow exception that cites the rule; no other deletion is allowed.

## Alternatives considered
N/A: decided in the Plan.

## Implementation
### Target file
`skills/git-commit-and-sync/SKILL.md`
### Procedure
1. In `## When not to use`, extend the bullet `branch deletion or untracked file cleanup`.
2. Replace the sentence starting "When another session has uncommitted changes in the main tree".
3. Check the "Never run" list in `## Core rules` for a branch deletion command; add the same exception only if one is listed.
### Method
Edit in place.
### Details
- Bullet: MUST NOT run, except `git branch -d` of the session's own merged claim branch as the "Session worktree and claim" section of `rules/workflow-lifecycle.md` states; never `-D`.
- Sentence: work in the session's own worktree; keep the existing `view_md_sections.py` command that reads the worktree section.

## Compatibility considerations
N/A: instruction text only.

## Security considerations
N/A: no secret handling.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_skill_size.py`
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- The only allowed deletion is `git branch -d` of the own merged claim branch.

## Out of Scope

- A coordination service and destructive worktree cleanup.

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
- **Requirement ID**: REQ-003
- **Source issue**: issues/20261226-074450_sesstree001_enforce-per-session-worktree.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-075400_sesstree001_enforce-per-session-worktree.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-085708
- **Related target files**: `skills/git-commit-and-sync/SKILL.md`
