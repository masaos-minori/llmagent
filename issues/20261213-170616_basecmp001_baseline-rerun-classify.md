# Let the baseline comparison classify a new failure: flaky, reproducible, or already failing at HEAD

## Priority
Medium

## Summary
`tools/compare_test_baseline.py` reports failures that are not in the known-failure baseline as `new failures`, and the executor then decides by hand whether each is a load-dependent flake, a real regression, or a failure that already existed. Add an optional classification step to the tool: rerun each new failure alone and report whether it passes alone, and optionally check whether it also fails on a clean checkout of a reference commit. The outcome is that the verdict is printed by the tool instead of reconstructed by hand.

## Background
- Evidence (confirmed, repository): the tool classifies a JUnit XML against the baseline and never runs pytest (`tools/compare_test_baseline.py:10`); its report lists `new failures`, entries that now pass, entries not run, and the known count (`tools/compare_test_baseline.py:140`). `skills/code-implementation/workflow.md:426` makes a full run with only baselined failures count as no new failure, and says a failure must not be skipped, xfailed, or deselected.
- Evidence (confirmed, session record of the 2026-12-13 cycles): the same manual classification was done four times. Load-dependent tests appeared as new in full runs (`test_dlq_loop_logs_outbox_and_reconcile_activity` in two cycles, `test_check_repo_path_equivalence` in another) and passed alone each time; a different new failure (two firejail integration tests) was shown to pre-exist by running them in a temporary `git worktree` of the clean HEAD, which took about five commands.
- The decision is repeated, mechanical, and its evidence (the rerun result and the HEAD result) is what the Notes of the procedure must record.

## Problem
A new failure has three different meanings that need different actions (a flake is recorded and reported, a regression is fixed, a pre-existing failure is filed), and the tool leaves the distinction to ad hoc commands. A hand-built worktree run is easy to get wrong (the wrong tree, a stale environment) and is not reproducible by the next session.

## Reason for Change
The step runs after every full suite of a cycle, and a misclassification either hides a regression or blocks a cycle on a flake. A tool-printed verdict with the command evidence makes the Notes reliable.

## Implementation Intent
Keep the current behavior as the default; add opt-in options. A rerun option runs each new failure alone (serial, no random order) and labels it `passes alone` or `reproduces`. A reference option runs the still-failing tests in a temporary worktree of a given ref (default `HEAD`) and labels them `also fails at <ref>` or `passes at <ref>`; the worktree is removed afterward. The tool still never changes what the suite runs and never edits the baseline unless the existing update options are used.

## Target Files or Areas
- `tools/compare_test_baseline.py`
- `tests/tools/test_compare_test_baseline.py`
- `tools/TOOL_DESCRIPTIONS.md` (the tool's row)
- `skills/code-implementation/workflow.md` (the sentence that names the tool)

## Required Changes
- Add an option that reruns each new failure alone and prints the verdict per test.
- Add an option that checks the failures that reproduce against a clean worktree of a ref and prints the verdict per test, removing the worktree afterward.
- Print one summary line per class so the Notes can quote it, and keep the existing report and exit code unchanged without the new options.
- Never skip, deselect, or xfail a failure: the verdict is information; the exit code keeps reporting the new failures.

## Constraints
- The default run and the exit code semantics stay as they are.
- The worktree check must not touch the working tree or the index of the main checkout (`git worktree add` and `git worktree remove` only; no stash, no reset) and must work from the repository's own virtual environment.
- A test id that cannot be mapped to a pytest node id is reported as unclassified, not guessed.

## Acceptance Criteria
- With the rerun option, a failure that passes when run alone is labeled so, and one that fails again is labeled as reproducing.
- With the reference option, a failure that also fails on the clean ref is labeled so, and the temporary worktree no longer exists afterward.
- Without the new options the output and exit code are identical to today's.
- The new behavior has tests, including a pytest-runner stand-in so the tests do not run the real suite.

## Testing Expectations
- Unit tests in `tests/tools/test_compare_test_baseline.py` with a patched runner for the rerun and the worktree steps, including cleanup of the worktree on a failure.
- `uv run ruff format --check`, `uv run ruff check`, `uv run mypy --no-namespace-packages` on the changed files, and `uv run python tools/run_validation_gates.py`.
- One manual run against a known flaky test and against a known pre-existing failure.

## Documentation Impact
Update the tool's row in `tools/TOOL_DESCRIPTIONS.md` and the sentence of `skills/code-implementation/workflow.md` that names the tool: intent (classify a new failure), the options, and the no-skip rule.

## Out of Scope
- Changing the baseline file or adding entries automatically, and any retry that changes a test's result.
- Parallel reruns, and running the integration marker filter differently from the caller.
- The other tools of this batch.

## Dependencies
N/A: none. The sibling check found one open issue that mentions `tools/compare_test_baseline.py`, only as a validation command, and no in-flight plan that changes it.

## Unresolved Questions
- 不明: how the JUnit test id (`classname::name`) maps back to a pytest node id for every test shape (parametrized, class-based, module-level); the tool should report an unmappable id as unclassified.
- 不明: whether a test that fails only under the parallel run but passes alone should be reported as a flake or as an order dependence; the label should state only what was observed.

## AI Implementation Instruction
- Keep the default behavior unchanged; add the classification behind options.
- Do not edit the baseline, skip, or deselect anything from this tool.
- Use `git worktree` for the reference check, never `git stash`; stop and report if the worktree cannot be created.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261213-170616
- **Related target files**: `tools/compare_test_baseline.py`, `tests/tools/test_compare_test_baseline.py`, `tools/TOOL_DESCRIPTIONS.md`, `skills/code-implementation/workflow.md`
