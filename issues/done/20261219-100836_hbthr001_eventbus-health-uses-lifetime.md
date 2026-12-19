# Event Bus /health degraded classification uses lifetime histogram averages

## Priority
Medium

## Summary
`scripts/eventbus/health_route.py` decides the `lock_wait_high` and `query_duration_high` degraded reasons from `get_histogram_avg`, which averages every observation since process start. Replace the lifetime average with a windowed measurement so `/health` reports the current database-lock state instead of the process history.

## Background
- `get_histogram_avg` (`scripts/eventbus/route_helpers.py`) sums the `_sum` and `_count` samples of a `prometheus_client.Histogram` and returns `sum / count`: a process-lifetime average.
- `health_route.py` adds `lock_wait_high` when `lock_wait_avg > 0.01` seconds and `query_duration_high` when `query_dur_avg > 0.05` seconds; both reasons enter `degraded_reasons` and produce HTTP 503 (capacity-only degraded reasons keep readiness true, per ADR-006 INV-22).
- The Frozen testflaky002 Plan (`plans/20261219-092618_testflaky002_parallel-run-flakes.md`) fixes only the test-side symptom with an autouse metrics-reset fixture and explicitly leaves the production lifetime-average design unchanged (its UNK-02 routes that decision here).

## Problem
Because the averages are cumulative over the whole process lifetime:
- A transient lock-contention burst permanently raises the average; under low traffic new samples never dilute it, so `/health` can report `lock_wait_high` or `query_duration_high` (503) for hours after the database is healthy again.
- Conversely, a long healthy history dilutes fresh degradation, delaying detection of an ongoing contention problem.
- Prometheus histograms are designed for windowed consumption (`rate()`-style differences of the cumulative samples); computing an in-process lifetime average inside the endpoint inverts that contract.

## Reason for Change
The Event Bus is core infrastructure and `/health` is the operational signal; persistent false-degraded readings and slow true-degraded readings directly mislead monitoring and incident decisions. The test-side fix is already Frozen and implemented via its Plan, so the remaining open item is the production design decision this Issue files.

## Implementation Intent
Measure a windowed average instead of the lifetime average. Options to be evaluated in the Plan:
- Rate-based window: keep the last `(sum, count, monotonic_time)` snapshot per histogram in process state and derive `delta_sum / delta_count` between successive `/health` reads.
- Bounded sliding window (for example 60 seconds) backed by an explicit in-process sample buffer, since `prometheus_client.Histogram` cannot expose raw past observations.
- Replace the average-based reasons with a contention-rate signal built on `eventbus_db_lock_contention_total` differences over the window.

## Target Files or Areas
- `scripts/eventbus/route_helpers.py` (`get_histogram_avg` and its replacement)
- `scripts/eventbus/health_route.py` (reason classification)
- `tests/eventbus/` (health-route and helper tests)
- `docs/24_eventbus/` (health endpoint documentation)

## Required Changes
- Introduce a windowed average measurement for `eventbus_db_lock_wait_time_seconds` and `eventbus_db_query_duration_seconds` used by `/health`.
- Keep the response schema stable: same reason strings, same 503 and readiness semantics.
- Add unit tests for both directions: burst-then-quiet returns healthy within one window; sustained above-threshold load is reported within one window.
- Document the window definition and first-read behavior in the Event Bus health documentation.

## Constraints
- `/health` must stay cheap and lock-free for these reasons: in-process metric reads only, no additional DB access.
- No new external dependencies: `prometheus_client` public API plus in-process state only.
- New in-process state must be resettable the same way the Frozen testflaky002 `tests/eventbus/conftest.py` fixture resets collectors, so that Plan's flake fix is not reintroduced.
- Do not change the threshold constants (0.01 / 0.05) in this Issue.
- `/metrics` exposition stays standard cumulative output; only the in-endpoint decision changes.

## Acceptance Criteria
- A test records a contention burst, advances past one window with quiet traffic, then samples `/health` and expects HTTP 200 without `lock_wait_high` or `query_duration_high`.
- A test with sustained above-threshold observations expects HTTP 503 with the matching reason within one window.
- All existing `tests/eventbus/` health tests pass; `lint-imports`, ruff, and mypy pass.
- The Event Bus health documentation states the window semantics explicitly.

## Testing Expectations
Unit tests in `tests/eventbus/` for the windowed helper and for end-to-end `/health` behavior in both directions; regression coverage that runs alongside the testflaky002 autouse fixture semantics; full lint/type gate on the changed files.

## Documentation Impact
`docs/24_eventbus/` health endpoint section: document the window semantics, recovery behavior, and first-read rule; note the replaced lifetime-average behavior as an operational change. Update ADR-006 INV-22 wording only if the semantics of the capacity-only 503 change.

## Out of Scope
- Threshold value changes (0.01 / 0.05).
- Capacity guard (SHARED-006) and all other `/health` reasons.
- `/metrics` exposition format changes.
- The test-side fixes already Frozen in the testflaky002 Plan.

## Dependencies
No hard dependency; the Plan must coordinate with the Frozen testflaky002 Plan's `tests/eventbus/conftest.py` fixture and metric-reset semantics to avoid test conflicts.

## Unresolved Questions
- Window length, and first-read behavior before a baseline snapshot exists (report healthy, or defer one read?).
- Whether to also expose the windowed average as a new metric for external monitoring.

## AI Implementation Instruction
Keep the window state inside `scripts/eventbus/` only; do not change `/metrics` output or the threshold constants; keep reason strings stable; ensure any new in-process state is reset-safe for tests and does not hold unbounded history.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261219-092618_testflaky002_parallel-run-flakes.md` (UNK-02 routed here as a follow-up)
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261219-100836
- **Related target files**: `scripts/eventbus/route_helpers.py`, `scripts/eventbus/health_route.py`, `tests/eventbus/`, `docs/24_eventbus/`
