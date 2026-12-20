## Goal

Confirm that `tests/eventbus/test_eventbus_app_isolation.py::TestAppStateIsolation::test_two_clients_different_db` becomes host-independent through the shared conftest fixture without any change in this file, and that it stays the control showing the single-read window path cannot explain the reported set (REQ-003, REQ-006).

## Scope
**Release unit**: N/A: not part of a release unit

Frozen row 4 of `plans/20261220-151913_ebhealth001_eventbus-health-tests-do-not-supply-the-free-disk-measurement.md`: Verify only, no change. This document records the verification; it modifies nothing.

## Assumptions

- Step 3a re-checked the row against current source: the test is at `tests/eventbus/test_eventbus_app_isolation.py:47` and the two `200` assertions at `:56` and `:63`, which the Plan names as unchanged (REQ-003).
- The two clients use per-test configurations with paths under `tmp_path`, so the health route's `shutil.disk_usage` reads the test root; the file supplies no free-disk band, and the autouse fixture from row 1 (`tests/eventbus/conftest.py`, the row-1 document `implementations/20261220-155531_01_tests_eventbus_conftest.py.md`) is what makes the test host-independent.
- The control argument holds as recorded: the autouse `_reset_window_state` fixture (`tests/eventbus/conftest.py:37`) clears the window baseline before each test, so a single `/health` read in this test cannot gain `lock_wait_high` from an earlier test (`scripts/eventbus/route_helpers.py:56-76`, gates at `scripts/eventbus/health_route.py:192-195`). The load path stays a risk, not the recorded cause (`UNK-02`).
- Report-only citation-drift findings are recorded in the Plan's Assumptions, including `degraded_reasons` attributed to this row's status-code assertions.

## Design decisions

- A verify-only row changes nothing; the gate proves the recorded decision is consistent with the source.
- No change is made to the window path here, because the Plan records it as a risk; the fixture row supplies only the free-disk input.

## Alternatives considered

N/A: adding a window-state pin in this file is closed by the Plan (REQ-001, REQ-007); this row's role is the control, not a new assertion.

## Implementation
### Target file
`tests/eventbus/test_eventbus_app_isolation.py`

### Procedure
Confirm the three cited parts stay unchanged: the test at `:47` and the two `200` assertions at `:56` and `:63`. No edit.

### Method
Read the cited lines and run the file with the row-1 fixture in place; no edit.

### Details
Lightweight row: verification only, no code change. The assertions must not be relaxed to accept `503` (REQ-003, REQ-007).

## Compatibility considerations

The file stays inside the default selection the Plan's validation runs, and the whole `tests/eventbus/` selection must stay green because the fixture it now depends on lives in the shared conftest.

## Security considerations

N/A: verification; the test writes no production path and binds no port (REQ-005).

## Rollback considerations

N/A: no change.

## Validation plan

- `uv run pytest tests/eventbus/test_eventbus_app_isolation.py -p no:randomly` — green with the fixture in place.
- `uv run pytest tests/eventbus/ -p no:randomly` and the two seeded default-selection runs, with `tools/compare_test_baseline.py` on the second junitxml reporting no unbaselined eventbus failure (REQ-006, REQ-007).
- No gate is selected for this file because it is unchanged; the Plan's gate run covers the changed test files only (REQ-007).

## Completion criteria

The test passes with the reading supplied by the fixture, which confirms the recorded cause and keeps the control that the reported set cannot come from the window path.

## Out of Scope

`tests/eventbus/conftest.py` (row 1), the added pin (row 2), the other verify-only rows, `scripts/eventbus/route_helpers.py`'s load path (recorded as a risk), `config/eventbus.toml` gates and timeouts, the known-failures baseline, and the mdq failures filed as `mdqcap001`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Verify the test and its two `200` assertions are unchanged (REQ-003) | Completed | — | — | no edit no edit; citations confirmed against current source: test at :47, the two 200 assertions at :56 and :63; the two clients use per-test configurations under tmp_path, so the route reads the test root; the file supplies no free-disk band, which is the recorded gap. It stays the control showing the single-read window path cannot explain the reported set: the first /health read in a single-read test returns no window value (scripts/eventbus/route_helpers.py:69-71, first call returns None), so no lock_wait_high reason can come from an earlier test |
| 2 | Run the file with the fixture in place, then the eventbus selection and the seeded full runs (REQ-006) | Completed | — | — | test-only change elsewhere cycle 2026-12-20: file green with the fixture in place; test_two_clients_different_db green under the below-gate host condition (300 MB stand-in) and red with the fixture removed under the same condition, which confirms the file is host-independent only through the shared fixture; whole eventbus selection green (747 passed), seeded runs 4711 and 20202 green, baseline 0 known failures; no gate applies to an unchanged file |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker; UNK-01, UNK-02 are non-blocking | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | N/A: no separate Unknown or Risk issue filed | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-003` (assertions unchanged), `REQ-006` (reproduction and baseline)
- **Source issue**: `issues/20261220-110414_ebhealth001_eventbus-health-flaky.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261220-151913_ebhealth001_eventbus-health-tests-do-not-supply-the-free-disk-measurement.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-155531
- **Related target files**: `tests/eventbus/test_eventbus_app_isolation.py`
