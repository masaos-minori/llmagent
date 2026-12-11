# Run named tests at a Git ref without touching the working tree

## Priority
Low

## Summary
Checking whether a failing test also fails without the current change needs a clean checkout of `HEAD`. The session used a hand-made worktree with a `.venv` symlink (and once a `git stash` that damaged the index). Provide a tool that runs given tests in a temporary worktree of a ref and removes it.

## Background
- To prove that `test_restore_refused_before_opening_a_store_that_does_not_exist` also failed on `HEAD`, a detached worktree was created in the scratchpad, the project `.venv` was linked into it, `uv run --frozen pytest` was run there, and the worktree was removed (Operationally observed).
- `tools/compare_test_baseline.py` compares a junit run with a recorded baseline of known failures; it does not run tests at another ref (Explicit in code).
- An earlier approach used `git stash` and corrupted an archival rename (see `issues/20261211-*_gitrename001_*`).

## Problem
The check is manual, easy to get wrong, and tempts the use of `stash`.

## Reason for Change
The same question (is this failure mine?) arises in every full run that has an unrelated failure; the workflows tell the executor to classify it.

## Implementation Intent
Add `tools/run_tests_at_ref.py REF NODEID...` that creates a temporary `git worktree` of REF, links the venv, runs `pytest` on the node IDs with `-p no:randomly`, prints the result, and always removes the worktree.

## Target Files or Areas
- `tools/run_tests_at_ref.py`
- `tests/tools/test_run_tests_at_ref.py`
- `tools/TOOL_DESCRIPTIONS.md`

## Required Changes
- Create the tool (new-tool sequence of `routing.md`).
- Never modify the working tree, index, or stash; clean up on error.
- Add the tool row and a test that runs a trivial node at `HEAD`.

## Constraints
- Read-only with respect to the repository state; uses only `git worktree add --detach` and removal of its own temporary directory.
- No network access; the venv is linked, not recreated.

## Acceptance Criteria
- A failing node at REF is reported with the pytest exit code.
- The worktree directory is removed after success and after failure.
- The tool row exists and `check_tool_descriptions_sync.py` passes.

## Testing Expectations
Unit tests in the named test modules that fail before the change and pass after it, a mutation check (revert one change and confirm its test fails), Documentation consistency of `tools/TOOL_DESCRIPTIONS.md` (`uv run python tools/check_tool_descriptions_sync.py`) and the tool validation sequence of `routing.md` "Adding a new tool" (ruff format and check, mypy on the file, bandit, a smoke run on live data).

## Documentation Impact
`tools/TOOL_DESCRIPTIONS.md` gains a row.

## Out of Scope
- Re-running the whole suite at a ref.

## Dependencies
- N/A: none.

## Unresolved Questions
- Whether the venv symlink is enough on every host (`Needs confirmation`; it worked on this host).

## AI Implementation Instruction
Follow the new-tool sequence. Never touch the working tree. Report commands and exit codes.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261211-104227
- **Related target files**: `tools/run_tests_at_ref.py`, `tests/tools/test_run_tests_at_ref.py`, `tools/TOOL_DESCRIPTIONS.md`
