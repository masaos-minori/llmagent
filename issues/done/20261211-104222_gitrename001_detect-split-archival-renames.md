# Detect a split archival rename before committing

## Priority
Medium

## Summary
An archival move staged by `manage_workitem_stage.py close-*` was split into an unstaged deletion and a new file after a `git stash` / `git stash pop` round trip, and the commit then kept both paths tracked. Detect that state in the commit workflow and stop using `stash` for baseline checks.

## Background
- During the audout001 documentation change (2026-12-11) a verification step ran `git stash` and `git stash pop`; the pop restored the working tree but not the index, so the staged rename `issues/X -> issues/done/X` became an untracked-then-added `issues/done/X` plus an unstaged deletion of `issues/X`. Commit `f3286249f` recorded the added file and left `issues/X` tracked; commit `8cb591b78` removed it (git history).
- `tools/classify_changes.py` parses porcelain entries and flags `partly-staged` and `unmerged` (lines 73-171); it has no rule for a path present as deleted-unstaged beside an added path of the same file name in a `done/` directory (Explicit in code).
- `skills/git-commit-and-sync/workflow.md` forbids `git stash pop` as a recovery inside Phase 6 but does not name `stash` as unsafe for the baseline checks that run before a commit (Explicit in docs).

## Problem
A commit can silently keep both copies of an archived work item, and the duplicate is found only by reading `git status` afterwards.

## Reason for Change
The cost is a follow-up commit and a duplicate that checkers might read twice; the detection is a small addition to an existing read-only tool.

## Implementation Intent
Add a `WARN split-rename` finding to `classify_changes.py` (exit 1) when a tracked path is deleted in the work tree and a path with the same file name is added under its sibling `done/` directory, and add one sentence to the commit workflow naming `git worktree` instead of `git stash` for baseline checks.

## Target Files or Areas
- `tools/classify_changes.py`
- `tests/tools/test_classify_changes.py`
- `skills/git-commit-and-sync/workflow.md`

## Required Changes
- Add the `split-rename` warning, treated like `partly-staged` for the exit code.
- Add a test with a porcelain fixture of the split state.
- Add the worktree-instead-of-stash sentence to Phase 4 or Phase 6 of the commit workflow, keeping within the skill size ceiling (`tools/check_skill_size.py --headroom`).

## Constraints
- The tool stays read-only.
- `tools/classify_changes.py` is 10299 bytes; the skill file's size headroom is measured before the edit.
- No `git stash`, `reset`, or other forbidden command is used by the tool.

## Acceptance Criteria
- The split state is reported with both paths and the tool exits 1.
- A clean staged rename is not reported.
- The commit workflow names the worktree approach.

## Testing Expectations
Unit tests in the named test modules that fail before the change and pass after it, a mutation check (revert one change and confirm its test fails), Documentation consistency of `tools/TOOL_DESCRIPTIONS.md` (`uv run python tools/check_tool_descriptions_sync.py`) and the tool validation sequence of `routing.md` "Adding a new tool" (ruff format and check, mypy on the file, bandit, a smoke run on live data). `uv run python tools/check_skill_size.py --headroom skills/git-commit-and-sync/workflow.md` before and after.

## Documentation Impact
The skill file gains one sentence; no `docs/` change.

## Out of Scope
- Repairing a split rename automatically.
- Changing `manage_workitem_stage.py`.

## Dependencies
- N/A: none.

## Unresolved Questions
- Whether the warning belongs in `classify_changes.py` or in the Phase 3 verification text only (`不明`; the tool is proposed because it already parses the porcelain).

## AI Implementation Instruction
Keep the tool read-only. Add the fixture test first. Check the skill headroom before editing the skill. Report commands and exit codes.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261211-104222
- **Related target files**: `tools/classify_changes.py`, `tests/tools/test_classify_changes.py`, `skills/git-commit-and-sync/workflow.md`
