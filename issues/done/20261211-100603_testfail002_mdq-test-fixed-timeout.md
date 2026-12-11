# Remove the dependence on a fixed 0.05 s search timeout from the mdq connection-ownership test

## Priority
Low

## Summary
`tests/mcp_servers/mdq/test_mdq_search_cancellation.py::TestConnectionPerSearch::test_search_path_owns_its_connection_through_the_shared_helper` runs a real search under a fixed 0.05 s search timeout. Under a loaded parallel full-suite run the search exceeds that budget and the test fails with `MdqConsistencyError: Search timed out after 0.05s`; run alone it passes. Make the test independent of wall-clock speed so a loaded host does not turn it red.

## Background
- The shared `service` fixture sets `search_timeout_sec` to 0.05 so that the stand-in's simulated long statement times out (`tests/mcp_servers/mdq/test_mdq_search_cancellation.py` lines 133-150; the fixture docstring says the timeout is shorter than the simulated statement) (Explicit in tests).
- The failing test does not exercise the timeout: it counts which connection accessor a normal search uses and asserts `used == []` after `_search(service)` (lines 183-203). It nevertheless inherits the 0.05 s budget from the fixture (Explicit in tests).
- In the full-suite run of 2026-12-11 (`pytest -n logical`, 19116 passed, 2 failed) this test failed with `TimeoutError: search exceeded 0.05s` wrapped in `MdqConsistencyError: Search timed out after 0.05s` (`tests/mcp_servers/mdq/test_mdq_search_cancellation.py:156`, in `_search`) (Operationally observed).
- Run alone, the test passes; the module (8 tests) passed in a standalone run of 69 s (Operationally observed). Only one failure was observed, so the rate is unknown (`不明`).

## Problem
A test that checks connection ownership fails whenever the host is busy enough to stretch a one-row search past 50 ms, so the full suite is intermittently red for a reason unrelated to the code under test.

## Reason for Change
A flaky failure in the default full run hides real regressions and trains reviewers to ignore red suites. The fix is small and local to the test module.

## Implementation Intent
Give this test its own larger search timeout (monkeypatch `search_timeout_sec` after the fixture, as the fixture itself does), while the cancellation tests that need the short timeout keep using it. Do not change production code.

## Target Files or Areas
- `tests/mcp_servers/mdq/test_mdq_search_cancellation.py`

## Required Changes
- In `test_search_path_owns_its_connection_through_the_shared_helper`, set `search_timeout_sec` to a value that a loaded host cannot exceed for a one-row search (for example several seconds) before calling `_search`.
- Check the other tests of `TestConnectionPerSearch` that do not rely on the timeout (for example the ones that only count connections) for the same dependence, and give each the same override when its assertion does not need the short budget.
- Leave the timeout-dependent tests (`TestStopEventAndBoundedDrain`) on the fixture's 0.05 s.

## Constraints
- No file under `scripts/` changes; no production timeout default changes.
- The tests that assert timeout and cancellation behavior must keep the short timeout.
- Do not add sleeps or retries to hide the dependence.

## Acceptance Criteria
- The test passes when the search is artificially delayed by more than 50 ms (for example by patching the accessor to sleep 0.2 s) while its assertions still hold.
- `uv run pytest tests/mcp_servers/mdq/test_mdq_search_cancellation.py -q` passes.
- The timeout-dependent tests are unchanged and still pass.

## Testing Expectations
- Run the module alone and once under `-n logical` with load (for example together with the whole `tests/mcp_servers/mdq` directory).
- Delay-injection check described above, confirming the old test fails and the changed one passes.
- `uv run ruff check` and `uv run ruff format --check` on the file.

## Documentation Impact
N/A: test-only change; no documentation changes.

## Out of Scope
- Production search timeout behavior and the cancellation implementation.
- Other flaky tests of the suite.
- The other failing test of the same full-suite run (`issues/20261211-100603_testfail001_audit-restore-test-host-store.md`).

## Dependencies
- N/A: none. No open Issue or Plan targets this test file.

## Unresolved Questions
- How often the failure occurs under the parallel run (`不明`; one occurrence observed).
- Whether other mdq tests that inherit the fixture's 0.05 s budget without exercising a timeout have the same exposure (`Needs confirmation`).

## AI Implementation Instruction
Edit only `tests/mcp_servers/mdq/test_mdq_search_cancellation.py`. Do not change production code or the fixture's default timeout for the cancellation tests. Run the module before and after and report the commands and exit codes.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261211-100603
- **Related target files**: `tests/mcp_servers/mdq/test_mdq_search_cancellation.py`
