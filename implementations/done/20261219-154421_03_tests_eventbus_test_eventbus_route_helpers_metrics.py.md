## Goal

Add unit tests for the windowed helper: the first read establishes the baseline and returns no
window value, the second read returns the delta average, an empty window returns no window value,
the exception path still yields `0.0`, and `reset_window_state()` clears the state (`REQ-008`,
`T-001`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `tests/eventbus/test_eventbus_route_helpers_metrics.py` — one new test class and five
  new tests.
- Out of scope: the helper implementation (row 1); the reset fixture (row 5); the endpoint tests
  (row 4).

## Assumptions

- Observations are injected with fixed values through `Histogram.observe()`, so the window result
  is deterministic and not timing dependent (`T-002`'s determinism requirement applies here in the
  same way).
- `mypy` covers `tests/eventbus` (`pyproject.toml` line 131), so the exception-path case is written
  as `monkeypatch.setattr` on a real collector instance rather than as an untyped stub object.
- `tests/eventbus/test_eventbus_route_helpers_metrics.py` line 116 unregisters every collector after
  each test, so each new test starts with the house registration call.
- That call is `_ensure_route_helpers_metrics_registered()` from `tests/eventbus/conftest.py` line 18,
  the pattern the existing tests follow.

## Design decisions

- Keep the tests in one new class so the file's class-per-concern structure stays readable, and the
  existing `TestRunWithDbLockMetrics` class at line 123 is not touched.
- No `patch(` call is added: patching an instance attribute keeps
  `uv run python tools/check_mock_patch_targets.py` clear.

## Alternatives considered

- Asserting through the registry counters instead of the helper: rejected, `AC-001` and `AC-002` are
  statements about the helper's return value.

## Implementation
### Target file
`tests/eventbus/test_eventbus_route_helpers_metrics.py`

### Procedure
1. Add `TestWindowAverage` (new) after `TestRunWithDbLockMetrics` (line 123). In the cycle the class
   body was the last class in `tests/eventbus/test_eventbus_route_helpers_metrics.py`, so the new class
   is appended after it at the end of the file, at the start of the appended block.
2. Add `test_first_read_stores_baseline_and_returns_no_window_value` (new).
3. Add `test_second_read_returns_delta_average` (new).
4. Add `test_empty_window_returns_no_window_value` (new).
5. Add `test_unavailable_api_still_returns_zero` (new).
6. Add `test_reset_window_state_clears_baseline` (new).

### Method
Each test imports inside the test body, which is this file's style (`_run_with_lock` at line 56 does
the same), starts with the house registration call, and asserts the helper's return value:
```python
class TestWindowAverage:
    """Windowed-average helper contract (T-001)."""

    def test_first_read_stores_baseline_and_returns_no_window_value(self) -> None:
        from tests.eventbus.conftest import _ensure_route_helpers_metrics_registered

        _ensure_route_helpers_metrics_registered()
        from eventbus.route_helpers import get_window_avg
        import eventbus.route_helpers as rh

        assert get_window_avg(rh._db_query_duration) is None
        rh._db_query_duration.observe(0.02)
        assert get_window_avg(rh._db_query_duration) == pytest.approx(0.02)
```
The exception-path test patches the instance attribute:
```python
    def test_unavailable_api_still_returns_zero(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from tests.eventbus.conftest import _ensure_route_helpers_metrics_registered

        _ensure_route_helpers_metrics_registered()
        from eventbus.route_helpers import get_window_avg
        import eventbus.route_helpers as rh

        def raising() -> list:
            raise AttributeError("public API unavailable")

        monkeypatch.setattr(rh._db_query_duration, "collect", raising)
        assert get_window_avg(rh._db_query_duration) == 0.0
```

### Details
- Docstrings name the acceptance criterion, in the style of the file, for example
  `"""First read establishes the baseline and reports no window value (AC-001)."""`.
- The empty-window test observes nothing between two reads, so the delta count is zero.
- The reset test asserts that after `reset_window_state()` the next read reports no window value,
  which is the behaviour the fixture in row 5 depends on.
- Import `get_window_avg` (new, row 1) and `reset_window_state` (new, row 1) inside each test body,
  which is this file's existing style; do not add a module-level import.
- Corrected in the execution cycle: inside each test body the plain `import eventbus.route_helpers as
  rh` is written before the `from eventbus.route_helpers import ...` line, because ruff's isort rule
  (`I`) orders a plain import ahead of a from-import in the same block; the Method snippet above had
  the reverse order and fails `ruff check`.

## Compatibility considerations

Existing tests in this file are unaffected: they assert sample deltas through `_sample` (line 51)
and do not call the replaced helper. `uv run python tools/check_test_taxonomy.py` stays clean
because no marker or new test module is introduced.

## Security considerations

N/A: no external input; fixed observation values.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run pytest tests/eventbus/test_eventbus_route_helpers_metrics.py -q` — new tests pass,
  existing tests unaffected (`AC-001`, `AC-002`).
- `uv run pytest tests/eventbus -q` and `uv run pytest tests/eventbus -n logical -q` — green in
  both modes with the reset fixture (`AC-006`).
- `uv run ruff format --check tests/eventbus/test_eventbus_route_helpers_metrics.py`,
  `uv run ruff check tests/eventbus/test_eventbus_route_helpers_metrics.py`,
  `uv run mypy tests/eventbus/test_eventbus_route_helpers_metrics.py` — clean.
- `uv run python tools/check_test_taxonomy.py`, `uv run python tools/check_mock_patch_targets.py` —
  exit 0.

## Completion criteria

- `AC-001`, `AC-002` hold for the helper contract; `AC-006` holds in serial and `-n logical` modes.

## Out of Scope

- The helper implementation (row 1); the endpoint tests (row 4); the autouse reset fixture (row 5).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `TestWindowAverage` (new) and the five tests | Completed | 2026-12-19 | 2026-12-19 | `REQ-008`, `T-001`; `TestWindowAverage` appended after `TestRunWithDbLockMetrics`, the last class in the file |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-19 | 2026-12-19 | 10 passed in this file (5 existing + 5 new); `tests/eventbus` green in serial (744) and `-n logical` (744); ruff and `mypy` clean; `check_test_taxonomy.py`, `check_mock_patch_targets.py` no findings |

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
- **Requirement ID**: `REQ-008`, `REQ-001`, `REQ-003` (unit tests prove first read, second read, empty window, and the exception path)
- **Source issue**: issues/done/20261219-100836_hbthr001_eventbus-health-uses-lifetime.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-145930_hbthr001_eventbus-health-uses-lifetime.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-154421
- **Related target files**: `tests/eventbus/test_eventbus_route_helpers_metrics.py`
