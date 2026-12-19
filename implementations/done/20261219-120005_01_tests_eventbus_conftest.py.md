## Goal
Add an autouse function-scoped `_reset_db_health_metrics` (new) fixture that replaces the three process-global DB metric collectors with freshly registered objects before every test in `tests/eventbus/`, rebinding both modules that hold the names, so healthy-status `/health` assertions no longer see earlier tests' samples (`REQ-001`, `REQ-002`).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- The file is 87 lines today: the helper `_ensure_route_helpers_metrics_registered` sits at lines 18-34 and the autouse fixtures at lines 37, 55, and 77; the helper and the three existing fixtures stay unchanged.
- The collector names, metric names, and documentation strings to copy are `scripts/eventbus/route_helpers.py` lines 18-29: `_db_lock_wait_time` / `eventbus_db_lock_wait_time_seconds` / "Time spent waiting for database lock", `_db_query_duration` / `eventbus_db_query_duration_seconds` / "Duration of database queries while holding lock", `_db_lock_contention` / `eventbus_db_lock_contention_total` / "Number of database lock contention events".
- `tests/eventbus/test_eventbus_route_helpers_metrics.py` unregisters every collector in its own fixture (its `REGISTRY._collector_to_names` loop at line 116) and calls the helper mid-test; both flows stay compatible because the helper re-registers whatever the `route_helpers` attributes currently hold and this fixture re-establishes fresh objects at the start of every following test.

- The Plan's Evidence revision `988211d88` was re-verified 2026-12-19: all 13 evidence files are unchanged since that revision, and every cited line number in this document was re-confirmed at HEAD the same day.
- `prometheus_client` auto-registers a collector into the default `REGISTRY` when the `Histogram`/`Counter` is constructed, so the reset flow unregisters the old collectors first, then constructs the fresh ones; calling `REGISTRY.register` on a just-constructed collector would raise `ValueError` (duplicate metric name).
- `Histogram.clear()` does not remove samples in the pinned prometheus-client (Plan Step 2 scratch probe), so resetting means fresh objects, not clearing.

## Design decisions
- Unregister each old collector first (when it is in `REGISTRY._collector_to_names`), then construct the fresh collector, which auto-registers under the freed metric name, then `setattr` the fresh object on `eventbus.route_helpers` and `eventbus.health_route`; never call `REGISTRY.register` on the just-constructed object.
- Import both `eventbus` modules inside the fixture body so the fixture never raises at collection time and always rebinds live module attributes.
- Verification correction (Step 3a, 2026-12-19): the import block must be ordered `import eventbus...` then `from prometheus_client import REGISTRY, Counter, Histogram`, because `ruff check --select I` treats the installed `eventbus` package as third-party and sorts the names `REGISTRY, Counter, Histogram`; the order drafted in the Plan raised `I001` in a scratch probe, so Details now holds the passing form.
- Verification correction (Step 4 run, 2026-12-19): the drafted loop constructed all three collectors before unregistering anything, so `prometheus_client` raised `DuplicateTimeseries` at fixture setup and every test in `tests/eventbus/` errored (739 errors on the first run). Details now unregisters all three old collectors in a first loop, then constructs the fresh ones, then rebinds both modules, which is the order this document's Design already required.

- Reset with fresh collectors, not clearing or threshold patching: each fresh `Histogram`/`Counter` is constructed with the same metric name and documentation strings as the module-level originals, and the fresh objects are bound into both `eventbus.route_helpers` and `eventbus.health_route` because `health_route.py` imported the three names directly (lines 23-25) and `run_with_db_lock` resolves `route_helpers` module globals at call time.
- Only scheduling guards change in the property test: `deadline=None` and `derandomize=True` replace Hypothesis's per-example wall-clock deadline and random draw; the `@given` strategies, property body, and assertion stay byte-identical (`REQ-005`).

## Alternatives considered
- Same-object `Histogram.clear()`: refused — a scratch probe shows samples unchanged in this pinned prometheus-client, so averages are not reset.
- Rebinding only `eventbus.route_helpers`: refused — the scratch probe restored 200 only after `health_route` was rebound too.
- Session- or module-scoped reset, or wiping the whole registry per test: refused — contamination would still cross tests inside the scope, and a registry wipe breaks the registration flow `tests/eventbus/test_eventbus_route_helpers_metrics.py` relies on.

## Implementation
### Target file
`tests/eventbus/conftest.py`

### Procedure
1. Insert the fixture in Details above the `_reset_db_conn_state` fixture; keep the helper, the three existing fixtures, and the imports unchanged.
2. Run `uv run pytest tests/eventbus -q` and `uv run pytest tests/eventbus -n logical -q`; all tests pass, with `tests/eventbus/test_eventbus_route_helpers_metrics.py` and `tests/eventbus/test_eventbus_health.py` green in both modes (AC-3).

