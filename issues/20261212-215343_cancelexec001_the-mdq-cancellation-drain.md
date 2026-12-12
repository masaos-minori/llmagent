# Reduce the measured wait in the mdq bounded-drain cancellation test

## Priority
Low

## Summary
The slowest non-benchmark test in the full suite is the bounded-drain cancellation test, 60.94 s.
Its own construction accounts for about 17 s of that; the rest needs measurement before it can be
reduced. Bring the controllable part down without weakening what the test asserts.

## Background
- Measured 2026-12-12 on a 4-thread Intel N100 host at `b8f2ccf25` with
  `uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not integration and not production_paths_allowed and not repo_scan" --durations=25 -q`:
  60.94 s call time for
  `tests/mcp_servers/mdq/test_mdq_search_cancellation.py::TestStopEventAndBoundedDrain::test_caller_waits_for_the_worker_inside_the_bounded_drain`,
  the second-slowest entry and the slowest entry that is not a `benchmark` measurement row.
  The run reported 22 failed / 19416 passed / 1 skipped in 433.60 s (exit 1).
- The controllable floor of the test is known: the connection stand-in sleeps `POLL_INTERVAL_SEC`
  (0.01 s) per poll and the test sets `scope.polls = 1200`
  (`tests/mcp_servers/mdq/test_mdq_search_cancellation.py:48`, `84`, `235`), which is 12.00 s, plus
  the drain wait asserted against `DRAIN_INTERVAL_SEC` (5.0 s, `scripts/mcp_servers/mdq/search.py:53`).
  The assertion window is `drain - 0.5 <= waited <= drain + 1.0`, so the wait itself is already at its
  contract minimum; 43.94 s of the recorded 60.94 s is not attributed by this Issue.
- The same module's sibling tests use `scope.polls = 30` or `1`
  (`tests/mcp_servers/mdq/test_mdq_search_cancellation.py:213`, `257`, `266`, `293`, `317`), so the
  1200-poll stand-in is specific to this test.
- `pytest-randomly` is installed (`pyproject.toml:64`), so a single-node comparison needs
  `-p no:randomly`; `pytestmark` includes `characterization` and `benchmark`
  (`tests/mcp_servers/mdq/test_mdq_benchmark.py:40`) and `pytest-benchmark` disables itself under
  xdist (`pyproject.toml:155`).

## Problem
One test costs about 14% of the whole suite's wall time, and most of that cost is not explained by
the contract it asserts, so a reader cannot tell whether it is a necessary wait or test construction
overhead.

## Reason for Change
The suite cost is now measured, so the controllable part can be separated from the contract-mandated
part. Only the controllable part is worth fixing.

## Implementation Intent
Measure the single node with `-p no:randomly` to split setup, call, and teardown, then reduce the
stand-in's simulated poll count or the poll interval only if the handler-firing condition the test
depends on still holds; report the remaining time as the contract's cost if it cannot be reduced.

## Target Files or Areas
- `tests/mcp_servers/mdq/test_mdq_search_cancellation.py`
- `scripts/mcp_servers/mdq/search.py` (`DRAIN_INTERVAL_SEC`, only if the drain interval itself is in
  question)

## Required Changes
- Re-measure the single node with
  `uv run pytest "tests/mcp_servers/mdq/test_mdq_search_cancellation.py::TestStopEventAndBoundedDrain::test_caller_waits_for_the_worker_inside_the_bounded_drain" -p no:randomly --durations=10 -q`
  and record setup, call, teardown, commands, and exit codes against the 60.94 s baseline.
- Attribute the unexplained 43.94 s: fixture construction (`service`, `scope`) or the polling loop.
- If the polling loop is the controllable part, lower `scope.polls` or `POLL_INTERVAL_SEC` to the
  smallest values that still keep the handler unobserved for this case, and record the new wall time.
- If no part is controllable, record the test as contract-bound in the suite timing statement
  (`rules/toolchain.md` section 6) rather than changing it.

## Constraints
- Do not weaken the assertion: the test must still measure the caller's wait, not the worker's, as its
  comment states (`tests/mcp_servers/mdq/test_mdq_search_cancellation.py:238-240`).
- The drain interval is a production constant with its own contract (`scripts/mcp_servers/mdq/search.py:216`,
  `225`); do not change it to make the test faster.
- The assertion window `drain - 0.5 <= waited <= drain + 1.0` bounds how far the interval may shrink.
- Keep the module's fail-first characterization status: it is a characterization test, so it must keep
  failing before the production change lands, and it is currently among the 22 baseline failures.
- No marker changes: `characterization` and `benchmark` markers carry their own policy
  (`pyproject.toml:153`, `155`).

## Acceptance Criteria
- The single-node measurement is recorded with commands and exit codes and compared against 60.94 s.
- The unattributed portion is attributed, or recorded as contract-bound with the reason.
- If reduced, the test still asserts the same contract and the recorded wall time is lower on the same
  host and date.
- `uv run pytest tests/mcp_servers/mdq/test_mdq_search_cancellation.py -q` behaves as before and
  `uv run python tools/run_validation_gates.py` exits 0.

## Testing Expectations
- The existing test is the test; no new test is added unless the stand-in's parameters become
  configurable, in which case pin the minimum poll count so the handler condition cannot be lost.
- Re-run the full suite with `--durations=25` once and record whether this node left the top five.

## Documentation Impact
- `rules/toolchain.md` section 6 timing statement: the recorded value for this test, or the statement
  that it is contract-bound.
- `docs/*.md`: `N/A: no docs document suite timings`; the module docstring's fail-first state is the
  only existing record (`tests/mcp_servers/mdq/test_mdq_search_cancellation.py:8-13`).

## Out of Scope
- The `benchmark` measurement rows (`tests/mcp_servers/mdq/test_mdq_benchmark.py`), whose cost is the
  measurement itself and whose thresholds are a separate owner decision.
- Production cancellation behaviour itself.

## Dependencies
- N/A: none.

## Unresolved Questions
- Whether the 43.94 s is fixture construction or the polling loop (`不明`; the single-node measurement
  is the first task of this Issue).
- Whether the handler condition can hold with fewer than 1200 polls (`不明`, needs the measurement).

## AI Implementation Instruction
Measure the single node before changing anything; report commands and exit codes. Do not weaken the
assertion or the fail-first status. Do not change `DRAIN_INTERVAL_SEC`.

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261212-214456_hookperf001_hook-and-suite-timing.md`
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261212-215343
- **Related target files**: `tests/mcp_servers/mdq/test_mdq_search_cancellation.py`, `scripts/mcp_servers/mdq/search.py`
