# Stop four skipped MCP tool tests from waiting 15 s each in setup

## Priority
Medium

## Summary
`tests/mcp_servers/file/test_mcp_tools_validation.py` starts a server subprocess in a function-scoped fixture and waits up to 15 s for health. Four parametrized cases wait the full time and are then skipped. Start each server once and skip fast.

## Background
Found while running the issue -> plan -> implementation workflow (memo2 batch of 2026-12-23). Measurements were taken on the same host on 2026-12-23 (`Operationally observed`). `uv run pytest tests/mcp_servers -n logical --durations=25` finished in 95 s with `5037 passed, 4 skipped`. The slowest setups were four cases of this file at 15.50 s, 15.34 s, 15.30 s and 15.05 s (`test_v1_tools_returns_expected_tools[shell]`, `test_v1_tools_each_has_name_and_description[cicd]` and `[shell]`, `test_v1_tools_returns_expected_tools[cicd]`) (`Operationally observed`). The fixture is `mcp_server` (function scope, `_wait_for_health(..., timeout=15.0)`, then `pytest.skip`) (`Explicit in code`). The reason the `shell` and `cicd` servers do not become healthy in this run is `Needs confirmation`.

## Problem
Each case pays the startup wait, and an unhealthy server is retried for every parametrized test that uses it, so about 60 s of worker time is spent on tests that cannot run.

## Reason for Change
The slowest part of the MCP test run is an avoidable wait, and the repeated skip hides a possible environment or configuration problem.

## Implementation Intent
Share one server process per parametrized server across the tests of a module, and remember a failed start so the later tests skip immediately. Find out why `shell` and `cicd` are not healthy here and report it (fix it only if it is a test setup defect).

## Target Files or Areas
- `tests/mcp_servers/file/test_mcp_tools_validation.py`

## Required Changes
- Give the fixture module scope per server, or cache the start result per server key.
- Skip immediately when the first start failed.
- Shorten the health wait only if the evidence shows 15 s is not needed for servers that do start.
- Record the reason for the unhealthy `shell` and `cicd` starts.

## Constraints
The tests must keep terminating every subprocess they start (`_terminate_process`), and must keep the port-in-use skip. Do not touch a running production instance.

## Acceptance Criteria
- A run of the file shows no setup over 5 s for a server that cannot start.
- Every started subprocess is reaped at module end (the existing reaping assertion still holds).
- The number of passed and skipped tests of the file does not change without an explained cause.

## Testing Expectations
- `uv run pytest tests/mcp_servers/file/test_mcp_tools_validation.py -q --durations=10` before and after, with the times recorded.
- `uv run pytest tests/mcp_servers -n logical -q` passes.

## Documentation Impact
Not required.

## Out of Scope
- Fixing the servers themselves.
- Changing other MCP test files.

## Dependencies
N/A: none

## Unresolved Questions
Why the `shell` and `cicd` servers do not become healthy in this run (missing dependency, token, or port) is unknown.

## AI Implementation Instruction
Keep the change inside the test file. Never terminate processes you did not start.

## Verification Results
Checked against the source on 2026-12-23. Where a line here differs from the text above, this section applies.

- Confirmed: four setups of 15.2 to 15.5 s; the file took 63.7 s with 3 passed and 4 skipped.
- Resolved: both servers exit with code 1 about 1 s after start, and the fixture never checks `proc.poll()`. `shell` stops because `firejail` is not in `PATH`; `cicd` stops at the security posture gate (`server.github_credential:auth_token_missing`). Both are host conditions, not test setup defects (`tests/conftest.py` already sets the MCP tokens).
- Decided: stop waiting when the process has exited and put the last stderr line in the skip message. Module scope and a start cache are not needed. Do not add a dummy GitHub credential.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-174401
- **Related target files**: tests/mcp_servers/file/test_mcp_tools_validation.py
