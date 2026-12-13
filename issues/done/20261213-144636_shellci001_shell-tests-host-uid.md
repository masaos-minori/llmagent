# Make the shell tests independent of the host user's process count and uid

## Priority
Medium

## Summary
Five tests under `tests/mcp_servers/shell/` fail on a host depending on state of the user that runs the suite: four integration tests fail because the child process they start is limited to 64 tasks for the whole user and cannot fork, and one test fails when the user's uid is 1001 because it hard-codes that uid as a stand-in. The outcome is that these five tests pass whatever the host user's task count and uid are, so the CI `test` job can turn green.

## Background
- Evidence (confirmed, CI log of run 49067118598, `Run tests` step): five shell tests failed: `TestResourceCleanup`, `TestSignalExitAndResourceLimitAttribution`, `TestBoundedPartialOutput` in `tests/mcp_servers/shell/test_subprocess_runner.py`, `TestLeakCheck` in `tests/mcp_servers/shell/test_shell_outcome_mapping.py`, and `TestSingleNormalizedPlan` in `tests/mcp_servers/shell/test_shell_mcp_service.py`. They are separate from the Git config failures of the archived issue `issues/done/20261213-134931_cimcp001_ci-git-config-root.md`, which was fixed in commit `39b320f3e`; they remain after that fix.
- Evidence (confirmed, local run on the development host, user uid 1000): four of the five fail here too when they are selected: `uv run pytest tests/mcp_servers/shell/test_subprocess_runner.py tests/mcp_servers/shell/test_shell_outcome_mapping.py -q -n0` gives 4 failed, 35 passed. The failing tests carry `@pytest.mark.integration`; the documented local run filter (`-m "not integration and not production_paths_allowed and not repo_scan"`, `rules/toolchain.md` section 7) deselects them (33 passed, 6 deselected), so a local full run never shows them, while CI runs every test.
- Evidence (confirmed, direct probe of the runner on this host): `SubprocessRunner(sandbox_backend="none", max_memory_mb=256, exec_uid=None, exec_gid=None).run_subprocess` with `sh -c "printf 'b%.0s' 1 2 3; sleep 30"` returns `termination_kind='nonzero_exit'`, `returncode=2`, `kill_steps=()`, `stderr=b'sh: 1: Cannot fork\n'` instead of a timeout. `scripts/mcp_servers/shell/shell_service_static_helpers.py` sets `RLIMIT_NPROC` to `_MAX_SUBPROCESS_COUNT = 64` in the child (`set_resource_limits`). A bash experiment on this host shows the same effect: with `ulimit -u 64` a child `sh` cannot fork `sleep`, with `ulimit -u 100` it can, while this user holds about 40 tasks at idle. The Linux limit counts the tasks of the whole user, so a test that runs the child as the test user (`exec_uid=None`) depends on how many tasks that user already has.
- Evidence (confirmed, CI log and code): `tests/mcp_servers/shell/test_shell_mcp_service.py:761-762` asserts `plan.uid == 1001` and `plan.uid != os.getuid()`, where 1001 is the uid of the fake passwd entry. On the runner `os.getuid()` is 1001, so the second assertion fails (`assert 1001 != 1001`). On this host the uid is 1000, so it passes. The test comment says the assertion "does not depend on the user the test suite runs as", which the hard-coded value contradicts.

## Problem
- Four integration tests give a different result depending on how many tasks the test user already runs, because the runner applies the production process limit to a child that is not run as a separate user in the tests. They fail here and in CI, and are hidden locally by the marker filter.
- One test passes only when the host user's uid is not the hard-coded 1001.
- Together with the other red jobs, these failures keep the CI `test` job red and hide new regressions.

## Reason for Change
The CI job cannot be read as a regression signal while any test fails for a host reason. The cause is test design, not a product defect in the sandbox, so the fix is bounded to the tests; the integration tests also never run in the documented local filter, so the dependence went unseen until CI.

