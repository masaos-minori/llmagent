## Goal

Confirm that `scripts/eventbus/health_route.py` classifies, composes reasons, and flips readiness exactly as ADR-006 Decision Detail 20 / INV-22 document, so the recorded cause stays a test-fixture gap rather than an endpoint defect (REQ-001).

## Scope
**Release unit**: N/A: not part of a release unit

Frozen row 5 of `plans/20261220-151913_ebhealth001_eventbus-health-tests-do-not-supply-the-free-disk-measurement.md`: Verify only, no change. This document records the verification; it modifies nothing.

## Assumptions

- Step 3a re-checked the row against current source: the classification helper `_signal_level` is at `scripts/eventbus/health_route.py:86-105` with the low-water direction for free disk, the window gates at `:192-195`, the free-disk measurement at `:229-233` with the `except OSError` branch at `:232-233`, the reason composition at `:317-319`, and the readiness rule at `:324-330`. No citation correction was needed for this row.
- The demonstration confirmed the path behaves as documented: with a supplied reading below the configured gate the route reports `free_disk_low`, a 503, and `readiness` true at the warning level; with a supplied reading above the gate it reports `ok` with no reason; an unmeasurable read reports `ok`.
- Import-layer contract unchanged, re-measured in this cycle: `eventbus.health_route` fan-in 1, fan-out 5 (`eventbus.auth`, `eventbus.db_conn`, `eventbus.dlq_repo`, `eventbus.retention`, `eventbus.route_helpers`), no cycle touching the module (`tools/scan_import_graph.py`); the test-side fixture adds no import edge.
- Report-only citation-drift findings are recorded in the Plan's Assumptions.

## Design decisions

- A verify-only row changes nothing; the gate proves the recorded decision is consistent with the source.
- The free-disk input belongs to the test side (row 1): the route must keep performing its own measurement, including the `OSError` branch, because that branch is the documented contract the health test pins (`tests/eventbus/test_eventbus_health.py:817`).

## Alternatives considered

N/A: injecting a per-request measurement into the route, or changing the gates in `config/eventbus.toml` (`:70-71`), is closed by the Plan (REQ-001, REQ-007).

## Implementation
### Target file
`scripts/eventbus/health_route.py`

### Procedure
Confirm the five cited parts stay unchanged: `_signal_level` at `:86-105`, the window gates at `:192-195`, the `shutil.disk_usage` read and its `OSError` branch at `:229-233`, the reason composition at `:317-319`, the readiness rule at `:324-330`. No edit.

### Method
Read the cited lines and run the signal family plus the added pin and the unmeasurable test; run the import-layer gate; no edit.

### Details
Lightweight row: verification only, no code change. The row-1 fixture patches `shutil.disk_usage` at the module level, so the route's own call site is the consumer; nothing in this module has to change for the fixture to work.

## Compatibility considerations

The health response shape the tests read (`signals`, `degraded_reasons`, `readiness`, `liveness`) is unchanged, so no documentation or contract change is required; `Documentation Impact` is None and ADR-006 Decision Detail 20 / INV-22 match the code as verified.

## Security considerations

N/A: verification; the module continues to read only the path its configuration gives it, and tests keep `/opt/llm` paths closed through `tests/conftest.py` (REQ-005).

## Rollback considerations

N/A: no change.

## Validation plan

- `PYTHONPATH=scripts uv run lint-imports` — no new edge, no cycle.
- `uv run pytest tests/eventbus/test_eventbus_health.py -p no:randomly` — the signal family, the added pin, and `test_free_disk_unmeasurable_reads_ok` stay green.
- No gate is selected for this file because it is unchanged; the Plan's gate run covers the changed test files only (REQ-007).

## Completion criteria

The classification, composition, and readiness rule pass unchanged against the changed tests, which confirms the recorded cause: the endpoint behaved as documented and the tests lacked their own input.

## Out of Scope

`tests/eventbus/conftest.py` (row 1), the added pin (row 2), the two verify-only test files (rows 3 and 4), `scripts/eventbus/route_helpers.py` (row 6), `config/eventbus.toml` gates and timeouts, the known-failures baseline, and the mdq failures filed as `mdqcap001`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Verify the classification, composition, readiness rule, and the unmeasurable branch (REQ-001) | Completed | — | — | no edit no edit; citations confirmed against current source: _signal_level :86-105 with the low_water direction (less free disk is worse, so warning sits above critical), window gates :192-195, free-disk read :229-233 with the except OSError branch at :232-233, reason composition :317-319, readiness rule :324-330 (only a critical disk shortage or a retention-invariant failure flips it), gates from config/eventbus.toml:70-71 = EventBusConfig defaults :149-150 (warning 512, critical 128). Re-run demonstration through _signal_level: 900 MB -> ok no reason readiness true, 300 MB -> warning with free_disk_low in the exact list and readiness still true, 100 MB -> critical which flips readiness; a failing read leaves free_mb None and adds no reason, which is what test_free_disk_unmeasurable_reads_ok asserts and it stayed green with the fixture present (its own patch applies after the fixture) |
| 2 | Run `lint-imports` and the signal family plus the pin (REQ-006) | Completed | — | — | test-only change elsewhere cycle 2026-12-20: lint-imports 10 contracts kept 0 broken; scan_import_graph reports eventbus.health_route fan-in 1 fan-out 5, no cycle touching the module, unchanged from the evidence revision; test_eventbus_health.py green (48 passed) including the signal family, the added pin, and the unmeasurable case; whole eventbus selection green (747 passed), seeded runs 4711 and 20202 green, baseline 0 known failures; no gate applies to an unchanged file (the mypy gate scope scripts/, tests/eventbus, tools is clean at 713 source files) |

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
- **Requirement ID**: `REQ-001` (the recorded cause decision with the injection demonstration as evidence)
- **Source issue**: `issues/20261220-110414_ebhealth001_eventbus-health-flaky.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261220-151913_ebhealth001_eventbus-health-tests-do-not-supply-the-free-disk-measurement.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-155531
- **Related target files**: `scripts/eventbus/health_route.py`
