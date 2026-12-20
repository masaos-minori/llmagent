## Goal

Give every eventbus test a supplied free-disk reading through one autouse fixture, so the health assertions that expect `ok` or an exact `degraded_reasons` list classify `free_disk_low` from a value the test supplies instead of from the host filesystem (REQ-002).

## Scope
**Release unit**: fixture and pin

Frozen row 1 of `plans/20261220-151913_ebhealth001_eventbus-health-tests-do-not-supply-the-free-disk-measurement.md`. One file is modified: this conftest. The two other named test files and the two eventbus production modules are verify-only rows of the same Plan and get their own documents.

## Assumptions

- Step 3a re-verified the Plan's citations for this row against current source: the registration helper is at `tests/eventbus/conftest.py:18` and the autouse fixtures at `:37`, `:52`, `:98`, `:116`, `:138`; the health route performs the read at `scripts/eventbus/health_route.py:229-233` from `os.path.dirname(config.db_path) or "."` and divides `.free` by `1024 * 1024`. No citation correction was needed for this row.
- The gates the reading is classified against are the defaults the assertions inherit, `scripts/eventbus/config.py:149-150` (warning 512 MB, critical 128 MB), which this Plan does not change (REQ-007).
- The supplied reading must satisfy both constraints REQ-002 states at once: above the 512 MB warning gate, and inside the parametrized bands at `tests/eventbus/test_eventbus_health.py:158` (the `warning` pair requires the value `<= 1e9`, the `critical` pair `<= 1e12`), so 900 MB is the value this document uses.
- `tests/conftest.py` keeps the isolation root and the `/opt/llm` path guard working for these tests (`:49`, `:66`, `:200`, `:534`); the Plan's citation of `LLMAGENT_ISOLATED_RUN` at `:59` was corrected in this cycle to `:58`.

## Design decisions

- The fixture is autouse and per test, matching the file's existing autouse reset convention, so no free-disk state crosses tests within an xdist worker (Plan Design, REQ-002, AC-002).
- The fixture supplies a value through `monkeypatch` rather than reading the filesystem, which is the shape the Plan's cause decision (fixture gap) requires; the plan's reference precedent is `plans/done/20261219-092618_testflaky002_parallel-run-flakes.md`, which made a process-global health input deterministic through this same conftest.

## Alternatives considered

- Supplying the band per test in `tests/eventbus/test_eventbus_health.py`: rejected, because the reported failures span three files that share only this conftest (REQ-002), and per-test patches would leave `tests/eventbus/test_eventbus_phase1.py` and `tests/eventbus/test_eventbus_app_isolation.py` host-dependent.
- Lowering or raising the configured gate: forbidden by the Plan (REQ-007).

## Implementation
### Target file
`tests/eventbus/conftest.py`

### Procedure
Add one autouse fixture `free_disk_band` (new), placed beside the existing per-test autouse resets, that patches `shutil.disk_usage` for the duration of each test with a stand-in returning a fixed reading of 900 MB, expressed in the bytes the caller divides by `1024 * 1024`, on an object carrying `total`, `used`, and `free` so the route's `.free` read keeps working. Restore through `monkeypatch` after the test.

### Method
Patch the `shutil` module attribute, not the route: `scripts/eventbus/health_route.py:229-233` calls `shutil.disk_usage(...)` at request time, so `monkeypatch.setattr(shutil, "disk_usage", _supplied)` is the whole fixture. The stand-in ignores its path argument, so the fixture reads no filesystem and no store path. Keep the existing autouse fixtures and the registration helper unchanged; the new fixture overrides only the free-disk input so a failure still names the input under test.

### Details
- The value must sit above the configured warning gate (512 MB) and below the `warning` pair bound (`<= 1e9`) so the parametrized signal family and the default-gate assertions both classify as intended; 900 MB satisfies all three pairs at `tests/eventbus/test_eventbus_health.py:158`.
- `tests/eventbus/test_eventbus_health.py:817` (`test_free_disk_unmeasurable_reads_ok`, patch at `:826`) keeps its own `monkeypatch` patch of `shutil.disk_usage`, applied after this fixture, so the unmeasurable branch (`scripts/eventbus/health_route.py:232-233`, `except OSError`) stays exercised and the fixture must not swallow `OSError`.
- No assertion in any file is changed (REQ-003).

