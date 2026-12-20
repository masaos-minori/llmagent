## Goal

Add the regression pin that proves the eventbus health assertions classify `free_disk_low` from the reading the conftest fixture supplies, so the result cannot be decided by the host filesystem (REQ-004).

## Scope
**Release unit**: fixture and pin

Frozen row 2 of `plans/20261220-151913_ebhealth001_eventbus-health-tests-do-not-supply-the-free-disk-measurement.md`. One file is modified: this test file, and only the added pin; every existing assertion stays unchanged.

## Assumptions

- Step 3a re-verified the Plan's citations for this row against current source: `client` fixture `:24` (the `port=8015` argument at `:29`, which `TestClient` never binds), `monitoring_client` `:57`, the `_T` pairs `:147-160` with the free-disk band at `:158`, `_enable_retention` `:165`, `TestCapacityRetentionSignals` at `:566`, the healthy-status assertion at `:265`, the exact-list assertion at `:315`, the parametrized free-disk family at `:624`, and `test_free_disk_unmeasurable_reads_ok` at `:817` with its own patch at `:826`. No citation correction was needed for this row; the report-only drift findings are recorded in the Plan's Assumptions.
- The pin's default-config half classifies against the gates `scripts/eventbus/config.py:149-150` declares (warning 512 MB, critical 128 MB), which this Plan does not change (REQ-007).
- The fixture half is mutation-sensitive on the host condition the Issue filed: on a test-root filesystem below the 512 MB gate, the same assertion fails without the conftest fixture, which is the shape the injection demonstration reproduced (`assert 503 == 200`, an extra `free_disk_low` in the exact-list assertions).
- The readiness rule is the documented one: only a critical disk shortage flips readiness (`scripts/eventbus/health_route.py:324-330`), so the warning-level half asserts `readiness is True`.

## Design decisions

- The pin asserts the supplied reading through the shared fixture rather than patching the file's own band: the file already has the controlled pattern for the parametrized family (`:158`), and the gap the Issue names is that the remaining assertions inherit the configured gates while reading the host (REQ-003, REQ-004).
- The exact `degraded_reasons` list is asserted, not a membership test, matching the file's existing convention at `:315`, so the pin cannot pass on a weakened shape.

## Alternatives considered

- Adding the pin to the known-failures baseline or marking it `xfail`: forbidden by the Plan (REQ-007).
- Asserting only `200`: rejected, because it would not name the signal the fixture supplies, which is what REQ-004 requires.

## Implementation
### Target file
`tests/eventbus/test_eventbus_health.py`

### Procedure
Add one test in `TestCapacityRetentionSignals` (`tests/eventbus/test_eventbus_health.py:566`), `test_supplied_free_disk_reading_is_host_independent` (new):

1. With the conftest fixture's supplied reading in place and no test-level patch, read `/health` through the existing `monitoring_client` fixture under the default config and assert `signals["free_disk_low"] == "ok"`, `status_code == 200`, `degraded_reasons == []`, `readiness is True`, `liveness is True`.
2. With a test-level `monkeypatch` of `shutil.disk_usage` returning a reading below the configured warning gate (300 MB, the value the demonstration used), read `/health` again through the same fixture and assert `signals["free_disk_low"] == "warning"`, `status_code == 503`, `degraded_reasons == ["free_disk_low"]`, `readiness is True`.

No existing assertion is changed.

### Method
The test-level patch in part 2 is applied after the autouse fixture, so the pin controls the supplied value while the fixture remains the source for part 1; the two halves together show that the asserted result follows the supplied reading, not the machine. Keep the existing `monitoring_client` and `_enable_retention` helpers; the pin adds no new helper and reads no path.

### Details
- Part 2 must not use the parametrized band pairs at `:158`; it asserts against the default configured gates, which is the assertion the fixture makes deterministic (REQ-003).
- `test_free_disk_unmeasurable_reads_ok` (`:817`) stays unchanged and must stay green in the same pass as this pin (REQ-003).
- Imports needed: `shutil` is already used by the file (`:826`), and `pytest` is already imported; no new import is required for the pin.

## Compatibility considerations

The file keeps its markers and the parametrized families unchanged, so the pin stays inside the default selection the Plan's validation runs. The whole `tests/eventbus/` selection must stay green because the pin depends on the conftest fixture defined in row 1.

## Security considerations

The pin asserts classification from a supplied reading; `tests/conftest.py` still closes every `/opt/llm` path (REQ-005). No file is written and no port is bound.

## Rollback considerations

N/A: revert the commit (test-only change in one commit).

## Validation plan

- `uv run pytest tests/eventbus/test_eventbus_health.py -p no:randomly` — green.
- Mutation check (REQ-004): with the conftest fixture removed and the test-root filesystem below the 512 MB gate, part 1 is red; the pin is the guard that keeps the fixture from rotting silently.
- Gates on this file: `uv run ruff format --check`, `uv run ruff check`, `uv run mypy --no-namespace-packages`, `uv run bandit` per `rules/toolchain.md` (REQ-007; AC-004).

## Completion criteria

The pin passes with the reading supplied by the fixture and fails when the fixture is absent on a host that would classify `free_disk_low`, which confirms the asserted result no longer depends on the host measurement, with no assertion weakened (REQ-003, REQ-004, AC-002, AC-003).

## Out of Scope

`tests/eventbus/conftest.py` (row 1), the two verify-only test files (rows 3 and 4), `scripts/eventbus/health_route.py` and `scripts/eventbus/route_helpers.py` (rows 5 and 6), `config/eventbus.toml` gates and timeouts, the known-failures baseline, and the mdq failures filed as `mdqcap001`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the free-disk pin in `TestCapacityRetentionSignals` (REQ-004; Plan Phase 3) | Completed | — | — | `tests/eventbus/test_eventbus_health.py` cycle 2026-12-20: pin added in TestCapacityRetentionSignals after test_free_disk_signal; part 1 asserts the fixture's supplied 900 MB reading (ok, 200, degraded_reasons == [], readiness and liveness true) with no test-level patch, part 2 patches the same input to 300 MB and asserts warning, 503, the exact list, readiness true; no existing assertion changed, no new module-level import (types is already imported at :11, shutil is imported locally as in test_free_disk_unmeasurable_reads_ok) |
| 2 | Run the file, the three-file group, the whole eventbus selection, the two seeded full runs, baseline, and the gates (REQ-003, REQ-006, REQ-007) | Completed | — | — | no docs change: `Documentation Impact` is None cycle 2026-12-20: file green (48 passed), three-file group green (55 passed), whole eventbus selection green (747 passed), test_free_disk_unmeasurable_reads_ok green in the same pass; two seeded default-selection runs on recorded seeds 4711 and 20202 green (20201 passed, 1 skipped each) and compare_test_baseline.py on the second junitxml reports 0 known failures; ruff format/check, mypy --no-namespace-packages, bandit (-ll gate mode) clean on this file. Mutation check: with the fixture made non-autouse and the host condition set to 300 MB by the throwaway stand-in, part 1 is red with the reported shape (assert 503 == 200); with the fixture it is green |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker; UNK-01 and UNK-02 are non-blocking and the pin holds under either branch | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | N/A: no separate Unknown or Risk issue filed | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-003` (assertions unchanged), `REQ-004` (the regression pin)
- **Source issue**: `issues/20261220-110414_ebhealth001_eventbus-health-flaky.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261220-151913_ebhealth001_eventbus-health-tests-do-not-supply-the-free-disk-measurement.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-155531
- **Related target files**: `tests/eventbus/test_eventbus_health.py`
