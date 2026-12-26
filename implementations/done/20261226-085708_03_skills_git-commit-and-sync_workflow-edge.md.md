## Goal
Make the worktree section follow the cycle-start claim (REQ-001, REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit
- This document changes `skills/git-commit-and-sync/workflow-edge.md` only.

## Assumptions

- Parallel sessions share one clone on one host, so a local branch is visible to each.
- The pull request route is in place; its remote branch name `work/{id}-{short SHA}` does not collide with the local claim `work/{id}`.
- The Plan for close status and deploy changes a different section of `skills/git-commit-and-sync/workflow-edge.md`.
- Removing worktrees and branches left by earlier sessions is not part of this change.

## Design decisions
- Mechanics stay here; claim and release rules stay in the lifecycle rule.

## Alternatives considered
N/A: decided in the Plan.

## Implementation
### Target file
`skills/git-commit-and-sync/workflow-edge.md`
### Procedure
1. In `### Parallel session worktree`, replace the line starting "Use when Phase 1 shows".
2. Replace step 1.
3. Change step 4 so it does not assume the work starts at commit time.
4. Replace step 5.
### Method
Edit these lines only; leave `### Phase 8: pull request route` unchanged.
### Details
- Trigger: every cycle that writes files, from its start; the claim and release rules are in the "Session worktree and claim" section of `rules/workflow-lifecycle.md`. Files already changed in the main tree by this session are moved by the user's decision, not automatically.
- Step 1: take or reuse the claim as that section states.
- Step 4: do the cycle's work in `<dir>`, then run Phases 1-6 there; sync and publish as now.
- Step 5: after a merged route, release the claim as that section states; after a route that did not finish, keep the branch and worktree and report them. Never force a removal.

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
- No text makes another session's uncommitted changes the condition for a worktree.
- Step 5 deletes a branch only through the release rule.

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
- **Requirement ID**: REQ-001, REQ-003
- **Source issue**: issues/20261226-074450_sesstree001_enforce-per-session-worktree.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-075400_sesstree001_enforce-per-session-worktree.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-085708
- **Related target files**: `skills/git-commit-and-sync/workflow-edge.md`
