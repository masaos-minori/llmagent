## Goal

Confirm that `tests/eventbus/test_eventbus_phase1.py::test_health_returns_ok` becomes host-independent through the shared conftest fixture without any change in this file (REQ-003, REQ-006).

## Scope
**Release unit**: N/A: not part of a release unit

Frozen row 3 of `plans/20261220-151913_ebhealth001_eventbus-health-tests-do-not-supply-the-free-disk-measurement.md`: Verify only, no change. This document records the verification; it modifies nothing.

## Assumptions

- Step 3a re-checked the row against current source: the test is at `tests/eventbus/test_eventbus_phase1.py:50` and the healthy-status assertion at `:52` (`assert r.status_code == 200`), which the Plan names as unchanged (REQ-003).
- The test's `client` fixture (`tests/eventbus/test_eventbus_phase1.py:17`) builds `EventBusConfig` with `db_path` under `tmp_path` (`:23`), so the health route's `shutil.disk_usage` reads the test root rather than a supplied value; the file itself supplies no band, which is why the reported `assert 503 == 200` appeared, and the autouse free-disk fixture defined in row 1 (`tests/eventbus/conftest.py`, the row-1 document `implementations/20261220-155531_01_tests_eventbus_conftest.py.md`) is what makes this test host-independent.
- Report-only citation-drift findings are recorded in the Plan's Assumptions, including `degraded_reasons` attributed to this row's status-code assertion.

## Design decisions

- A verify-only row changes nothing; the gate proves the recorded decision is consistent with the source.
- The change belongs to the conftest row: a per-test patch here would leave the other two files host-dependent, which is the shape the Plan closed.

## Alternatives considered

N/A: patching `shutil.disk_usage` inside this test is closed by the Plan (REQ-002); the shared fixture is the single source for the three files.

## Implementation
### Target file
`tests/eventbus/test_eventbus_phase1.py`

### Procedure
Confirm the two cited parts stay unchanged: the test at `:50` and the `200` assertion at `:52`. No edit.

### Method
Read the cited lines and run the file with the fixture from row 1 in place; no edit.

### Details
Lightweight row: verification only, no code change. The assertion must not be relaxed to accept `503` (REQ-003, REQ-007).

## Compatibility considerations

The file stays inside the default selection the Plan's validation runs, and the whole `tests/eventbus/` selection must stay green because the fixture it now depends on lives in the shared conftest.

## Security considerations

N/A: verification; the test writes no production path and binds no port (REQ-005).

## Rollback considerations

N/A: no change.

## Validation plan

- `uv run pytest tests/eventbus/test_eventbus_phase1.py -p no:randomly` — green with the fixture in place.
- `uv run pytest tests/eventbus/ -p no:randomly` and the two seeded default-selection runs, with `tools/compare_test_baseline.py` on the second junitxml reporting no unbaselined eventbus failure (REQ-006, REQ-007).
- No gate is selected for this file because it is unchanged; the Plan's gate run covers the changed test files only (REQ-007).

## Completion criteria

The test passes with the reading supplied by the fixture, which confirms the recorded cause: the assertion read a measurement this file never supplied.

## Out of Scope

`tests/eventbus/conftest.py` (row 1), the added pin (row 2), the other verify-only rows, `config/eventbus.toml` gates and timeouts, the known-failures baseline, and the mdq failures filed as `mdqcap001`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Verify the test and its `200` assertion are unchanged (REQ-003) | Completed | — | — | no edit no edit; citations confirmed against current source: test at :50, the 200 assertion at :52, client fixture at :17, db_path under tmp_path at :23; the file supplies no free-disk band, which is the recorded gap |
| 2 | Run the file with the fixture in place, then the eventbus selection and the seeded full runs (REQ-006) | Completed | — | — | test-only change elsewhere cycle 2026-12-20: file green with the fixture in place; test_health_returns_ok green under a below-gate host condition (300 MB stand-in) because the supplied reading decides the level, and red with the fixture removed under the same condition (assert 503 == 200), which confirms the file is host-independent only through the shared fixture; whole eventbus selection green (747 passed), seeded runs 4711 and 20202 green, baseline 0 known failures; no gate applies to an unchanged file |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker; UNK-01 and UNK-02 are non-blocking | — | — |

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
- **Related target files**: `tests/eventbus/test_eventbus_phase1.py`