## Implementation Intent
- Make the child process of the four integration tests independent of the number of tasks of the test user: either run the process limit from the production constant against a controlled test value, or make the tests not need a fork-limited child (one outcome: the tests state which limit they depend on and set a value that holds on any host). Keep the production limit of 64 and the production behavior unchanged.
- Make the uid test use a value that cannot equal the host user's uid (derived from `os.getuid()`, for example one higher than the current and the file's other uids), so the assertion keeps its meaning on any host.
- First reproduce each failure and confirm its cause; the CI cause of the four integration tests is not yet proven (the CI log has no `Cannot fork` text), see Unresolved Questions.

## Target Files or Areas
- `tests/mcp_servers/shell/test_subprocess_runner.py`
- `tests/mcp_servers/shell/test_shell_outcome_mapping.py`
- `tests/mcp_servers/shell/test_shell_mcp_service.py`
- `scripts/mcp_servers/shell/shell_service_static_helpers.py` (read to confirm the limit; a change here is not expected)

## Required Changes
- Reproduce the four integration failures on the development host and on a host with more tasks, and record the observed `returncode` and `stderr` of the child.
- Make those tests set the process limit they need so the result does not depend on the user's task count.
- Replace the hard-coded uid of the fake passwd entry in `TestSingleNormalizedPlan` by a value derived from the running uid, keeping the identity assertions.
- Confirm in a CI run that all five tests pass.

## Constraints
- The production constant `_MAX_SUBPROCESS_COUNT = 64` and the sandbox behavior stay as they are; the fix must not weaken the limit to make a test pass.
- The tests must keep proving what they prove today (bounded partial output, limit attribution, resource cleanup, no leaked process, plan identity).

## Acceptance Criteria
- The four integration tests pass when run with `-n0`, with `-n logical`, and with the user running more than 64 other tasks (for example a loop of background `sleep` processes started before the run).
- `TestSingleNormalizedPlan` passes when `os.getuid()` is 1001 (for example under a patched `os.getuid`) and when it is 1000.
- `uv run pytest tests/mcp_servers/shell -q` passes on the development host.
- After the change is pushed, the CI `test` job shows none of these five failures (checked from the run log).

## Testing Expectations
- Unit and integration tests in the three modules above, run with and without the integration marker.
- A controlled reproduction of a high task count for the limit-dependent tests.
- `uv run ruff format --check`, `uv run ruff check` on the changed files, and `uv run python tools/run_validation_gates.py`.

## Documentation Impact
Documentation update is not expected. If the fix changes how the tests control the process limit, record the rule (intent and boundary) in the Shell MCP test notes, not the implementation details.

## Out of Scope
- Any change to the production process limit or the sandbox behavior of the Shell server.
- The Git config failures (fixed in `39b320f3e`), the `ruff format` failure of two other test files, and the legacy memory surface inventory failures.
- Running the integration tests in the default local filter.

## Dependencies
N/A: none. The sibling check (open issues, in-flight plans, and recent `issues/done/` entries naming the three test modules or the process limit) found only archived work items; none covers these failures.

## Unresolved Questions
- 不明: whether the CI failure of the four integration tests has the same `Cannot fork` cause as the local one. The CI log shows the same assertion text (`'nonzero_exit' == 'timeout'`, `() == ('forced_kill', 'final_wait')`) but no child stderr. A runner user holds many tasks, so the cause is plausible, not confirmed.
- 不明: why `TestResourceCleanup` and `TestLeakCheck` assert on leaked processes under the same limit, and whether they share the cause or only the symptom.
- 不明: whether any other test depends on a host user's task count or uid.

## AI Implementation Instruction
- Reproduce first and record the cause per test before changing any code.
- Change tests only; keep the change minimal and do not rewrite unrelated tests.
- Do not lower or remove the production limit; if a fix needs a change in `scripts/`, stop and report instead.
- If the CI cause differs from the local one, report it as a separate finding.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261213-144636
- **Related target files**: `tests/mcp_servers/shell/test_subprocess_runner.py`, `tests/mcp_servers/shell/test_shell_outcome_mapping.py`, `tests/mcp_servers/shell/test_shell_mcp_service.py`
