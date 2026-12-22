# Keep parallel sessions from disturbing each other

## Priority
Medium

## Summary
Give each parallel session its own worktree, and keep live work-item checks out of the test suite.

## Background
Found in a 2026-12-22 review of one week of the issue, plan, and implementation flow (two session logs from that day, plus git history and work items).

- `Operationally observed`: two sessions shared one working tree and index and had to agree on explicit commit paths by message.
- `Operationally observed`: an unfinished plan of one session failed a full-suite test of the other.
- `Explicit in code`: `test_the_live_active_documents_hold_no_template_leftover` in `tests/tools/test_check_workitem_structure.py` reads the live `plans/` and `implementations/`.

## Problem
One session's unfinished work changes another session's test result and commit contents.

## Reason for Change
Parallel memo-driven sessions are now in use.

## Implementation Intent
Document a per-session worktree route, and run the live work-item check as a gate on changed files instead of as a unit test.

## Target Files or Areas
- `skills/git-commit-and-sync/workflow.md`
- `tests/tools/test_check_workitem_structure.py`
- `tools/run_validation_gates.py`

## Required Changes
- State when a session uses its own worktree and how it syncs back.
- Move or narrow the live-document assertion without losing the check.

## Constraints
- The leftover check must still run before a commit.
- Do not add destructive worktree cleanup.

## Acceptance Criteria
- An unfinished plan does not fail the unit test suite.
- A committed leftover is still reported.

## Testing Expectations
- Tool tests for the gate change.
- `uv run python tools/run_validation_gates.py`.

## Documentation Impact
Skill files only.

## Out of Scope
- Automatic session coordination.

## Dependencies
N/A: none

## Unresolved Questions
- `Needs confirmation`: the cost of building `.venv` in each new worktree.
- `Needs confirmation`: how ignored files such as the memo files reach a worktree.
- `Needs confirmation`: whether the existing commit hook already covers the leftover check.

## AI Implementation Instruction
- Confirm the hook coverage before removing the test assertion.

## Verification Results
Checked on 2026-12-22 at `f922e82e1`.

- `Explicit in code`: two tests read the live Plans and procedures, not one. `test_the_live_active_documents_hold_no_status_value_violation` also does (and a third reads live unknowns and risks issues).
- `Explicit in code`: the leftover and Status checks already run in the `workitem-structure` pre-commit hook (CI runs `pre-commit run --all-files`) and in the `check_workitem_structure` gate of `tools/run_validation_gates.py`. No tool change is needed.
- `Verified by command`: the pre-commit hook is not installed in this clone (`.git/hooks` holds only samples). The local check is the gate run.
- `Verified by command`: `uv sync --dev` in a new worktree took 4.5 s with a warm cache. The `.venv` is about 1.2 GB as measured by `du`.
- `Verified by command`: ignored files such as `memo*.md` are absent in a new worktree.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261222-225614
- **Related target files**: `skills/git-commit-and-sync/workflow.md`, `tests/tools/test_check_workitem_structure.py`, `tools/run_validation_gates.py`
