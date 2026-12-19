## Goal

Add end-to-end tests for both directions through the endpoint: a burst followed by a quiet window
reports 200 without the two window reasons, and sustained above-threshold observations report 503
with the matching reason within one window (`REQ-008`, `T-002`, `T-003`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `tests/eventbus/test_eventbus_health.py` — two new tests inside `TestHealth`
  (line 262).
- Out of scope: the helper (row 1), the endpoint (row 2), the helper unit tests (row 3), and the
  reset fixture (row 5).

## Assumptions

- Observations are injected with fixed values, so the window result is deterministic rather than
  timing dependent (`T-002`).
- Each `/health` read performs its own database read through `run_with_db_lock`, which records one
  observation in both histograms. On an uncontended local test database that observation is far
  below `0.01` and `0.05`, so a window with no injected observation averages near zero and adds no
  reason; the tests assert reason absence, not an exact window value. This is the boundary the
  determinism argument depends on, and it is why the tests use the same fixtures as the existing
  health tests rather than a mocked endpoint.
- The function-scoped reset fixture (row 5) makes the first read of each test establish a fresh
  baseline, so the tests do not depend on execution order (`AC-006`).

## Design decisions

- Put the tests in `TestHealth`, the class that already owns the endpoint assertions, so the two
  window tests sit next to the metrics assertions they must not break.
- Assert readiness and liveness explicitly, because a capacity-only reason is 503 with readiness
  true (`scripts/eventbus/health_route.py` line 73), which is the semantics `T-003` must not change.

## Alternatives considered

- Asserting through the helper instead of the endpoint: rejected, `AC-003` and `AC-004` are
  behaviour-level criteria proven through the endpoint.

## Implementation
### Target file
`tests/eventbus/test_eventbus_health.py`

### Procedure
1. Add `test_burst_then_quiet_window_clears_within_one_window` (new) to `TestHealth`
   (`tests/eventbus/test_eventbus_health.py` line 262).
2. Add `test_sustained_above_threshold_reports_within_one_window` (new) to the same class.

### Method
Both tests use the existing `client` fixture (line 24).

```python
    def test_burst_then_quiet_window_clears_within_one_window(
        self, client: TestClient
    ) -> None:
        """Burst inside one window is detected, a quiet window clears it (AC-003)."""
        import eventbus.route_helpers as rh

        client.get("/health")                      # first read establishes the baseline
        rh._db_lock_wait_time.observe(0.02)
        resp = client.get("/health")
        assert resp.status_code == 503
        assert "lock_wait_high" in resp.json()["degraded_reasons"]

        resp = client.get("/health")               # no observation added in this window
        assert resp.status_code == 200
        reasons = resp.json()["degraded_reasons"]
        assert "lock_wait_high" not in reasons
        assert "query_duration_high" not in reasons
```

```python
    def test_sustained_above_threshold_reports_within_one_window(
        self, client: TestClient
    ) -> None:
        """Sustained observations are reported within one window, readiness stays true (AC-004)."""
        import eventbus.route_helpers as rh

        client.get("/health")
        rh._db_query_duration.observe(0.06)
        resp = client.get("/health")
        body = resp.json()
        assert resp.status_code == 503
        assert "query_duration_high" in body["degraded_reasons"]
        assert body["liveness"] is True
        assert body["readiness"] is True
```

### Details
- No `patch(` call is added, so `uv run python tools/check_mock_patch_targets.py` stays clear.
- Keep the assertion style of the file (`resp.json()["degraded_reasons"]`), and keep the `#` comments
  that name the window each read belongs to.

## Compatibility considerations

The existing tests in this file stay unchanged and must still pass, including
`test_health_endpoint_metrics_accessible` (line 392), the graceful-degradation test (lines
405-426), and `test_new_degraded_reasons_do_not_change_liveness_or_readiness` (line 486)
(`AC-005`). `uv run python tools/check_test_taxonomy.py` stays clean: no new module and no new
marker.

## Security considerations

N/A: no external input.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run pytest tests/eventbus/test_eventbus_health.py -q` — new tests pass, existing tests
  unaffected (`AC-003`, `AC-004`, `AC-005`).
- `uv run pytest tests/eventbus -q` and `uv run pytest tests/eventbus -n logical -q` — green in
  both modes (`AC-006`).
- `uv run ruff format --check tests/eventbus/test_eventbus_health.py`, `uv run ruff check
  tests/eventbus/test_eventbus_health.py`, `uv run mypy tests/eventbus/test_eventbus_health.py` —
  clean.
- New-line coverage reaches 90 percent against the recorded 98.08 percent baseline (`AC-010`).

## Completion criteria

- `AC-003`, `AC-004`, `AC-005`, `AC-006` hold through the endpoint in both execution modes.

## Out of Scope

- The helper unit tests (row 3); the autouse reset fixture (row 5); the endpoint implementation
  (row 2).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the two window tests to `TestHealth` | Pending | — | — | `REQ-008`, `T-002`, `T-003` |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | targeted pytest in both modes, ruff, mypy, taxonomy, patch targets, coverage |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-008`, `REQ-005` (both directions proven through the endpoint; the existing health tests pass unchanged)
- **Source issue**: issues/done/20261219-100836_hbthr001_eventbus-health-uses-lifetime.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-145930_hbthr001_eventbus-health-uses-lifetime.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-154421
- **Related target files**: `tests/eventbus/test_eventbus_health.py`
