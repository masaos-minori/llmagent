# Shorten the real waits in the slowest deploy, eventbus and orchestrator tests

## Priority
Low

## Summary
Several tests wait in real time (health-poll intervals, SSE idle timeouts, asyncio timeouts) although the behavior they check does not depend on the length of the wait. Make those waits injectable or minimal so the tests run faster without losing coverage.

## Background
- Measured serially (`-n 0 --durations`, 2026-12-20): `tests/deploy` plus `tests/eventbus/test_eventbus_subscribe_transition.py` is 70 tests in 61.7 s. The slowest were `test_keyset_pagination_no_duplicate_at_boundary` (5.28 s), `test_live_path_catches_events_after_replay` (5.22 s), `test_setup_services_healthy_start_passes` (4.80 s), `test_setup_services_connection_failure_aborts` (4.70 s), three `tests/deploy/test_setup_services_llm_gate.py` tests (3.16-3.25 s each), and `test_setup_services_process_exit_aborts` (2.67 s).
- `tests/deploy/test_setup_services_llm_gate.py` runs `deploy/setup_services.sh` through a subprocess with `LLM_HEALTH_RETRIES=2` and `LLM_HEALTH_INTERVAL=1`, so each run sleeps in real time.
- `tests/eventbus/test_eventbus_subscribe_transition.py` uses `sse_idle_timeout=1.0` and request timeouts of `(5.0, 10.0)`.
- `tests/agent/test_orchestrator.py` has about four tests that use a real 1 s asyncio timeout (about 1.02 s each).
- Order of magnitude (fact): the 14 tests of 5 s or more sum to 137 s of the 897 s summed test time in a parallel run; whole-wall savings are expected to be a few seconds, not minutes (estimate, not measured).

## Problem
Wait time is spent on real clocks in tests whose assertions are about the outcome (abort, warn, continue, no duplicate event), not about the duration. The waits also contribute to worker contention in the parallel run.

## Reason for Change
Each full-suite run (once per release unit) pays this cost, and a shorter suite shortens the feedback loop. The gain is small, so the change must be low risk or it is not worth doing.

## Implementation Intent
For each candidate, first show from the test body that the assertion does not depend on the wait length, then reduce the wait:
- Deploy gate tests: set `LLM_HEALTH_INTERVAL` to an integer `0` instead of `1` if the assertions (the exit status and the fatal or warning message) hold.
- Eventbus tests: pass the smallest value the configuration allows, or drive time with a fake clock if the code already has an injection point.
- Orchestrator tests: shorten the stage timeout or patch the clock, keeping one test that uses the real `asyncio.wait_for` path (an existing test is named for the real-timeout case and must stay real).

## Target Files or Areas
- `tests/deploy/test_setup_services_llm_gate.py`, `tests/deploy/test_setup_services_eventbus.py`
- `tests/eventbus/test_eventbus_subscribe_transition.py`
- `tests/agent/test_orchestrator.py`
- Read only: `deploy/setup_services.sh`, `scripts/eventbus/config.py`

## Required Changes
- For each of the tests listed in Background, record in the Plan whether the wait can be shortened, and why or why not.
- Shorten only those whose assertions do not depend on the wait; leave a recorded reason for the others.
- Keep at least one test per real-time path (real `asyncio.wait_for` timeout, real SSE idle timeout) unchanged.
- Re-measure serially after the change and record the before/after times.

## Constraints
- Fact: `deploy/setup_services.sh` uses `sleep "${LLM_HEALTH_INTERVAL}"` but builds its failure message with `$((LLM_HEALTH_RETRIES * LLM_HEALTH_INTERVAL))`. Bash arithmetic rejects a fractional value, so a fractional interval breaks the failure message. Use integers (`0`), or fix the script in a separate, reviewed change; this issue does not change the script.
- Fact: `scripts/eventbus/config.py` rejects `sse_idle_timeout` below 1.0, so the eventbus idle timeout cannot be lowered through configuration.
- Must not weaken an assertion or remove a test.
- Tests keep their isolation from the production state roots.

## Acceptance Criteria
- Every candidate has a recorded decision (shortened, or kept with a reason).
- The shortened tests pass and their assertions are unchanged except for the injected wait value.
- A serial run of `tests/deploy` and `tests/eventbus/test_eventbus_subscribe_transition.py` is faster than 61.7 s by a recorded amount.
- The default selection fails the same tests as before (compare with `tools/compare_test_baseline.py`); no new failure.

## Testing Expectations
- Run the changed files serially with `--durations`, before and after.
- Full default selection once at the end, compared against the baseline.
- `ruff`, `mypy` on the changed test files; `uv run python tools/check_test_taxonomy.py`.

## Documentation Impact
Not required. Record in the Plan why each kept wait is real.

## Out of Scope
- Changing `deploy/setup_services.sh` or `scripts/eventbus/config.py`.
- xdist options, collection time, and the other tests with sleeps (235 sleep calls in 72 test files were counted statically; only the listed tests are in scope).
- The serial measurement guidance (issue `testdur001`).

## Dependencies
- Related: `issues/20261220-121037_testdur001_serial-test-duration-measurement.md` (same evidence base).
- Related: issue `20261220-110414_ebhealth001_eventbus-health-flaky.md` touches eventbus tests; check for overlapping files at planning time.

## Unresolved Questions
- Unknown: how much of each 3-5 s deploy test is the polling interval and how much is process start-up (the tests run a real shell script).
- Unknown: whether an eventbus clock injection point exists.
- Unknown: whether wall time improves measurably in the parallel run, given the contention seen there.

## AI Implementation Instruction
Do not shorten a wait before reading the test body and the code path it drives. Measure serially before and after. If the gain for a candidate is under about 1 s, leave it unchanged and record that.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261220-121041
- **Related target files**: `tests/deploy/test_setup_services_llm_gate.py`, `tests/deploy/test_setup_services_eventbus.py`, `tests/eventbus/test_eventbus_subscribe_transition.py`, `tests/agent/test_orchestrator.py`
