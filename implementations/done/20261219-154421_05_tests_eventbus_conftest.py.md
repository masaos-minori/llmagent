## Goal

Add an autouse function-scoped fixture that clears the window baseline before each test, so no test
classifies from another test's window (`REQ-006`, `AC-007`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `tests/eventbus/conftest.py` — one new autouse fixture.
- Out of scope: the existing helper at lines 18-34, the four existing autouse fixtures at lines 37,
  83, 101, and 123, and the unexecuted procedure
  `implementations/20261219-120005_01_tests_eventbus_conftest.py.md`.
  Corrected in the execution cycle: this row named three fixtures at lines 37, 55, and 77; the file
  has four autouse fixtures (`_reset_db_health_metrics` 37, `_reset_db_conn_state` 83,
  `_reset_auth_state` 101, `_fast_sse_poll` 123), and lines 55 and 77 are statements inside
  `_reset_db_health_metrics`, not fixture definitions.

## Assumptions

- The fixture is additive and order-independent: it calls `reset_window_state()` (new, row 1) and
  depends on nothing from the testflaky002 procedure, so it is correct before and after that
  procedure is executed (`UNK-04`).
- The existing helper re-registers collectors that a prior test unregistered; registration does not
  reset the window, because the state is keyed by collector identity and the same object can be
  re-registered. That is why an explicit reset is needed.
- `Generator` is already imported at line 5, so no new import is needed at module level; the module
  import stays inside the fixture body, which is this file's style.

## Design decisions

- Reset before the test rather than restore after it, because the first read of a test must
  establish a fresh baseline; the existing fixtures restore prior state after `yield`, and those stay
  unchanged.
- No lock around the state: the window is touched only by the `/health` handler (`REQ-007`).

## Alternatives considered

- Extending the planned reset fixture named by the unexecuted procedure: rejected, that procedure states
  the existing helper and fixtures stay unchanged, and editing it would conflict with that procedure
  (Plan Decision D4).

## Implementation
### Target file
`tests/eventbus/conftest.py`

### Procedure
1. Add `_reset_window_state` (new) after the helper (`tests/eventbus/conftest.py` lines 18-34),
  before the first autouse fixture at line 37 (`_reset_db_health_metrics`; the row named
  `_reset_db_conn_state`, which is at line 83 — corrected in the execution cycle).

### Method
```python
@pytest.fixture(autouse=True)
def _reset_window_state() -> Generator[None]:
    """Clear the windowed-average baseline before each test.

    The window state in scripts/eventbus/route_helpers.py is keyed by collector object, so a
    test that inherits a baseline from a previous test can classify from that window. Resetting
    before the test keeps the first read a fresh baseline in serial and -n logical runs
    (tests/eventbus/conftest.py, AC-006).
    """
    import eventbus.route_helpers as rh

    rh.reset_window_state()
    yield
```

### Details
- Keep the precedent comment at lines 14-15; the new fixture is the fourth `_reset_*` fixture that
  follows that precedent (`_reset_db_health_metrics` 37, `_reset_db_conn_state` 83,
  `_reset_auth_state` 101, then the new `_reset_window_state` after the helper). Corrected in the
  execution cycle: the row said "second", which counted only the fixtures that existed when the
  procedure was written for a smaller file.

## Compatibility considerations

`uv run python tools/check_conftest_integrity.py` covers any `tests/**/conftest*` change; the root
conftest is untouched and the required autouse fixtures stay. No test pins the fixture inventory of
this file.

## Security considerations

N/A: no external input.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run pytest tests/eventbus/test_eventbus_health.py tests/eventbus/test_eventbus_route_helpers_metrics.py -q`
  — green with the fixture in place.
- `uv run pytest tests/eventbus -q` and `uv run pytest tests/eventbus -n logical -q` — both modes
  green, so no order dependence is reintroduced (`AC-006`).
- `uv run python tools/check_conftest_integrity.py` — exit 0.
- `uv run ruff format --check tests/eventbus/conftest.py`, `uv run ruff check
  tests/eventbus/conftest.py`, `uv run mypy tests/eventbus/conftest.py` — clean.

## Completion criteria

- `AC-007` holds: the window state is reset per test, and `AC-006` holds in both execution modes.

## Out of Scope

- The helper (row 1); the tests that depend on the reset (rows 3, 4); the unexecuted testflaky002
  procedure.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the autouse window-reset fixture | Completed | 2026-12-19 | 2026-12-19 | `REQ-006`; landed at line 37, immediately after the helper and before `_reset_db_health_metrics` (now line 51), which is the first of the four autouse fixtures |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-19 | 2026-12-19 | ruff format/check clean; `mypy` clean; `check_conftest_integrity.py` no findings; `tests/eventbus` 744 passed in serial and 744 in `-n logical` (`AC-006`) |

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
- **Requirement ID**: `REQ-006` (per-test window reset through an autouse function-scoped fixture, without changing the existing helper or fixtures)
- **Source issue**: issues/done/20261219-100836_hbthr001_eventbus-health-uses-lifetime.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-145930_hbthr001_eventbus-health-uses-lifetime.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-154421
- **Related target files**: `tests/eventbus/conftest.py`
