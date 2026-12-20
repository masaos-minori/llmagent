# Provide a serial per-test duration measurement so slow tests are identified correctly

## Priority
Low

## Summary
Add a documented, repeatable way to measure per-test duration serially, and state in the test guidance that per-test times in a parallel run's JUnit XML must not be used to pick slow tests. The outcome is that a later effort to shorten test time starts from correct data.

## Background
- A review of test execution time (2026-12-20) used the JUnit XML of a full default-selection run (`-n logical`, 8 logical CPUs, 179 s wall, 897 s summed test time). Its slowest entries were 17 s, 16 s and 12 s.
- Fact: run alone, the same tests took under 1 s. One of them is a pure argparse test (`tests/tools/test_manage_workitem_stage.py::test_commit_and_stage_only_are_mutually_exclusive`), recorded as 12.1 s in the parallel run. The recorded times of the parallel run therefore include contention between workers and are not test cost.
- Fact: the tests that are slow when run serially are different ones: `tests/deploy` and `tests/eventbus/test_eventbus_subscribe_transition.py` (70 tests, 61.7 s serial, individual tests 2.7-5.3 s).
- Fact: no file under `tools/`, `skills/` or `rules/` mentions `--durations`. `rules/toolchain.md` section "Which test tool to use" lists tools for scope, coverage, baseline comparison, isolation and ref runs, but none for duration.

## Problem
Without a documented serial measurement, the natural source of slow-test data (the JUnit XML already produced by the full run and read by `tools/compare_test_baseline.py`) points at the wrong tests. A shortening effort based on it would spend work on tests that are not slow.

## Reason for Change
Test time is a recurring review axis. The wrong-data trap was hit once in the review above and costs a wasted change each time it recurs.

## Implementation Intent
Prefer documentation first: one row in the "Which test tool to use" table of `rules/toolchain.md` plus a short note that parallel JUnit times are not per-test costs. Add a tool only if the review concludes a plain command is not enough (for example a script that runs a directory with `-n 0 --durations=N` and prints the slowest entries).

## Target Files or Areas
- `rules/toolchain.md` (section "Which test tool to use")
- `tools/TOOL_DESCRIPTIONS.md` and a new `tools/` script only if a tool is chosen
- Unknown: whether `skills/python-test-and-fix/` already has a place for performance guidance

## Required Changes
- Decide, with a recorded reason, between a documented command and a new tool.
- Add the measurement row (command, when to use, runtime cost) to the table in `rules/toolchain.md`.
- State that per-test times from a parallel run include worker contention and must not select slow tests.
- If a tool is added: follow `rules/pipeline.md` "Adding a new tool" (tests, `TOOL_DESCRIPTIONS.md` row, module size gate).

## Constraints
- A serial run of the whole suite is long (summed test time is about 15 minutes), so the guidance must scope the measurement to a directory or file set.
- Must not change the default pytest options (`addopts`) in this issue.
- Tests must not touch production state roots; any new tool follows the repository's isolation rules.

## Acceptance Criteria
- `rules/toolchain.md` names the measurement command and its scope limit, and states the parallel-time caveat.
- The reference checks pass (`tools/check_skills_references.py`, `tools/check_tool_descriptions_sync.py`, `tools/run_validation_gates.py`).
- If a tool is added, its tests and description row exist and the tools size baseline does not regress.

## Testing Expectations
- Documentation-only path: `uv run python tools/run_validation_gates.py` and the reference checks above.
- Tool path: unit tests for the new script, `ruff`, `mypy` on the file, and a manual run over `tests/deploy` that lists the three slowest tests.

## Documentation Impact
Yes: `rules/toolchain.md` (and `tools/TOOL_DESCRIPTIONS.md` if a tool is added). Document the intent (find slow tests), the boundary (serial, scoped), and the caveat (parallel JUnit times).

## Out of Scope
- Shortening any test (issue `testwait001`).
- Changing xdist options, `addopts`, or collection time.
- Adding duration data to `tools/compare_test_baseline.py`.

## Dependencies
- Related: `issues/20261220-121041_testwait001_slow-test-real-waits.md` (it uses the serial measurement as its evidence base; it does not depend on this issue being finished).

## Unresolved Questions
- Unknown: whether a documented command is enough or a tool is justified.
- Unknown: the scope convention (directory list) that keeps one measurement under a few minutes.

## AI Implementation Instruction
Start with the documentation path. Verify the command on `tests/deploy` before writing it into the rules. Do not run the whole suite serially. Do not edit files outside the targets above.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261220-121037
- **Related target files**: `rules/toolchain.md`, `tools/TOOL_DESCRIPTIONS.md`
