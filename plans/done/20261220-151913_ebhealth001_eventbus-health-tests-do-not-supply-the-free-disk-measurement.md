# Supply the free-disk measurement the eventbus health tests assert against so host state cannot decide their result

## Goal
- Record the cause decision for the 27 reported eventbus failures at evidence revision `de207d714319096756665ddd1438076a5b207f5c`: a test-fixture gap, not a code regression and not an endpoint defect, because the health assertions that expect `ok` or an exact `degraded_reasons` list classify `free_disk_low` from the real filesystem under the default configured thresholds, and the three test files never supply that measurement. Define the fix shape: one autouse fixture in `tests/eventbus/conftest.py` that supplies a deterministic free-disk reading for every eventbus test, plus one regression pin for the fixture, with no assertion weakened, no health threshold or timeout changed, and no production file changed.

## Priority
Medium

## Scope
- **In-Scope**: `tests/eventbus/conftest.py` (the autouse free-disk fixture), `tests/eventbus/test_eventbus_health.py` (the added regression pin), the two other named test files as verify-only rows that become host-independent through the fixture, the recorded cause and the reproduction evidence at the evidence revision.
- **Out-of-Scope**: `scripts/eventbus/health_route.py` and `scripts/eventbus/route_helpers.py`, verified as behaving as documented (ADR-006 Decision Detail 20 / INV-22) and recorded as verify-only rows; the thresholds and timeouts in `config/eventbus.toml` and the `EventBusConfig` defaults; the known-failures baseline; the four mdq failures filed as `mdqcap001`; speeding up the full suite.
- **Dependencies**: `tests/conftest.py` isolation fixtures (the isolation root, the `/opt/llm` path guard, `LLMAGENT_ISOLATED_RUN`); `tools/compare_test_baseline.py` and `tools/known_test_failures_baseline.txt`; the eventbus test helper `tests/eventbus/eventbus_helpers.py::make_eventbus_client`, which the health file's `monitoring_client` fixture uses and which runs under the same conftest.
  - **Depends on**: `plans/done/20261219-145930_hbthr001_eventbus-health-uses-lifetime.md` only as history; that plan changed the windowed-average helper, which this cycle verifies is not the cause of these 27 failures. No target-file overlap with the `mdqcap001` plan, which changes three different test files and no eventbus file.

