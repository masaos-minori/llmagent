## Goal

Confirm that `scripts/eventbus/route_helpers.py` reaches the health route through the conftest's per-test reset exactly as documented, so the window path stays a recorded risk rather than the cause of the reported failures (REQ-001, REQ-002).

## Scope
**Release unit**: N/A: not part of a release unit

Frozen row 6 of `plans/20261220-151913_ebhealth001_eventbus-health-tests-do-not-supply-the-free-disk-measurement.md`: Verify only, no change. This document records the verification; it modifies nothing.

## Assumptions

- Step 3a re-checked the row against current source: the collectors at `scripts/eventbus/route_helpers.py:19-30`, `_window_state` at `:34`, `get_window_avg` at `:56-76` (baseline read at `:69`, write at `:70`), `reset_window_state` at `:79-85`, and the observation sites at `:183-195`. No citation correction was needed for this row.
- The per-test reset is `tests/eventbus/conftest.py:37`, which the row-1 fixture sits beside; the row-1 fixture adds no window-state change, so the first `/health` read in a single-read test still returns no window value.
- Import-layer contract unchanged, re-measured in this cycle: `eventbus.route_helpers` fan-in 10, fan-out 2 (`eventbus.broker`, `eventbus.db_conn`), no cycle touching the module, and `eventbus.health_route` fan-in 1 with `route_helpers` among its five out-edges (`tools/scan_import_graph.py`); the test-side fixture adds no import edge.
- `tests/eventbus/test_eventbus_route_helpers_metrics.py` imports the conftest module-level helper at `:129`, `:143`, `:161`, so the helper at `tests/eventbus/conftest.py:18` must stay module-level and unchanged (REQ-002, REQ-006).
- Report-only citation-drift findings are recorded in the Plan's Assumptions.

## Design decisions

- A verify-only row changes nothing; the gate proves the recorded decision is consistent with the source.
- The load-dependent behavior stays a risk, not a change: the Plan records no window-path modification, and the reported assertion shapes (an extra `free_disk_low`) cannot come from the window gates.

## Alternatives considered

N/A: resetting or widening the window state in this module is closed by the Plan (REQ-001, REQ-007); the conftest reset already covers it and the issue's acceptance criteria do not ask for more.

## Implementation
### Target file
`scripts/eventbus/route_helpers.py`

### Procedure
Confirm the five cited parts stay unchanged: the collectors at `:19-30`, `_window_state` at `:34`, `get_window_avg` at `:56-76`, `reset_window_state` at `:79-85`, the observation sites at `:183-195`. No edit.

### Method
Read the cited lines and run the helper tests plus the eventbus selection; run the import-layer gate; no edit.

### Details
Lightweight row: verification only, no code change. The row-1 fixture must not reorder or replace the conftest's autouse reset, because the helper tests depend on the per-test baseline and on the module-level registration helper the control file imports.

## Compatibility considerations

No contract change: the window helper's behavior and the health response shape stay as documented, so `Documentation Impact` is None.

## Security considerations

N/A: verification; the module reads no production path, and tests keep `/opt/llm` paths closed through `tests/conftest.py` (REQ-005).

## Rollback considerations

N/A: no change.

## Validation plan

- `PYTHONPATH=scripts uv run lint-imports` — no new edge, no cycle.
- `uv run pytest tests/eventbus/test_eventbus_route_helpers_metrics.py -p no:randomly` — green with the new fixture present (the interop control).
- `uv run pytest tests/eventbus/ -p no:randomly` and the two seeded default-selection runs with `tools/compare_test_baseline.py` on the second junitxml (REQ-006, REQ-007).
- No gate is selected for this file because it is unchanged; the Plan's gate run covers the changed test files only (REQ-007).

## Completion criteria

The helper passes unchanged against the changed tests, which confirms the recorded cause: the reported failures came from the free-disk read the tests never supplied, not from the window path.

## Out of Scope

`tests/eventbus/conftest.py` (row 1), the added pin (row 2), the two verify-only test files (rows 3 and 4), `scripts/eventbus/health_route.py` (row 5), `config/eventbus.toml` gates and timeouts, the known-failures baseline, and the mdq failures filed as `mdqcap001`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Verify the collectors, window state, helper, reset, and observation sites are unchanged (REQ-001) | Completed | — | — | no edit no edit; citations confirmed against current source: collectors :19-30, _window_state :34, get_window_avg :56-76 (baseline read :69, write :70, first call returns None at :71), reset_window_state :79-85, observation sites :183-195; the per-test reset is the conftest autouse fixture at :37, which the row-1 fixture does not touch. Re-run demonstration: after reset_window_state the first get_window_avg returns None, so a single-read test such as test_two_clients_different_db cannot inherit a window value; the load path stays a recorded risk, not the cause |
| 2 | Run `lint-imports`, the helper control, and the eventbus selection (REQ-002, REQ-006) | Completed | — | — | test-only change elsewhere cycle 2026-12-20: the interop control tests/eventbus/test_eventbus_route_helpers_metrics.py stayed green with the new fixture (its :129, :143, :161 re-registration calls unchanged); whole eventbus selection green (747 passed), seeded runs 4711 and 20202 green, baseline 0 known failures; scan_import_graph reports eventbus.route_helpers fan-in 10 fan-out 2, no cycle, unchanged; the fixture changes no window or registry state, it only patches shutil.disk_usage; no gate applies to an unchanged file |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker; UNK-01, UNK-02, UNK-04 are non-blocking | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | N/A: no separate Unknown or Risk issue filed | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001` (the recorded cause decision), `REQ-002` (the fixture that supplies the free-disk input)
- **Source issue**: `issues/20261220-110414_ebhealth001_eventbus-health-flaky.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261220-151913_ebhealth001_eventbus-health-tests-do-not-supply-the-free-disk-measurement.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-155531
- **Related target files**: `scripts/eventbus/route_helpers.py`