### Method
One new autouse fixture added to an existing conftest; no existing fixture or helper is edited.

### Details
```
# Before:
@pytest.fixture(autouse=True)
def _reset_db_conn_state() -> Generator[None]:
# After:
@pytest.fixture(autouse=True)
def _reset_db_health_metrics() -> None:
    """Replace the process-global DB metric collectors before every test.

    route_helpers.py holds _db_lock_wait_time, _db_query_duration, and
    _db_lock_contention at module level, run_with_db_lock() observes samples
    into them for every eventbus test on the worker, and health_route.py
    503s when their since-registration averages pass 0.01 s / 0.05 s; fresh
    registered collectors rebound into both modules keep each test's
    healthy-status /health assertion independent of earlier tests' samples
    (Plan testflaky002, REQ-001). Unregister first, then construct:
    prometheus_client auto-registers the new collector under the freed name.
    """
    import eventbus.health_route as health_route
    import eventbus.route_helpers as route_helpers
    from prometheus_client import REGISTRY, Counter, Histogram

    collector_attrs = (
        "_db_lock_wait_time",
        "_db_query_duration",
        "_db_lock_contention",
    )
    for attr_name in collector_attrs:
        old = getattr(route_helpers, attr_name)
        if old in REGISTRY._collector_to_names:
            REGISTRY.unregister(old)

    fresh_collectors = (
        Histogram(
            "eventbus_db_lock_wait_time_seconds",
            "Time spent waiting for database lock",
        ),
        Histogram(
            "eventbus_db_query_duration_seconds",
            "Duration of database queries while holding lock",
        ),
        Counter(
            "eventbus_db_lock_contention_total",
            "Number of database lock contention events",
        ),
    )
    for attr_name, fresh in zip(collector_attrs, fresh_collectors, strict=True):
        setattr(route_helpers, attr_name, fresh)
        setattr(health_route, attr_name, fresh)


@pytest.fixture(autouse=True)
def _reset_db_conn_state() -> Generator[None]:
```

## Compatibility considerations
N/A: tests-only change; the `scripts/` consumers of the three collector names are `route_helpers.py` and `health_route.py`, and both stay consistent with the rebound objects (`REQ-005` forbids any `scripts/` edit).

## Security considerations
N/A: test-fixture wording only; no production code, secret, or `/opt/llm` path is touched.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/eventbus -q` and `uv run pytest tests/eventbus -n logical -q` exit 0 (AC-3).
- `rg -n "def _reset_db_health_metrics" tests/eventbus/conftest.py`: exactly one fixture definition matches; `rg -n "_ensure_route_helpers_metrics_registered|_reset_db_conn_state|_reset_auth_state|_fast_sse_poll" tests/eventbus/conftest.py` shows all existing helpers and fixtures intact (AC-2, `REQ-005`).
- `uv run ruff format --check`, `uv run ruff check`, and `uv run mypy` report no findings on this file (AC-4).
- `git diff tests/eventbus/conftest.py` shows only the added fixture (AC-4).
- The ten-run filtered full-suite loop of AC-1 and the AC-2 mutation probes are Plan step 3, run after both target documents' step 1; they are not this document's gate.

## Completion criteria
The fixture is in place above `_reset_db_conn_state`, the helper and existing fixtures are unchanged, the eventbus package is green in serial and parallel mode, and the static checks report no findings on this file.

## Out of Scope

Every file except this document's Target file; `scripts/eventbus/route_helpers.py` and `scripts/eventbus/health_route.py` (read-only evidence, `REQ-005`); the assertions of the four flaky tests; every other test; `tools/known_test_failures_baseline.txt`; CI configuration; the health endpoint's since-process-start averaging design (Plan UNK-02).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the `_reset_db_health_metrics` (new) fixture per Implementation > Details | Completed | 20261219-141809 | 20261219-142245 | `REQ-001`, `REQ-002` Files: tests/eventbus/conftest.py 87 -> 133 lines; only the new fixture added. First draft failed (DuplicateTimeseries, 739 errors); Details corrected to unregister-then-construct order before re-implementing, per the Design decision |
| 2 | Run the eventbus package serial and parallel plus the static checks | Completed | — | 20261219-142245 | AC-3, AC-4 2:pytest tests/eventbus -q: 739 passed; -n logical: 739 passed; ruff format/check and mypy clean; rg shows the new fixture once and all existing helpers/fixtures intact |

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
- **Requirement ID**: `REQ-001` (autouse metric reset fixture)
- **Source issue**: issues/20261218-151610_testflaky002_parallel-run-flakes.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-092618_testflaky002_parallel-run-flakes.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-120005
- **Related target files**: `tests/eventbus/conftest.py`
