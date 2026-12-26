## Goal
State when a session takes its own worktree, how it claims a work item, and how it releases the claim (REQ-001, REQ-002, REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit
- This document changes `rules/workflow-lifecycle.md` only.

## Assumptions

- Parallel sessions share one clone on one host, so a local branch is visible to each.
- The pull request route is in place; its remote branch name `work/{id}-{short SHA}` does not collide with the local claim `work/{id}`.
- The Plan for close status and deploy changes a different section of `skills/git-commit-and-sync/workflow-edge.md`.
- Removing worktrees and branches left by earlier sessions is not part of this change.

## Design decisions
- Release rebases before deleting: tested in a scratch clone, `git branch -d` refuses after a rebase merge and succeeds after the rebase.
- The rule lives here because every writing skill can cite it.

## Alternatives considered
N/A: decided in the Plan.

## Implementation
### Target file
`rules/workflow-lifecycle.md`
### Procedure
1. Add the section `## Session worktree and claim` between `## Global Safety Restrictions` and `## Workflow Phase Definition`.
### Method
Add one section with the three rules below as bullets; cite the worktree section of the commit skill for the mechanics instead of repeating them.
### Details
- When: before the first file write of a cycle. A read-only cycle needs none.
- Claim: `git fetch`, then `git worktree add -b work/{id} <dir> origin/master` with `<dir>` outside the repository; `{id}` is the work item id, else a short description of the change. If it fails because the branch exists, stop and report the branch, its worktree (`git worktree list`), and its last commit; never remove or reuse another session's claim.
- Own claim: the session that created the branch keeps using it for later cycles of the same item (`git worktree add <dir> work/{id}` when the worktree was removed). A session that cannot tell that it created the branch treats it as another session's.
- Release, only for the session's own claim and only after its pull request is merged: in the worktree `git fetch` and `git rebase origin/master` (a rebase merge gives the commits new ids, and the applied ones drop out), `git worktree remove <dir>` without `--force`, then `git branch -d work/{id}`. If the rebase or the delete refuses, report it; never `git rebase --skip`, `-D`, or `--force`.
- Not merged: keep the branch, and report that the claim stays.
- The claim is local, so it is visible to sessions that share this clone.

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
- The section states the trigger, the claim, the stop on an existing branch, and the release.
- A second `git worktree add -b` for the same id fails while the claim exists.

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
- **Requirement ID**: REQ-001, REQ-002, REQ-003
- **Source issue**: issues/20261226-074450_sesstree001_enforce-per-session-worktree.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-075400_sesstree001_enforce-per-session-worktree.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-085708
- **Related target files**: `rules/workflow-lifecycle.md`