## Background
- The Issue reports `31 failed, 20180 passed, 1 skipped` from the default selection at `701a40f66` plus uncommitted tool and skill edits, of which 27 are eventbus: 25 in `tests/eventbus/test_eventbus_health.py` (`TestHealth`, `TestAuthzSweepHealth`, and others), `tests/eventbus/test_eventbus_phase1.py::test_health_returns_ok` (`assert 503 == 200`), and `tests/eventbus/test_eventbus_app_isolation.py::TestAppStateIsolation::test_two_clients_different_db`.
- Reproduction at the evidence revision (this cycle, `Verified by test`): `uv run pytest tests/ -n logical -m "not integration and not production_paths_allowed and not repo_scan" --junitxml=/tmp/opencode/eb_run1.xml` reports `20188 passed, 1 skipped` in 313.57 s with no failure, and the three named files alone report `54 passed`. So the 27 failures do not reproduce at current host state, and no code change explains the difference: the mechanism must be the state the run environment supplied.
- Injection demonstration (this cycle, `Verified by test`): a throwaway pytest plugin under `/tmp/opencode` that makes `shutil.disk_usage` return a fixed reading of 300 MB for every test reproduces exactly 27 failures in the three named files with the reported assertion shapes — `assert 503 == 200` for the healthy-status tests and `degraded_reasons` lists carrying an extra `free_disk_low` entry for the exact-list tests (`assert ['free_disk_l...esult_failed'] == ['retention_l...esult_failed']`). The composition matches the reported one: 25 in `test_eventbus_health.py` (8 in `TestHealth`, 16 in `TestCapacityRetentionSignals`, 1 in `TestAuthzSweepHealth`), `test_health_returns_ok`, and `test_two_clients_different_db`.
- The tests that do not fail under the injection are the ones that already control the free-disk band: `TestCapacityRetentionSignals::test_free_disk_signal` (three parametrized levels) and `test_free_disk_unmeasurable_reads_ok`, which set absurd threshold pairs (`tests/eventbus/test_eventbus_health.py:158`) or patch `shutil.disk_usage` itself (`tests/eventbus/test_eventbus_health.py:826`). This is the boundary the Issue's cause question turns on: the file has the controlled pattern for the free-disk family, and the remaining assertions inherit the default thresholds (`scripts/eventbus/config.py:149-150`, `config/eventbus.toml:70-71`, warning 512 MB / critical 128 MB) while reading the host filesystem through `scripts/eventbus/health_route.py:229-233` (`shutil.disk_usage(os.path.dirname(config.db_path))`).
- Why the failures appeared only in the full run: the health response is built from `degraded_reasons`, and any non-ok signal adds its name (`scripts/eventbus/health_route.py:317-319`), so a filesystem reporting less than the 512 MB warning gate adds `free_disk_low` to every assertion that expects `ok` or an exact reason list. At report time the filesystem holding the test databases reported below that gate; at this cycle's host state it reports about 298,089 MB free (`df -BM /tmp`), so the same tests pass. The windowed-average path (`scripts/eventbus/route_helpers.py:56-76`, gates at `scripts/eventbus/health_route.py:192-195`) cannot explain the reported set: the autouse `_reset_window_state` fixture (`tests/eventbus/conftest.py:37-49`) clears the baseline before each test, so the first `/health` read in a test returns no window value, and a single-read test such as `test_two_clients_different_db` cannot gain `lock_wait_high` from earlier tests. That path remains a load-dependent risk, not the recorded cause.
- The Issue's single post-run 503 (one run of `test_health_returns_ok` right after the full run, then three passes) is consistent with the load path rather than with the free-disk path, and cannot be classified now (`UNK-01`).
- The known-failures baseline contains no eventbus entry (`grep -c eventbus tools/known_test_failures_baseline.txt` reports 0), so the baseline comparison stays as the Issue requires.

## Problem
The eventbus health assertions read a measurement they never supply. The free-disk signal is classified against the configured warning gate from the filesystem the test's database sits on, so the same tests are green or red depending on the machine and on how much of that filesystem a long run has filled. A red full run cannot be trusted, and the red part moves with the run mode, which is what the Issue filed.

## Reason for Change
Making the free-disk measurement an explicit fixture input restores the Issue's acceptance criteria: the three files pass alone, in the named group, and in the default selection on any host, and the red full run stops depending on the machine. The endpoint itself is not the defect: with a supplied measurement it classifies and reports exactly as ADR-006 INV-22 documents, including the unmeasurable case that reads `ok`.

## Implementation Intent
Add one autouse fixture in `tests/eventbus/conftest.py`, next to the existing per-test reset fixtures, that patches `shutil.disk_usage` for the health route so every eventbus test reads a supplied fixed reading chosen to land in the `ok` band against the configured thresholds (above the 512 MB warning gate), while the free-disk family's own band tests keep their existing absurd pairs and the unmeasurable test keeps its own patch. Add one regression pin in `tests/eventbus/test_eventbus_health.py` that asserts the response classifies from the supplied reading, including the case where a supplied reading below the configured warning gate produces `free_disk_low` and a 503 with readiness true, which is the failure mode the Issue observed. Assertions are not weakened, thresholds and timeouts are not changed, no test is added to the baseline, and no production file changes.

