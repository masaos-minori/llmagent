# Find why eventbus health tests fail only in the full parallel test run

## Priority
Medium

## Summary
In the full default test run, 27 eventbus tests fail (mostly health endpoint tests, where `/health` answers 503 instead of 200), while the same tests pass when run alone or in small groups. Find the cause of this full-run-only failure and make the default selection reliable.

## Background
- Evidence (`Verified by test`): `uv run pytest tests/ -n logical -m "not integration and not production_paths_allowed and not repo_scan" --junitxml=<path>` ended with `31 failed, 20180 passed, 1 skipped` in 222 s on 2026-12-20, at `701a40f66` plus uncommitted tool and skill edits (none under `scripts/`). Four of the 31 are mdq tests (filed separately, see Out of Scope). The other 27 are:
  - `tests/eventbus/test_eventbus_health.py`: 25 tests (`TestHealth`, `TestAuthzSweepHealth`, and others).
  - `tests/eventbus/test_eventbus_phase1.py::test_health_returns_ok`: `assert 503 == 200`.
  - `tests/eventbus/test_eventbus_app_isolation.py::TestAppStateIsolation::test_two_clients_different_db`.
- Evidence (`Verified by test`): the first full run through `uv run python tools/run_validation_gates.py --full --only pytest --failures-only` also reported the `pytest` gate as `Fail` (exit code 1). Its failing tests were not itemised, so whether they are the same 31 is `Needs confirmation`.
- Evidence (`Verified by test`): the eventbus tests do not fail outside the full run:
  - `tests/eventbus/test_eventbus_phase1.py::test_health_returns_ok` passed in 3 consecutive single runs with `-p no:randomly`.
  - `tests/eventbus/test_eventbus_phase1.py::test_health_returns_ok` plus all of `tests/eventbus/test_eventbus_health.py` gave `48 passed` in a clean `git worktree` of `HEAD`.
  - Running `tests/eventbus/test_eventbus_health.py`, `tests/eventbus/test_eventbus_app_isolation.py`, and the three mdq files together with `-n logical` failed only the four mdq tests, twice in `HEAD` and twice in the working tree.
- One single run of `test_health_returns_ok` right after the full run returned 503; the three later runs passed. So at least one failure also appeared outside the full run, once, and could not be reproduced (`Operationally observed`).
- None of the 27 is in `tools/known_test_failures_baseline.txt`; `tools/compare_test_baseline.py` reports "known failures: 0".
- Related history: `plans/done/20261219-145930_hbthr001_eventbus-health-uses-lifetime.md` changed how the eventbus health endpoint evaluates its state on 2026-12-19. Whether it relates to these failures is `Needs confirmation`.
- The cause is `Needs confirmation`. Candidate causes, none verified: state shared between tests that run in the same xdist worker (a server instance, a background task, or a database file), the order that `pytest-randomly` chooses, time-dependent health logic (heartbeat lifetime) under the load of a full parallel run, or a resource limit of the host while 20000 tests run.

## Problem
The default full-suite run is red, and its red part changes with how the tests are run. Reviewers cannot trust a full run, and a health endpoint that answers 503 only under load might also be a defect of the endpoint itself (not established).

## Reason for Change
The failures hide the result of every full run (`code-implementation` Step 4 and CI-like local runs), and an intermittent failure is more expensive the longer it stays unexplained.

## Implementation Intent
Reproduce the failure first with the exact full-run command and its random seed (`pytest-randomly` prints it), then narrow it: rerun the failing eventbus files with the same seed and worker count, and bisect the test set that runs before them. Decide whether the cause is test isolation (fix the tests or fixtures), time-dependent logic (make the clock injectable in the tests), or an endpoint defect (fix the endpoint under the normal change process). Keep the health contract and the tests' intent.

## Target Files or Areas
- `tests/eventbus/test_eventbus_health.py`
- `tests/eventbus/test_eventbus_phase1.py`
- `tests/eventbus/test_eventbus_app_isolation.py`
- `tests/eventbus/conftest.py` (fixtures; whether it exists is `Needs confirmation`)
- The eventbus health endpoint under `scripts/eventbus/` (a candidate only; `Unknown` until the cause is known)

## Required Changes
- Reproduce the 27 failures with a recorded command, seed, and worker count; record whether they reproduce on a second full run.
- Identify the cause and state it with evidence.
- Fix the cause in the tests, the fixtures, or the endpoint.
- Confirm the full default selection no longer fails these tests across at least two consecutive runs with different seeds.

## Constraints
- Do not skip, xfail, or deselect a failing test (`skills/code-implementation/workflow.md` Step 4), and do not add the tests to the known-failures baseline instead of fixing the cause.
- Tests must not use production paths under `/opt/llm` or fixed ports that another test or service may hold.
- Do not change the thresholds or timeouts of the health logic only to make the tests pass.

## Acceptance Criteria
- The cause is stated with evidence in the commit message or the Plan.
- Two consecutive full runs of the command above, with different `pytest-randomly` seeds, report none of the 27 tests as failed.
- `uv run python tools/compare_test_baseline.py` on the second run reports no unbaselined eventbus failure.
- The eventbus test files still pass when run alone and in the `-n logical` group of this issue's Background.

## Testing Expectations
- Run the three eventbus test files alone, then in the full default selection twice (different seeds).
- Add a regression test for the cause when it is a defect in the endpoint or a shared fixture.
- Run `ruff`, `mypy`, and `bandit` on any changed Python file.

## Documentation Impact
Not expected. If the cause shows that the health endpoint behaves differently under load than documented, record it as a Known Issue or `Needs confirmation` item rather than rewriting the contract here.

## Out of Scope
- The four mdq health and audit failures (filed separately as `issues/20261220-110343_mdqcap001_mdq-capacity-test-failures.md`).
- Changing the eventbus health contract, its thresholds, or its heartbeat lifetime.
- Speeding up the full test suite.

## Dependencies
N/A: none

## Unresolved Questions
- Do the 27 failures reproduce on a second full run, and with the same seed? `Needs confirmation`
- Is the first gate run's failing set the same 31 tests? `Needs confirmation`
- Does the 503 come from the endpoint's own state (heartbeat lifetime after `hbthr001`) or from a test-shared resource? `Needs confirmation`
- Did the single 503 right after the full run come from a left-over process or port of the full run? `Needs confirmation`

## AI Implementation Instruction
Reproduce before changing anything and keep the seed, command, and worker count in the notes. Change only the eventbus tests, their fixtures, or (if the evidence points there) the health endpoint. Do not skip, deselect, or baseline the failing tests. If the cause lies in the xdist or host environment, stop and report it instead of editing tests.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261220-110414
- **Related target files**: `tests/eventbus/test_eventbus_health.py`, `tests/eventbus/test_eventbus_phase1.py`, `tests/eventbus/test_eventbus_app_isolation.py`, `tests/eventbus/conftest.py`
