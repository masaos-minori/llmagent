## Goal

Replace the lifetime-average helper get_histogram_avg with a windowed-average helper, the
collector-keyed snapshot state, and `reset_window_state()`, so a read reports the average of the
observations added since the previous read of that collector (`REQ-001`, `REQ-002`, `REQ-003`).

## Scope
**Release unit**: window-semantics-contract

- In scope: `scripts/eventbus/route_helpers.py` — the import, the module-level window state,
  the sample-total reader, the windowed helper, and `reset_window_state()`.
- Out of scope: the caller `scripts/eventbus/health_route.py` (row 2); the tests (rows 3, 4, 5);
  the generated reference row and the committed manifest (rows 7, 8).

## Assumptions

- `Histogram.clear()` does not remove samples in `prometheus-client` 0.26.0, so the window is the
  difference between two cumulative reads rather than a cleared buffer (`REQ-003`).
- `Histogram` instances accept weak-reference keys (`__slots__` is empty, checked in this cycle
  with `weakref.ref` and a `WeakKeyDictionary` insertion), so identity keying works.
- `import time` is at line 5, not line 4 as the Plan's evidence cell states (corrected in the
  Plan). The read-interval window needs no timestamp because its boundary is the read itself;
  `time` stays used by `run_with_db_lock` (`scripts/eventbus/route_helpers.py` line 145).