## Requirements
- `REQ-001`: Record the cause as a fixture gap at the evidence revision, with the injection demonstration as the proof that the endpoint path is correct as documented; `scripts/eventbus/health_route.py` and `scripts/eventbus/route_helpers.py` change no code.
- `REQ-002`: Add the autouse free-disk fixture to `tests/eventbus/conftest.py` so it covers the three named files through the shared conftest, with a fixed reading that lands in the `ok` band against `retention_free_disk_warning_mb` (`scripts/eventbus/config.py:149`) and still satisfies the parametrized bands in `tests/eventbus/test_eventbus_health.py:158` (`warning` pair `<= 1e9`, `critical` pair `<= 1e12`).
- `REQ-003`: Keep every existing assertion unchanged, including the healthy-status `200` assertions (`tests/eventbus/test_eventbus_health.py:265`, `tests/eventbus/test_eventbus_phase1.py:52`, `tests/eventbus/test_eventbus_app_isolation.py:56`), the exact `degraded_reasons` lists (`tests/eventbus/test_eventbus_health.py:315`, `:490`), the parametrized signal bands (`tests/eventbus/test_eventbus_health.py:578`, `:600`, `:624`, `:646`), and `test_free_disk_unmeasurable_reads_ok` (`tests/eventbus/test_eventbus_health.py:817`).
- `REQ-004`: Add the regression pin described in Implementation Intent, in `TestCapacityRetentionSignals` (`tests/eventbus/test_eventbus_health.py:566`): the supplied reading produces `free_disk_low` `ok` and no reason; a supplied reading below the configured gate produces `free_disk_low` with `readiness` true (`scripts/eventbus/health_route.py:324-330`), which is the assertion the fixture makes deterministic.
- `REQ-005`: Record the isolation the Issue's Required Changes demand: the fixture supplies the free-disk input instead of a filesystem read, `tests/conftest.py` keeps every `/opt/llm` path closed, and the tests bind no port (`EventBusConfig(port=8015)` at `tests/eventbus/test_eventbus_health.py:29` is never bound by `TestClient`, checked in Step 2).
- `REQ-006`: Record the reproduction as the Issue requires: the command, the worker count, and the `pytest-randomly` seeds, with the full selection run at least twice using different recorded seeds, and `tools/compare_test_baseline.py` on the second run's junitxml reporting no unbaselined eventbus failure. Record that the reported 27 do not reproduce at the evidence revision under current host state.
- `REQ-007`: Constraints: no skip, xfail, or deselection; no addition to `tools/known_test_failures_baseline.txt`; `config/eventbus.toml` thresholds and timeouts unchanged (`:63-64`, `:66-67`, `:70-71`, `:74-75`); `EventBusConfig` defaults unchanged; no production path; no assertion loosened; `ruff`, `mypy`, and `bandit` run on the changed test files.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/eventbus/conftest.py` | Modify: add the autouse free-disk fixture beside the existing per-test resets | The existing autouse fixtures reset window, metric, connection, and auth state (`:37`, `:52`, `:98`, `:116`, `:138`) but nothing supplies the free-disk read the health route performs (`scripts/eventbus/health_route.py:229-233`) | REQ-002, REQ-003, REQ-005; AC-001, AC-002 | `tests/eventbus/conftest.py`: helper `:18`, autouse fixtures `:37`, `:52`, `:98`, `:116`, `:138` (checked in Step 2) | the whole `tests/eventbus/` selection, which the fixture covers | Verified |
| `tests/eventbus/test_eventbus_health.py` | Modify: add the free-disk pin in `TestCapacityRetentionSignals` | The healthy-status and exact-reason assertions inherit the configured gates (`scripts/eventbus/config.py:149-150`) while the file's own band control exists only for the parametrized free-disk family (`:158`, `:817`) | REQ-003, REQ-004; AC-001, AC-002 | `tests/eventbus/test_eventbus_health.py`: `client` fixture `:24`, `monitoring_client` `:57`, `_T` pairs `:147-160`, `_enable_retention` `:165`, class `:566`, assertions `:265`, `:315`, `:624`, `:817` (checked in Step 2) | the file itself plus the added pin | Verified |
| `tests/eventbus/test_eventbus_phase1.py` | Verify only: no change | `test_health_returns_ok` (`:50`) asserts `200` (`:52`) with the default config, so it becomes host-independent through the shared conftest fixture | REQ-003, REQ-006; AC-002 | `tests/eventbus/test_eventbus_phase1.py::test_health_returns_ok`: assertion `:52` (checked in Step 2) | itself | Verified |
| `tests/eventbus/test_eventbus_app_isolation.py` | Verify only: no change | `test_two_clients_different_db` (`:47`) asserts `200` twice (`:56`, `:63`) with the default config, so it becomes host-independent through the shared conftest fixture; it is also the control that shows the single-read window path cannot explain the reported set | REQ-003, REQ-006; AC-002 | `tests/eventbus/test_eventbus_app_isolation.py`: test `:47`, assertions `:56`, `:63` (checked in Step 2) | itself | Verified |
| `scripts/eventbus/health_route.py` | Verify only: no change | The signal classification (`:86-105`), the reason composition (`:317-319`), the readiness rule (`:324-330`), and the unmeasurable-disk branch (`:232-233`) are the documented contract and the demonstration confirms them | REQ-001; AC-001 | `scripts/eventbus/health_route.py`: `:86-105`, `:192-195`, `:229-233`, `:317-319`, `:324-330` (checked in Step 2) | `TestCapacityRetentionSignals` plus the added pin | Verified |
| `scripts/eventbus/route_helpers.py` | Verify only: no change | The windowed helper and the counters already reach the health route through the conftest's per-test reset; the load path is recorded as a risk, not changed | REQ-001; AC-002 | `scripts/eventbus/route_helpers.py`: collectors `:19-30`, `_window_state` `:34`, `get_window_avg` `:56-76`, `reset_window_state` `:79-85`, observation sites `:183-195` (checked in Step 2) | `tests/eventbus/test_eventbus_route_helpers_metrics.py` stays green | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tests/conftest.py` | The isolation root and path guard the changed tests must keep working with (`:49`, `:66`, `:200`, `:534`); `LLMAGENT_ISOLATED_RUN` (`:58`, corrected in this cycle from `:59`, which is a blank line) is the mode the unknown run record turns on | REQ-005, REQ-006 |
| `scripts/eventbus/config.py` | The default gates the assertions inherit (`:149-150`), unchanged | REQ-003, REQ-007 |
| `config/eventbus.toml` | The configured gates and the retention flag (`:59`, `:63-64`, `:66-67`, `:70-71`, `:74-75`), unchanged | REQ-007 |
| `tests/eventbus/eventbus_helpers.py` | `make_eventbus_client` (`:140-162`) builds the `monitoring_client` app under the same conftest, so the fixture reaches it | REQ-002 |
| `tests/eventbus/test_eventbus_route_helpers_metrics.py` | The window helper tests and the mid-test re-registration calls (`:129`, `:143`, `:161`) that must stay green with the new fixture | REQ-002, REQ-006 |
| `tools/known_test_failures_baseline.txt` | Contains no eventbus entry; must stay unchanged | REQ-007 |
| `plans/done/20261219-145930_hbthr001_eventbus-health-uses-lifetime.md` | The history the Issue names; this cycle confirms the windowed helper is not the cause of the 27 | REQ-001 |
| `plans/done/20261219-092618_testflaky002_parallel-run-flakes.md` | The precedent for making a process-global health input deterministic through the eventbus conftest | REQ-002 |

