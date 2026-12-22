# Make the health-poll timeout tests independent of first-client creation time

## Priority
Medium

## Summary
Stop the health-poll timeout tests in `tests/agent/test_http_lifecycle_health_check.py` from failing intermittently, by giving them a deadline that does not depend on how long the first `httpx.AsyncClient` construction takes in the process.

## Background
- Found on 2026-12-22 while running the flowrev003 verification: `TestTimeoutReasonNamesTheRequiredCapability::test_a_prerequisite_only_body_names_the_capability_as_absent` failed on some runs and passed on others with no code change between them. (Explicit in code)
- The failure is not caused by flowrev003. The same test failed 5 of 15 runs in a worktree of `a8a8c98eb` (the commit before flowrev003) and 6 of 15 runs on the working tree, each run in random order with every CPU core busy. With fixed order (`-p no:randomly`) and no load it passed 12 of 12 runs. (Operationally observed)
- A standalone measurement in this environment showed the first `httpx.AsyncClient` construction in a process taking about 105 ms, and later ones about 9 ms. (Operationally observed)

### Verification results (2026-12-22, issue-to-plan)

- Reproduced deterministically: with a 100 ms delay injected into `httpx.AsyncClient.__init__`, 2 of 36 tests fail (`test_a_non_legacy_body_with_the_capability_names_its_last_state`, `test_a_prerequisite_only_body_names_the_capability_as_absent`).
- Correction: both use `_timeout_reason` (the 687 site), not the 717 site.
- The other timeout-path tests at the five sites pass under the delay only vacuously: the loop body never runs.
- Better approach (recommended): drive the deadline with the existing `_FakeClock` instead of a larger real deadline. A larger deadline costs real time in each test and conflicts with the run-time acceptance criterion.

## Problem
- The tests call `HttpServerLifecycleManager._health_poll_until_ready` with `deadline=time.monotonic() + 0.05` (lines 549, 639, 687, 717, and 1187 of the test file). (Explicit in code)
- `HealthChecker` (`scripts/agent/http_lifecycle_health_checker.py`) builds the `httpx.AsyncClient` before its `while time.monotonic() < deadline` loop. If that construction alone takes longer than 50 ms, the loop body never runs, no health report is parsed, and the timeout reason lacks the required-capability clause. (Explicit in code)
- The assertion then fails with the reason `did not become healthy within 30s` instead of `... required capability shell.execution absent from the last capability block`. (Verified by test)
- Whether the other four 0.05 s sites fail the same way is `Needs confirmation`; only the 717-line site was observed failing. The mechanism applies to all five.

## Reason for Change
- A flaky test lowers trust in the validation gates and cost time in this session (a flowrev003 run stalled on diagnosing it).
- Nothing makes the fix urgent; it affects only test reliability, not production behavior.

## Implementation Intent
- Make the deadline in these tests large enough that client construction cannot consume it, while keeping the polling interval small so the tests stay fast. The tests already shorten `HEALTH_POLL_INTERVAL_SEC`, so a longer deadline should not lengthen a passing run.
- Keep the production health-poll loop unchanged. Do not reorder client construction or change its semantics for the sake of a test.
- Prefer one shared constant or helper in the test module over five separate edits of the literal, so the value has one owner.

## Target Files or Areas
- `tests/agent/test_http_lifecycle_health_check.py` (the five `deadline=time.monotonic() + 0.05` sites; classes `TestReportBasedReadiness`, `TestTimeoutReasonNamesTheRequiredCapability`, `TestHealthPathTerminationWindow`)
- `scripts/agent/http_lifecycle_health_checker.py` (read only, to confirm the mechanism)

## Required Changes
- Confirm for each of the five sites whether the first-client cost can make the loop skip its body.
- Replace the 0.05 s deadline in the affected tests with a value that is robust to a 100 ms or longer first-client construction.
- If a test's intent is to hit the timeout path quickly, make it still reach the timeout path (for example by an always-failing or non-ready response), not by relying on a tiny deadline.

## Constraints
- Test-only change; no production behavior change.
- The suite uses `pytest-randomly` and `pytest-xdist` (as seen in `select_cycle_tests` output), so the result must hold under random order and parallel workers.
- Do not add real sleeps that noticeably lengthen the suite (see the testwait001 plan's intent).

## Acceptance Criteria
- Run the five affected tests (or the test class set) at least 30 times in random order with every CPU core busy; zero failures.
- The same loop on a worktree at `a8a8c98eb` still reproduces failures (this confirms the loop is a valid detector).
- `uv run pytest tests/agent/test_http_lifecycle_health_check.py -q` passes and its run time does not grow by more than a second or two.
- mypy, ruff, and `uv run python tools/run_validation_gates.py` report no new finding.

## Testing Expectations
- Regression: the stress loop in Acceptance Criteria, run before and after the change.
- Unit: the existing tests in the file, unchanged in intent.
- Type and lint checks per `rules/toolchain.md`.

## Documentation Impact
Not required: no behavior or contract in `docs/` changes.

## Out of Scope
- Changing `_health_poll_until_ready` or `HealthChecker` production behavior.
- Other flaky tests in the repository.
- The flowrev003 plan's pending deployment hand-off step.

## Dependencies
- N/A: none. The related archived plans `plans/done/20261219-092618_testflaky002_parallel-run-flakes.md` and `plans/done/20261220-195736_testwait001_slow-test-real-waits.md` set precedent for deterministic waits in tests but are completed.

## Unresolved Questions
- `不明`: whether the other four 0.05 s sites are also flaky (only one was observed failing).
- `不明`: whether the 105 ms first-construction cost is the same on the CI runner as on this WSL2 host.

## AI Implementation Instruction
- Change only the test module named above; do not touch production code.
- Keep the change minimal: one shared deadline value, no unrelated test edits.
- Verify with the stress loop before and after, and report the failure counts.
- Stop and report if the mechanism is not confirmed for a site, rather than guessing.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/done/20261221-222726_flowrev003_divergent-subprocess-lifecycle.md
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261222-191705
- **Related target files**: `tests/agent/test_http_lifecycle_health_check.py`, `scripts/agent/http_lifecycle_health_checker.py`
