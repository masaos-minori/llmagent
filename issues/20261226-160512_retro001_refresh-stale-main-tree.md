# Keep the main working tree from falling behind origin/master

## Priority
Medium

## Summary
Sessions read rules and work items in the main tree, which nothing updates after a pull request merges. State when the main tree is brought up to date and what a session does when it cannot be.

## Background
- `Operationally observed`: on 2026-12-26 `git status -sb` in the main tree reported local `master` 6 commits behind `origin/master`. A session loaded `AGENTS.md` and `routing.md` from that tree.
- `Explicit in code`: the Release step of `rules/workflow-lifecycle.md` "Session worktree and claim" rebases and removes the session's worktree. No step updates the main tree (`rg -n 'ff-only|main tree' rules/workflow-lifecycle.md skills/git-commit-and-sync/workflow-edge.md`).
- `issues/done/20261226-074450_sesstree001_enforce-per-session-worktree.md` made worktrees mandatory. Changes now reach `master` only on the remote.

## Problem
Reads in the main tree (rules, skills, `issues/`, `plans/`) can use outdated content without any warning.

## Reason for Change
An outdated rule or work item list can lead to a wrong action, such as filing an Issue that already exists on `origin/master`.

## Implementation Intent
Add one rule with one owner. Prefer a fast-forward of the main tree after a merged release, and a behind-count check before a cycle reads from the main tree. Never discard or rewrite anything in the main tree.

## Target Files or Areas
- `rules/workflow-lifecycle.md`
- `skills/git-commit-and-sync/workflow-edge.md`

## Required Changes
- State the step that fast-forwards the main tree after a merged release, limited to `--ff-only`.
- State the behavior when the main tree has tracked changes, local commits, or another session at work: leave it and report the behind count.
- State how a read-only cycle learns that the main tree is behind.

## Constraints
- No `reset`, `stash`, rebase, or forced operation on the main tree.
- Untracked files such as `memo*.md` must survive.

## Acceptance Criteria
- After a merged release with a clean main tree, local `master` equals `origin/master`.
- With a main tree that cannot fast-forward, the report names the behind count and nothing changes.
- The rule is stated in one place and cited elsewhere.

## Testing Expectations
Run `uv run python tools/run_validation_gates.py`, which covers the skill reference, skill size, and document checks for the changed files.

## Documentation Impact
No `docs/` change. The changed rule or skill text is the documentation.

## Out of Scope
- Changing the worktree claim or the pull request route.
- Adding a hook in user settings.

## Dependencies
N/A: none

## Unresolved Questions
- 不明: whether the owner accepts that a session updates the main tree, which other sessions may share. Assumption: a fast-forward of a clean tree is acceptable.

## AI Implementation Instruction
Do not add a second copy of the rule. Watch the skill size limit. Stop and ask if the owner rejects updating the main tree.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261226-160512
- **Related target files**: `rules/workflow-lifecycle.md`, `skills/git-commit-and-sync/workflow-edge.md`