## Acceptance Criteria
- `AC-001`: The cause is recorded as a fixture gap with the injection demonstration as evidence, and no production file changes (REQ-001).
- `AC-002`: The three named files pass alone and in the `-n logical` group named in the Issue's Background, and in two consecutive default-selection runs with different recorded `pytest-randomly` seeds, on a host whose test-root filesystem would classify `free_disk_low`; the added pin proves the asserted result no longer depends on the filesystem reading (REQ-002, REQ-004, REQ-006).
- `AC-003`: No assertion is weakened, no test is skipped, xfailed, deselected, or added to the baseline, the thresholds and timeouts are unchanged, and no test touches a `/opt/llm` path or binds a fixed port (REQ-003, REQ-005, REQ-007).
- `AC-004`: `ruff`, `mypy`, and `bandit` report clean on the changed test files, and `tools/compare_test_baseline.py` on the second recorded run reports no unbaselined eventbus failure (REQ-006, REQ-007).

## Tests
- Added pin (the gap the Issue names): in `TestCapacityRetentionSignals`, the supplied reading keeps `free_disk_low` `ok` with no degraded reason, and a supplied reading below the configured gate yields `free_disk_low` with `readiness` true and no readiness flip at the warning level (REQ-004).
- Impact-based execution: the three named files, then the whole `tests/eventbus/` selection because the fixture is conftest-scoped (`tests/eventbus/test_eventbus_route_helpers_metrics.py` is the interop control), then the default selection twice with different recorded seeds (REQ-006).
- Mutation check on the fixture: the pin that asserts classification from the supplied value is the pin that fails when the fixture is removed, so the fixture cannot rot silently; recorded as part of the added pin (REQ-004).
- The reported failures cannot be re-run against the report-time host state, so the demonstration run remains report-only evidence under `/tmp/opencode` and nothing from it enters the repository.

