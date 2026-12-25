# Make a separate worktree mandatory for parallel sessions

## Priority
High

## Summary
Parallel sessions still share one working tree. Require a worktree per session and mark an issue that a session has taken.

## Background
Found in a 2026-12-26 review of the session logs and work items of 2026-12-23 to 2026-12-26.

- `Operationally observed`: `issues/done/20261222-225614_wfflow004_isolate-parallel-sessions.md` addressed this on 2026-12-22. Later sessions still reported mixed changes in one tree, rebase conflicts, a local `master` reset by another operation, and three plans implemented by two sessions.
- `Explicit in code`: the route is `### Parallel session worktree` in `skills/git-commit-and-sync/workflow-edge.md`, referenced only from the commit skill. It applies when the main tree already holds another session's uncommitted changes, so an implementation cycle does not reach it at its start.
- `Verified by command`: on 2026-12-26 `git status -sb` in the main tree showed another session's unpushed commits and untracked plans.

## Problem
A session can commit, push, or reset work that belongs to another session, and two sessions can do the same work.

## Reason for Change
The earlier change did not stop the failures.

## Implementation Intent
Make the documented route the default entry step of a cycle instead of an option. Add a visible claim on a work item.

## Target Files or Areas
- `skills/git-commit-and-sync/workflow-edge.md`
- `skills/code-implementation/workflow.md`
- `rules/workflow-lifecycle.md`

## Required Changes
- State at cycle start that a session works in its own worktree.
- Define how a session claims an issue, plan, or procedure, and how a stale claim is released.
- Keep the existing handling of ignored files such as memo files.

## Constraints
- Do not add destructive worktree cleanup.

## Acceptance Criteria
- A second session can tell from the repository or host that an item is taken.
- A cycle started in a tree with another session's uncommitted changes stops or moves to a worktree.

## Testing Expectations
- `uv run python tools/run_validation_gates.py`.
- Tool tests if a claim tool is added.

## Documentation Impact
Skill and rule files only.

## Out of Scope
- A coordination service.

## Dependencies
N/A: none

## Unresolved Questions
- `Needs confirmation`: whether the late trigger is the only reason the route was not followed.

## AI Implementation Instruction
- Check the current text of the earlier change before adding a rule.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261226-074450
- **Related target files**: `skills/git-commit-and-sync/workflow-edge.md`, `skills/code-implementation/workflow.md`, `rules/workflow-lifecycle.md`
