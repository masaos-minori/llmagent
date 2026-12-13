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
  (`tests/mcp_servers/mdq/test_mdq_search_cancellation.py:48`, `84`, `244`), which is 12.00 s per
  statement, plus the drain wait asserted against `DRAIN_INTERVAL_SEC` (5.0 s,
  `scripts/mcp_servers/mdq/search.py:53`). The assertion window is
  `drain - 0.5 <= waited <= drain + 1.0`, so the caller's wait itself is already at its contract
  minimum.
- Single-node measurement at HEAD `2722c6160` on the same host, 2026-12-12:
  `uv run pytest "tests/mcp_servers/mdq/test_mdq_search_cancellation.py::TestStopEventAndBoundedDrain::test_caller_waits_for_the_worker_inside_the_bounded_drain" -p no:randomly --durations=10 -q`
  → 1 passed, exit 0; 60.80 s call, 0.36 s setup, 0.02 s teardown, 61.32 s total. So the cost is
  inside the call, not fixture construction, and 48.8 s of the 60.80 s is above the single-statement
  floor of 12.00 s plus the 5.0 s drain, which means more than one stand-in statement runs in the
  measured flow — the count needs the single-node trace.
- The same module's sibling tests use `scope.polls = 30` or `1`
  (`tests/mcp_servers/mdq/test_mdq_search_cancellation.py:222`, `266`, `275`, `302`, `326`), so the
  1200-poll stand-in is specific to this test.
- `pytest-randomly` is installed (`pyproject.toml:64`), so a single-node comparison needs
  `-p no:randomly`. The module is `contract`-marked (`tests/mcp_servers/mdq/test_mdq_search_cancellation.py:46`),
  so its assertions are traceable to a requirement source; the fail-first note in its docstring
  (`tests/mcp_servers/mdq/test_mdq_search_cancellation.py:9-13`) records the state as of 20261128 and
  is historical — the node passes at HEAD. `pytest-benchmark` disables itself under xdist
  (`pyproject.toml:155`).

## Problem
One test costs about 14% of the whole suite's wall time, and only about a quarter of it is explained
by the stand-in's single-statement polling floor, so most of the cost is not explained by the contract
it asserts and a reader cannot tell whether it is a necessary wait or test construction overhead.

## Reason for Change
The suite cost is now measured, and the single-node measurement shows the cost is in the call rather
than in fixtures, so the controllable part can be separated from the contract-mandated part. Only the
controllable part is worth fixing.

## Implementation Intent
Count the stand-in statements the measured flow executes, then reduce the simulated poll count or the
poll interval only if the handler-not-firing condition the test depends on still holds; report the
remaining time as the contract's cost if it cannot be reduced.

## Target Files or Areas
- `tests/mcp_servers/mdq/test_mdq_search_cancellation.py`
- `scripts/mcp_servers/mdq/search.py` (`DRAIN_INTERVAL_SEC`, only if the drain interval itself is in
  question)

## Required Changes
- Record the single-node measurement already taken at `2722c6160`: 60.80 s call / 0.36 s setup /
  0.02 s teardown, 1 passed, exit 0, with the command above.
- Count how many stand-in `execute()` calls the measured flow runs, so the 48.8 s above the
  single-statement floor is attributed to statement count rather than to an unexplained wait.
- If the polling loop is the controllable part, lower `scope.polls` or `POLL_INTERVAL_SEC` to the
  smallest values that still keep the handler unobserved for this case, and record the new wall time.
- If no part is controllable, record the test as contract-bound in the suite timing statement
  (`rules/toolchain.md` section 6) rather than changing it.

## Constraints
- Do not weaken the assertion: the test must still measure the caller's wait, not the worker's, as its
  comment states (`tests/mcp_servers/mdq/test_mdq_search_cancellation.py:248-249`).
- The drain interval is a production constant with its own contract (`scripts/mcp_servers/mdq/search.py:216`,
  `225`); do not change it to make the test faster.
- The assertion window `drain - 0.5 <= waited <= drain + 1.0` bounds how far the interval may shrink,
  and `assert 0 < drain <= 10.0` (`tests/mcp_servers/mdq/test_mdq_search_cancellation.py:241`) bounds
  it from below, so the stand-in must still run longer than the drain interval.
- Keep the module's `contract` marker and its requirement citation
  (`tests/mcp_servers/mdq/test_mdq_search_cancellation.py:46`); do not turn it into a
  `characterization` test.
- No marker changes: `characterization` and `benchmark` markers carry their own policy
  (`pyproject.toml:153`, `155`).

## Acceptance Criteria
- The single-node measurement is recorded with commands and exit codes, against the 60.94 s full-suite
  baseline and the 60.80 s single-node value at `2722c6160`.
- The unattributed portion is attributed to the stand-in statement count, or recorded as
  contract-bound with the reason.
- If reduced, the test still asserts the same contract and the recorded wall time is lower on the same
  host and date.
- `uv run pytest tests/mcp_servers/mdq/test_mdq_search_cancellation.py -q` stays green (the node passes
  at `2722c6160`, exit 0) and `uv run python tools/run_validation_gates.py` exits 0.

## Testing Expectations
- The existing test is the test; no new test is added unless the stand-in's parameters become
  configurable, in which case pin the minimum poll count so the handler condition cannot be lost.
- Re-run the full suite with `--durations=25` once and record whether this node left the top five.

## Documentation Impact
- `rules/toolchain.md` section 6 timing statement: the recorded value for this test, or the statement
  that it is contract-bound.
- `docs/*.md`: `N/A: no docs document suite timings`; the module docstring's fail-first note is the
  only existing record (`tests/mcp_servers/mdq/test_mdq_search_cancellation.py:9-13`).

## Out of Scope
- The `benchmark` measurement rows (`tests/mcp_servers/mdq/test_mdq_benchmark.py`), whose cost is the
  measurement itself and whose thresholds are a separate owner decision.
- Production cancellation behaviour itself.

## Dependencies
- N/A: none.

## Unresolved Questions
- Resolved by measurement: the cost is not fixture construction, because single-node setup is 0.36 s.
- How many stand-in `execute()` calls the measured flow runs (`不明`; the count is the first task of
  this Issue), which decides whether the 48.8 s above the single-statement floor is reducible.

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