## Documentation Impact
None expected. One recorded difference, not rewritten here: the Issue's `Documentation Impact` already says that a load-behaviour difference would be recorded as a Known Issue rather than a contract rewrite, and this cycle finds no difference between the endpoint's documented classification and its behavior. No `docs/` contract changes; ADR-006 Decision Detail 20 and INV-22 match the code as verified.

## Assumptions
- The injection demonstration is proof of the mechanism, not a committed artifact: the throwaway plugin under `/tmp/opencode` was run once; nothing from it enters the repository.
- The reported 27 required a filesystem reading below the 512 MB warning gate, so the report-time test-root filesystem was in that band; the current host reports about 298,089 MB free, so the reported failures do not reproduce here. This cannot be re-established, recorded in `UNK-01`.
- The single post-run 503 is treated as a load-path observation, not as evidence for the recorded cause, because a single-read test cannot gain a window reason under the per-test reset; recorded in `UNK-02`.
- The change is test-only, so `rules/persisted-schema-change.md` is not applicable and no service read or restart is involved.
- Tool finding, report-only: `tools/detect_stale_references.py` reads backticked absolute paths as source citations, so it reports `source_missing` for `/opt/llm` in `Dependencies`, `REQ-005`, and `AC-003` and for `/tmp/opencode` in this Assumptions section. Both are prose mentions of paths outside the repository (the production path the tests must not touch, and the throwaway demonstration directory), not citations of a repository source file, so no path is changed.
- Citation drift from the Issue, reported not adopted: the Issue names five target areas, of which the eventbus endpoint row is a candidate that becomes a verify-only row in this Plan; the cause field it records as `Needs confirmation` is resolved to the fixture gap by this cycle's demonstration. Its `tests/eventbus/conftest.py` row records that existence as `Needs confirmation`; the file exists (148 lines) and is a Modify row here.
- Citation drift from this Plan (`tools/check_plan_citations.py --drift`, report-only, not adopted), re-run in this procedure cycle on 2026-12-20 at HEAD `c7e9b686e`: 24 citations, at 12, near 2, far 2, absent 5, unchecked 3 (the planning run reported 31, at 14, near 6, far 2, absent 6, unchecked 3; the difference is the tool resolving duplicate attributions, not a change in the cited lines). The findings are symbol-attribution artifacts, not citation errors: each cited line was re-read against current source in this cycle and holds the claimed assertion or definition. The far and absent findings name symbols that appear in the surrounding sentence rather than on the cited line, for example `test_free_disk_unmeasurable_reads_ok` attributed to the `_T` pair line and to the config rows, `degraded_reasons` attributed to the status-code assertions in the phase1 and app-isolation rows, and `TestClient` attributed to the `port=8015` line. One citation was corrected in this cycle, not by drift: `tests/conftest.py`'s `LLMAGENT_ISOLATED_RUN` is at `:58`; the plan cited `:59`, a blank line. No other citation is changed.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | What host condition produced the below-warning free-disk reading at report time, and whether the report-time full run read the real filesystem or a tool-mounted tmpfs | The report-time run record does not survive; the current host reads the same path above the gate, so the 27 do not reproduce | Recommended option recorded in this Plan: fix the fixture side so the outcome is host-independent regardless of which condition produced the reading; no retroactive reconstruction is attempted | False |
| UNK-02 | Whether the single 503 right after the full run came from the load path (window averages under contention) or from the same host condition as the 27 | One observation, not reproducible in three later runs; the window path cannot explain a single-read test under the per-test reset | Recommended option recorded in this Plan: keep the load path as a recorded risk and re-test it only if a full run fails an eventbus health test while the free-disk input is supplied; if that happens, make the window input explicit in the test rather than changing thresholds | False |
| UNK-03 | Whether the first `run_validation_gates.py --full --only pytest --failures-only` failure set was the same 31 tests | The gate run did not itemise its failures | Report-only; the baseline comparison in `AC-004` is the check that matters going forward. Recommended option: record as immaterial to the fix | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/eventbus/conftest.py` | Modify | Low: test-only autouse fixture, shared by the eventbus selection | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/eventbus/test_eventbus_health.py` | Modify | Low: test-only added pin | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/eventbus/test_eventbus_phase1.py` | Verify only | Low: no change | 1 | High (100% single author) | not applicable |
| `tests/eventbus/test_eventbus_app_isolation.py` | Verify only | Low: no change | 0 | High (100% single author) | not applicable |
| `scripts/eventbus/health_route.py` | Verify only | Low: no change; fan-in 1 | 3 | High (100% single author) | not applicable |
| `scripts/eventbus/route_helpers.py` | Verify only | Medium: no change; fan-in 10 shared route helper | 1 | High (100% single author) | not applicable |

## Design
- Path B classification: the change moves one test fixture across a whole test directory and rests on a cause decision that cannot be settled from source alone (the report-time host condition is gone); two modified rows plus four verify-only rows.
- Fixture design (decision D1): the free-disk reading is supplied by an autouse fixture in `tests/eventbus/conftest.py` rather than by per-file patches, because the three named files share that conftest and the file already owns the per-test reset convention (`:37`, `:52`, `:98`, `:116`, `:138`). Chosen over adjusting the test threshold pairs to absurd values, which would make the healthy tests pass while no longer exercising the classification path, and chosen over changing the configured gates, which the Issue forbids.
- The supplied value must satisfy two constraints at once: above `retention_free_disk_warning_mb` (512 MB) so the healthy assertions keep the band they assume today, and inside the parametrized bands at `tests/eventbus/test_eventbus_health.py:158` so the signal-family tests keep resolving `warning` and `critical` from their own pairs; a fixed value in the range between 512 MB and 1e9 MB satisfies both. The fixture patches the `disk_usage` call the health route uses; `test_free_disk_unmeasurable_reads_ok` keeps its own patch and is unaffected.
- Existing pins kept: `tests/eventbus/test_eventbus_route_helpers_metrics.py` asserts the window helper contract through the same conftest, so the new fixture must not change window or registry state; the interop control is that file staying green.
- Import-layer contract unchanged: no import edge is added or removed; `scripts/eventbus/health_route.py` fan-in 1 fan-out 5, `scripts/eventbus/route_helpers.py` fan-in 10 fan-out 2 at the evidence revision, no cycle touching either.

## Implementation steps
1. **Phase 1: Record the decision**
   - [ ] Record the fixture-gap cause and the injection demonstration (REQ-001; this Plan), no file change.
2. **Phase 2: Fixture**
   - [ ] Add the autouse free-disk fixture to `tests/eventbus/conftest.py` (REQ-002; the conftest target row).
3. **Phase 3: Regression pin**
   - [ ] Add the free-disk pin in `TestCapacityRetentionSignals` in `tests/eventbus/test_eventbus_health.py` (REQ-004; the health-file target row).
4. **Phase 4: Verify-only rows**
   - [ ] Verify that `test_health_returns_ok` in `tests/eventbus/test_eventbus_phase1.py` becomes host-independent through the shared fixture and keeps its `200` assertion unchanged (REQ-003, REQ-006; row 3).
   - [ ] Verify that `test_two_clients_different_db` in `tests/eventbus/test_eventbus_app_isolation.py` stays green through the shared fixture and remains the control that the single-read window path cannot explain the reported set (REQ-003, REQ-006; row 4).
   - [ ] Verify that `scripts/eventbus/health_route.py` classifies, composes reasons, and flips readiness as documented, including the unmeasurable-disk branch, and changes no code (REQ-001; row 5).
   - [ ] Verify that `scripts/eventbus/route_helpers.py` reaches the health route through the conftest's per-test reset and changes no code (REQ-001; row 6).
5. **Phase 5: Validation & Deployment**
   - [ ] Run the three named files alone, the three-file `-n logical` group from the Issue's Background, the whole `tests/eventbus/` selection, and `ruff`, `mypy`, `bandit` on the changed files (REQ-003, REQ-006, REQ-007; `AC-002`, `AC-004`).
   - [ ] Run the default selection twice with two different recorded `pytest-randomly` seeds and `tools/compare_test_baseline.py` on the second run's junitxml; record the seeds, the command, and the worker count (REQ-006; `AC-002`, `AC-004`). Test-only change; no deploy hand-off applies.

### Release units
**Unit**: fixture and pin | **Phases**: 2, 3 | **Reason**: the pin asserts the behavior the fixture supplies, so Phase 2 alone would add a fixture without the host-independence proof; the test-only change lands in one commit. Phase 4 cites the verify-only rows and is outside the unit, so its documents record `N/A: not part of a release unit`.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/eventbus/conftest.py` | Whole-directory effect of the autouse fixture | `uv run pytest tests/eventbus/ -p no:randomly` | Green, including the window-helper interop control. |
| `tests/eventbus/test_eventbus_health.py` | Existing assertions plus added pin | `uv run pytest tests/eventbus/test_eventbus_health.py -p no:randomly` | Green, and the pin fails if the supplied value drops below the configured gate, which is the recorded failure mode. |
| `tests/eventbus/test_eventbus_phase1.py` | Existing assertion through the shared fixture | `uv run pytest tests/eventbus/test_eventbus_phase1.py tests/eventbus/test_eventbus_app_isolation.py -p no:randomly` | Green; `test_health_returns_ok` and `test_two_clients_different_db` report 200 from the supplied reading. |
| `tests/eventbus/` | The `-n logical` group named in the Issue's Background | `uv run pytest tests/eventbus/test_eventbus_health.py tests/eventbus/test_eventbus_app_isolation.py tests/eventbus/test_eventbus_phase1.py -n logical -p no:randomly` | Green. |
| `tests/` | Default selection, two consecutive runs with different recorded seeds | `uv run pytest tests/ -n logical -m "not integration and not production_paths_allowed and not repo_scan" --junitxml=/tmp/opencode/eb_run2.xml`, then the same with a second recorded seed and `uv run python tools/compare_test_baseline.py /tmp/opencode/eb_run3.xml` | No eventbus failure; baseline reports no unbaselined eventbus failure. |
| Changed test files | Lint/type/security gates | `ruff`, `mypy`, `bandit` on `tests/eventbus/conftest.py` and `tests/eventbus/test_eventbus_health.py` | Clean. |