- No test calls get_histogram_avg directly, so removing it has no test-consumer fallout beyond
  the new tests (Plan's dependency graphing, rechecked in this cycle). Rechecked in the execution
  cycle: `grep -rn "get_histogram_avg" tests/` returns no match, so the claim holds and an interim
  reading of it during this cycle was wrong. The only consumer is `scripts/eventbus/health_route.py`
  line 30 (row 2), so row 1's targeted tests can be validated with row 3's new tests only.

## Design decisions

- Keep the exception fallback at `0.0` and return `None` only for "no window value" (first read,
  empty window), so `AC-002`'s two cases stay distinguishable and the caller can report `0.0` in
  the `metrics` block on the first read (`REQ-003`).
- Split the sample-total reader into a private helper so the windowed helper stays at or below the
  recorded `B(8)` radon complexity (`rules/toolchain.md` section on predictable fallout).

## Alternatives considered

- Keying the state by metric name: rejected, it keeps a baseline across a fresh-collector
  replacement and reintroduces cross-test contamination (Plan Decision D4).
- A bounded sliding buffer fed by the observation path: rejected in Plan Decision D1 (memory grows
  with traffic and needs its own bound).

## Implementation
### Target file
`scripts/eventbus/route_helpers.py`

### Procedure
1. Add `from weakref import WeakKeyDictionary` (new) to the import block, lines 3-6.
2. After the collectors block (`scripts/eventbus/route_helpers.py` lines 18-29), add
   `_window_state` (new), a `WeakKeyDictionary[Histogram, tuple[float, int]]`.
3. Replace the function at lines 32-51 with `_histogram_totals` (new) and `get_window_avg` (new);
   add `reset_window_state` (new) after them.

### Method
```python
_window_state: WeakKeyDictionary[Histogram, tuple[float, int]] = WeakKeyDictionary()


def _histogram_totals(hist: Histogram) -> tuple[float, int] | None:
    """Cumulative `_sum` and `_count` for a Histogram via the public API.

    Returns None when the collector reports no samples.
    """
    metrics = list(hist.collect())
    if not metrics:
        return None
    total_sum = 0.0
    total_count = 0
    for metric in metrics:
        for sample in metric.samples:
            if sample.name.endswith("_sum"):
                total_sum += sample.value
            elif sample.name.endswith("_count"):
                total_count += int(sample.value)
    return total_sum, total_count


def get_window_avg(hist: Histogram) -> float | None:
    """Return the average observation added since the previous read of ``hist``.

    Returns None when no window value exists: the first read stores the baseline, and a
    window with no new observation has no average. Returns 0.0 when the public API is
    unavailable, which is the fallback the replaced lifetime-average helper had.
    """
    try:
        totals = _histogram_totals(hist)
    except (AttributeError, TypeError, ZeroDivisionError, ValueError):
        return 0.0
    if totals is None:
        return None
    baseline = _window_state.get(hist)
    _window_state[hist] = totals
    if baseline is None:
        return None
    delta_count = totals[1] - baseline[1]
    if delta_count == 0:
        return None
    return (totals[0] - baseline[0]) / delta_count


def reset_window_state() -> None:
    """Clear every window baseline so the next read starts a new window.

    Tests reset through the autouse fixture in tests/eventbus/conftest.py so no test
    classifies from another test's window.
    """
    _window_state.clear()
```

### Details
- The state holds data only; it owns no lock (`REQ-007`).
- Keep the existing exception tuple so the fallback behaviour of the replaced function is not
  narrowed. Corrected in the execution cycle: the Method code as first written omitted
  `ZeroDivisionError` (present in the current source at line 50) and contradicted this bullet;
  it is restored in the Method above. The error is unreachable in the new control flow because
  the division is guarded by the `delta_count == 0` check, but the tuple is kept un-narrowed.
- Corrected in the execution cycle: each new function needs a complete single-line docstring summary,
  because `tools/generate_reference_table.py` renders the manifest `summary` from the first docstring
  line. The Method as first written had `reset_window_state`'s summary running over two lines, which
  made the committed summary read as a truncated sentence ("... autouse fixture in"), and
  `get_window_avg`'s body named get_histogram_avg, a symbol this row removes, so the reference was
  stale in the committed code. Both docstrings are written in the landed form above.

## Compatibility considerations

- `scripts/eventbus/health_route.py` line 30 is the only consumer, updated by row 2 in the same
  release unit.
- `docs/24_eventbus/eventbus_08_reference_api.md` line 139 is the generated reference row,
  regenerated by row 7.
- The committed manifest entry for get_histogram_avg in `registry/manifests/eventbus_api.yaml` is
  regenerated by row 8.
- `vulture --min-confidence 80` reports nothing after the change, so no unused helper remains. No test
  pins the fixture or collector inventory of this module.

## Security considerations

No external input. The state is in-process and bounded by live collectors because weak keys drop
entries when a collector is garbage collected.

## Rollback considerations

Revert the commit together with rows 2, 7, and 8, the release unit.

## Validation plan

- `uv run pytest tests/eventbus/test_eventbus_route_helpers_metrics.py -q` — first read stores the
  baseline, second read returns the delta average, empty window returns no value, the exception
  path returns `0.0`, `reset_window_state()` clears the state (`AC-001`, `AC-002`).
- `uv run ruff format --check scripts/eventbus/route_helpers.py`, `uv run ruff check
  scripts/eventbus/route_helpers.py`, `uv run mypy scripts/eventbus/route_helpers.py` — clean
  (`AC-007`).
- `uv run lint-imports` — 10 contracts kept, 0 broken (`AC-007`).
- `uv run python tools/check_module_size.py` — 6281 B against the 32768 B gate.
- `uv run python tools/check_docstrings.py` — read-only check after touching `scripts/`.
- `uv run radon cc scripts/eventbus/route_helpers.py -s` — the windowed helper stays at or below
  `B(8)`.
- New-line coverage reaches the `rules/toolchain.md` section 7 threshold of 90 percent against the
  recorded 95.51 percent baseline (`AC-010`).

## Completion criteria

- `AC-001`, `AC-002`: the helper contract holds through the tests in row 3.
- `AC-011`: no database access, no lock, no mutex in the changed path.
- `AC-012`: the three collectors keep their cumulative output and the metrics handler reads no
  window state.

## Out of Scope

- The endpoint classification and the first-read rule (row 2); the tests (rows 3, 4, 5); the
  reference row and manifest (rows 7, 8); a new metric for external monitoring (`UNK-03`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the lifetime helper with the windowed helper, state, and reset function | Completed | 2026-12-19 | 2026-12-19 | `REQ-001`, `REQ-002`, `REQ-003`; import at line 7, state after the collectors block, `_histogram_totals` + `get_window_avg` + `reset_window_state` replace the old function |
| 2 | Add or update tests per Validation plan | N/A | — | 2026-12-19 | the tests are row 3's own document; `grep -rn "get_histogram_avg" tests/` finds no test consumer, so nothing in this file's tests breaks from the removal |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-19 | 2026-12-19 | ruff format/check clean; `mypy` clean on this file; radon: `get_window_avg` A(5), `_histogram_totals` B(6), both at or below B(8); module size gate OK (6281 B → grew); `check_docstrings.py` OK; docstrings corrected to the single-line-summary form named in Details |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | 2026-12-19 | rows 6, 7, 8 hold the documentation |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003` (replace the lifetime helper with the windowed helper, collector-keyed state, and reset; the first read establishes the baseline)
- **Source issue**: issues/done/20261219-100836_hbthr001_eventbus-health-uses-lifetime.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-145930_hbthr001_eventbus-health-uses-lifetime.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-154421
- **Related target files**: `scripts/eventbus/route_helpers.py`
