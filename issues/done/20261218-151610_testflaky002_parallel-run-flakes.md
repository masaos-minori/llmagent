# Stop intermittent test failures in parallel full-suite runs

## Priority
Medium

## Summary
Three tests failed in `tools/select_cycle_tests.py` full runs (`-n logical`) on 2026-12-18 and passed when run alone or with their module: investigate and remove the order or load dependence.

## Background
Two runs of the full suite on this host, with no change to the code under test:
- Run 1: 2 failed, 20069 passed. `tests/eventbus/test_eventbus_subscribe.py::test_health_ok` (assert 503) and `tests/eventbus/test_eventbus_slow_consumer.py::TestSlowConsumer::test_health_reports_slow_consumer_count`. Run together as two files they failed once and passed on the next two runs.
- Run 2: 1 failed, 20083 passed. `tests/mcp_servers/git/test_mcp_git.py::test_check_repo_path_equivalence`; it passed alone twice and with its whole module.
An earlier note in the work history also lists `tests/eventbus/test_eventbus_app_isolation.py::test_two_clients_different_db` as flaky and unregistered.

## Problem
The health tests expect a healthy status but receive 503, which suggests a startup or timing race (a subprocess or event loop not ready); the git test depends on state outside the test (path equivalence on the host or a shared temporary directory). A random failure in a full run costs a retry and hides real regressions.

## Reason for Change
The suite runs in parallel for every cycle; flakes train readers to ignore red runs.

## Implementation Intent
Reproduce with repeated parallel runs, find the shared resource or timing assumption of each test, and make the test deterministic (wait on readiness, isolate the directory) without relaxing what it asserts. Register any test that cannot be fixed now in the repository's flaky-test mechanism, if one exists.

## Target Files or Areas
- `tests/eventbus/test_eventbus_subscribe.py`
- `tests/eventbus/test_eventbus_slow_consumer.py`
- `tests/mcp_servers/git/test_mcp_git.py`
- `tests/eventbus/test_eventbus_app_isolation.py`
- Production code only if a test exposes a real readiness defect: Unknown until reproduced.

## Required Changes
- Reproduce each failure (loop the files under `-n logical`, with and without load).
- Fix the cause in the test or, if it is a product race, report it as a separate issue.
- Record the root cause per test in the Plan or the commit message.

## Constraints
- MUST NOT weaken or delete an assertion, skip, or xfail the tests.
- Tests must not touch the production `/opt/llm`.

## Acceptance Criteria
- Ten consecutive full parallel runs on this host show none of the four tests failing.
- Each fixed test still fails when the behavior it checks is broken.

## Testing Expectations
Regression: repeated parallel runs of the four files; `uv run python tools/select_cycle_tests.py` for the full suite.

## Documentation Impact
None.

## Out of Scope
- Other tests; CI configuration changes.

## Dependencies
N/A: none

## Unresolved Questions
- Whether CI also shows these failures: unknown (CI results were not checked).
- Whether a flaky-test registry exists in this repository: unknown.

## AI Implementation Instruction
Find root causes before editing; keep assertions intact; report any production defect separately.

## Traceability
- **Workflow phase**: manually filed
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261218-151610
- **Related target files**: `tests/eventbus/test_eventbus_subscribe.py`, `tests/eventbus/test_eventbus_slow_consumer.py`, `tests/mcp_servers/git/test_mcp_git.py`, `tests/eventbus/test_eventbus_app_isolation.py`