## Risks
- **Risk**: the report-time host condition cannot be re-verified, so the recorded classification rests on the demonstrated mechanism plus the unchanged eventbus code between `701a40f66` and the evidence revision → **Mitigation**: the supplied reading removes the dependency regardless of which condition produced the reported reading, and the demonstration reproduces the reported count and assertion shapes, so the mechanism is the one the Issue observed.
- **Risk**: the load path can still make a window-dependent assertion red under a full run, because the two window tests in `TestHealth` read averages that background DB work in the same worker can feed → **Mitigation**: the pin isolates the free-disk path, the per-test reset is already in place, and `UNK-02` records the trigger to escalate: a full-run eventbus failure while the free-disk input is supplied means the window input must become explicit in the test.
- **Risk**: the fixture could be read as weakening realism, because healthy-status tests now assert a supplied reading instead of a real filesystem → **Mitigation**: the classification path itself stays exercised, and the pin asserts both bands from supplied values; the unmeasurable branch is already covered (`tests/eventbus/test_eventbus_health.py:817`).
- **Risk**: the free-disk fixture and `test_free_disk_unmeasurable_reads_ok` patch the same module attribute, so fixture ordering could mask that test's patch → **Mitigation**: the pin and the existing test must be run in the same pass (`AC-002`), and the pin asserts the band, not the patch mechanism.
- **Risk**: `mdqcap001`'s plan changes three test files in the same batch, so a full-run gate result must be attributed per file → **Mitigation**: no target overlap (`tools/check_plan_target_overlaps.py` reports none); each plan's validation names its own files.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Record the fixture-gap cause (`REQ-001`) | Completed | — | — | N/A: decision recorded in this Plan's Background and Design sections cycle 2026-12-20: fixture-gap cause re-confirmed against current source; the reported 27 still do not reproduce at the current host state (the test root reports about 298,089 MB free, above the 512 MB gate), so the mechanism was re-demonstrated through the throwaway host stand-in in /tmp/opencode rather than by re-running report-time state, and no production file changed |
| 2 | Add the autouse free-disk fixture (`REQ-002`) | Completed | — | 20261220-181544 | `tests/eventbus/conftest.py` |
| 3 | Add the free-disk pin (`REQ-004`) | Completed | — | 20261220-181544 | `tests/eventbus/test_eventbus_health.py` |
| 4 | Verify the four verify-only rows (`REQ-001`, `REQ-003`, `REQ-006`) | Completed | — | 20261220-181544 | no file change; unmapped by the Step 4 mapping rule (runs checks only). Per-row verification was performed in this cycle's Step 3a; the recorded results are in the four procedure documents. |
| 5 | Run targeted suites, the two seeded full runs, baseline, and gates (`REQ-006`, `REQ-007`; `AC-002`, `AC-004`) | Completed | — | — | test-only; no deploy hand-off cycle 2026-12-20 validation: the three named files alone green (55 passed) and green as the -n logical group under the below-gate host condition (300 MB stand-in, 55 passed); whole eventbus selection green (747 passed, interop control test_eventbus_route_helpers_metrics.py included); two default-selection runs with recorded seeds 4711 and 20202 green (20201 passed, 1 skipped each), compare_test_baseline.py on the second junitxml reports 0 known failures and the baseline is unchanged; clean worktree re-run at ee22c9315 green under the same below-gate condition (55 passed alone, 747 passed in the selection); ruff format/check, mypy --no-namespace-packages, bandit (-ll) clean on the two changed files; pin red when the fixture is removed under the below-gate condition. Recorded observation: seed 10101 first attempt failed tests/audit_store/test_writer_main.py::TestServe::test_serves_until_sigterm_then_drains_and_removes_the_socket, not reproducible on the rerun with the same seed nor on that file alone, outside this Plan's scope |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker recorded in this cycle | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261220-155531_01_tests_eventbus_conftest.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261220-155531_02_tests_eventbus_test_eventbus_health.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261220-155531_03_tests_eventbus_test_eventbus_phase1.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261220-155531_04_tests_eventbus_test_eventbus_app_isolation.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261220-155531_05_scripts_eventbus_health_route.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261220-155531_06_scripts_eventbus_route_helpers.py.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261220-110414_ebhealth001_eventbus-health-flaky.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261220-155531 -->