## Compatibility considerations

The fixture is conftest-scoped, so it reaches the whole `tests/eventbus/` selection, including `tests/eventbus/test_eventbus_route_helpers_metrics.py`, whose mid-test collector re-registration calls (`:129`, `:143`, `:161`) must stay green; that file is the interop control. The window-state reset at `tests/eventbus/conftest.py:37` is unchanged, so the load path recorded as a risk in the Plan stays a risk, not a change.

## Security considerations

The fixture supplies the level instead of a filesystem measurement; `tests/conftest.py` still closes every `/opt/llm` path (REQ-005). The tests bind no port: `EventBusConfig(port=8015)` at `tests/eventbus/test_eventbus_health.py:29` is never bound by `TestClient`.

## Rollback considerations

N/A: revert the commit (test-only change in one commit).

## Validation plan

- `uv run pytest tests/eventbus/test_eventbus_health.py tests/eventbus/test_eventbus_phase1.py tests/eventbus/test_eventbus_app_isolation.py -p no:randomly` — green.
- `uv run pytest tests/eventbus/ -p no:randomly` — green, which is the scope the fixture covers (REQ-006).
- Default selection twice with two different recorded `pytest-randomly` seeds, then `uv run python tools/compare_test_baseline.py` on the second run's junitxml: no unbaselined eventbus failure, baseline unchanged (REQ-006, REQ-007).
- Gates on this file: `uv run ruff format --check`, `uv run ruff check`, `uv run mypy --no-namespace-packages`, `uv run bandit` per `rules/toolchain.md` (REQ-007; AC-004).

## Completion criteria

Every eventbus test reads the free-disk level from the supplied reading, and the added pin in row 2 fails when this fixture is removed on a host whose test-root filesystem would classify `free_disk_low`, which confirms the asserted result no longer depends on the host measurement (REQ-002, REQ-004, AC-002).

## Out of Scope

`scripts/eventbus/health_route.py` and `scripts/eventbus/route_helpers.py` (verify-only rows), the thresholds and timeouts in `config/eventbus.toml` and the `EventBusConfig` defaults, the known-failures baseline, the four mdq failures filed as `mdqcap001`, and the load-path risk.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the autouse `free_disk_band` (new) fixture (REQ-002; Plan Phase 2) | Completed | — | — | `tests/eventbus/conftest.py` cycle 2026-12-20: autouse free_disk_band added at the end of the file's autouse group (after _fast_sse_poll) so the Step 3a citation lines :18, :37, :52, :98, :116, :138 stay valid; stand-in supplies 900 MB via types.SimpleNamespace inside the fixture, so no module-level import was added and the existing registration helper and autouse fixtures are unchanged |
| 2 | Run the three files, the whole eventbus selection, the two seeded full runs, baseline, and the gates (REQ-003, REQ-006, REQ-007) | Completed | — | — | no docs change: `Documentation Impact` is None cycle 2026-12-20: three-file group green (55 passed), whole eventbus selection green (747 passed); two seeded default-selection runs green on recorded seeds 4711 and 20202 (20201 passed, 1 skipped each); tools/compare_test_baseline.py on the second run's junitxml reports 0 known failures; ruff format/check, mypy --no-namespace-packages, bandit (-ll gate mode) clean on this file; check_conftest_integrity and check_mock_patch_targets pass. Recorded observation: seed 10101 first attempt reported one failure in tests/audit_store/test_writer_main.py::TestServe::test_serves_until_sigterm_then_drains_and_removes_the_socket, not reproducible on the rerun with the same seed nor on that file alone (26 passed), so it is classified flaky and outside this procedure's scope |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker; UNK-01 and UNK-02 are non-blocking and the fixture holds under either branch | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | N/A: no separate Unknown or Risk issue filed | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-002` (the autouse free-disk fixture), `REQ-003` (assertions unchanged), `REQ-005` (isolation)
- **Source issue**: `issues/20261220-110414_ebhealth001_eventbus-health-flaky.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261220-151913_ebhealth001_eventbus-health-tests-do-not-supply-the-free-disk-measurement.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-155531
- **Related target files**: `tests/eventbus/conftest.py`
