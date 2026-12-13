# Let the CI result reporter answer for one commit: failures by error text, waiting, and failed hooks

## Priority
Medium

## Summary
`tools/check_ci_results.py` reports tests that failed in two or more recent runs, but the question asked after every push is about one commit: which tests and hooks failed, with which error, and is the run finished. Extend the existing tool so it answers that, so the repeated ad hoc `gh` and `grep` pipelines are not needed. The outcome is one command that reports a commit's CI result grouped by error text and compared with the known-failure baseline.

## Background
- Evidence (confirmed, repository): `tools/check_ci_results.py` lists the last runs and groups tests failing in two or more of them (its module docstring). It reads `gh run view --log-failed` (`tools/check_ci_results.py:237`), keeps only the `FAILED <nodeid>` part of each summary line and drops the message after ` - ` (`tools/check_ci_results.py:95-99`, `tools/check_ci_results.py:42`), and may spawn only `gh run list` and `gh run view` (`tools/check_ci_results.py:38`).
- Evidence (confirmed, session record of the 2026-12-13 CI investigations): the same question was answered by hand about five times with ad hoc commands: list the runs of a commit, wait for the run, fetch the `Run tests` log, group the `FAILED` and `ERROR` lines by error text (118 of 125 failures shared one error message), and read the failed `pre-commit` hook name. The error text is what separated the causes of the failures in that investigation.
- The tool is documented in `rules/toolchain-extras.md` as the scheduled CI result check and has tests in `tests/tools/test_check_ci_results.py`.

## Problem
The tool cannot answer a per-commit question: it has no commit selector, it cannot wait for a run that is still in progress, it discards the error text that groups failures by cause, and it does not name the failed lint hook. Each use therefore falls back to hand-written shell pipelines, which are slow, easy to get wrong, and not reviewed.

## Reason for Change
Checking CI after a push is a step of every pipeline cycle and its result decides the next action, so the cost repeats. The read-only guarantee of the tool (a fixed allowlist of `gh` vectors) is the reason to extend it rather than add a second tool that spawns `gh`.

## Implementation Intent
Extend the existing tool with a per-commit mode; do not add a new tool. Keep the read-only allowlist: waiting is done by polling `gh run view`, not by `gh run watch`. Keep the current default report unchanged. Compare the failed tests with `tools/known_test_failures_baseline.txt` through the existing baseline reader, so the output says which failures are known.

## Target Files or Areas
- `tools/check_ci_results.py`
- `tests/tools/test_check_ci_results.py`
- `tools/TOOL_DESCRIPTIONS.md` (the tool's row)
- `rules/toolchain-extras.md` (the section that documents the tool)

## Required Changes
- Add a selector for one commit (by SHA or prefix) that reports that commit's CI run: its state, the failed jobs, the failed tests, and the failed pre-commit hook names.
- Group the failed tests by the error text of the summary line (the part after ` - `), showing each group's count and an example nodeid.
- Add an option that waits for the run of the commit to complete, by polling `gh run view` at a fixed interval with a bound, and reports `unfinished` if the bound passes.
- Mark each failed test that is in the known-failure baseline, and report the rest as not in the baseline.
- Keep exit codes consistent with the current contract (0 green, 1 not green, 2 a `gh` read failure).

## Constraints
- Read-only: only `gh run list` and `gh run view` may be spawned; no `gh run watch`, `gh api`, or any write vector.
- The default invocation and its output stay as they are.
- No repository content is sent to a service beyond the read-only `gh` queries, as today.

## Acceptance Criteria
- A commit selector prints the run state, the failed jobs, the failed tests grouped by error text with counts, and the failed hook names, for a run with failures.
- With the wait option, the tool returns when the run completes, or reports `unfinished` when the bound passes, without spawning a vector outside the allowlist.
- A failed test present in the baseline is marked known; others are marked new.
- The existing tests of the tool pass unchanged and the new behavior has tests.

## Testing Expectations
- Unit tests in `tests/tools/test_check_ci_results.py` with fixture log text for the grouping, the hook names, the baseline marking, and the wait loop (patching the `gh` runner), including the allowlist refusal of a disallowed vector.
- `uv run ruff format --check`, `uv run ruff check`, `uv run mypy --no-namespace-packages` on the changed files, and `uv run python tools/run_validation_gates.py`.
- One manual run against a recent real run.

## Documentation Impact
Update the tool's row in `tools/TOOL_DESCRIPTIONS.md` and the section of `rules/toolchain-extras.md` that documents the tool: intent (a per-commit answer), the new options, and the read-only constraint.

## Out of Scope
- Re-running a CI job, any write-capable `gh` call, and changes to `.github/workflows/ci.yml`.
- Fixing the failures the tool reports and changing the baseline file.
- The other tools of this batch (`compare_test_baseline.py` and the two plan-tool issues).

## Dependencies
N/A: none. The sibling check found no open issue or in-flight plan that names `tools/check_ci_results.py`.

## Unresolved Questions
- 不明: how the pre-commit hook names appear in the failed-job log of the CI `lint` job in every case; the tool should degrade to printing the failed job name when no hook line is found.
- 不明: the polling interval and bound that suit a CI run of about five to seven minutes (a proposed default: 30 seconds and 20 minutes).

## AI Implementation Instruction
- Extend the existing tool; do not add a second tool or spawn `gh` anywhere else.
- Keep the read-only allowlist and the default output unchanged; add behavior behind new options.
- Stop and report if the failed-job log format makes the grouping unreliable; do not guess a format.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261213-170615
- **Related target files**: `tools/check_ci_results.py`, `tests/tools/test_check_ci_results.py`, `tools/TOOL_DESCRIPTIONS.md`, `rules/toolchain-extras.md`
