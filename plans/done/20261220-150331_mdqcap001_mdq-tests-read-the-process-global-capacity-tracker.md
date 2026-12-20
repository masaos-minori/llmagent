# Pin the capacity level the mdq health and audit tests read so host state cannot decide their result

## Goal
- Record the cause decision for the four reported failures at evidence revision `de207d714319096756665ddd1438076a5b207f5c`: a test-fixture gap, not a code regression, because the three test files read the capacity level through the process-global `MdqCapacitySampler` that measures host state, and the production mapping itself was verified correct by an injection demonstration. Define the fix shape: a deterministic capacity seam in the three test files plus one host-independence pin per behavior family, with no assertion weakened, no threshold changed, and no production file changed.

## Priority
High

## Scope
- **In-Scope**: the three test files named by the Issue (`tests/mcp_servers/mdq/test_mdq_health.py`, `tests/mcp_servers/mdq/test_mdq_health_endpoint.py`, `tests/mcp_servers/test_mdq_audit.py`); the deterministic capacity seam that pins the level the handlers read; the added host-independence regression pins; the recorded cause at the evidence revision.
- **Out-of-Scope**: the three production mdq files, which the Step 2 verification confirms are behaving as `f57033105` intended and are recorded as verify-only rows; the capacity thresholds in `config/mdq_mcp_server.toml`; the known-failures baseline; the eventbus health flakiness filed as `ebhealth001`; the pending `mcpready001` health-response work.
- **Dependencies**: `tests/conftest.py` isolation fixtures (the isolation root and `_forbid_production_paths` at `tests/conftest.py:534`); the shared capacity modules (`scripts/db/maintenance.py`, `scripts/shared/capacity_metrics.py`, `scripts/mcp_servers/health_response.py`) as read-only references; `tools/compare_test_baseline.py` and `tools/known_test_failures_baseline.txt` for the baseline check.
  - **Depends on**: nothing in this batch; no target-file overlap with the `mcpready001` procedures because this Plan changes no production health code (see Risks).

## Background
- The Issue reports four deterministic failures at `701a40f66` and `f57033105`: `assert 'degraded' == 'ok'` on `capabilities["mdq.corpus"].state` in the two ready-state tests, and `KeyError: 'indexed_count'` on the persisted audit `details_json` in the two write-count tests.
- Reproduction at the evidence revision (this cycle, `Verified by test`): `uv run pytest tests/mcp_servers/test_mdq_audit.py tests/mcp_servers/mdq/test_mdq_health.py tests/mcp_servers/mdq/test_mdq_health_endpoint.py -p no:randomly -q` reports 45 passed at HEAD `de207d714`, and the same command in a clean `git worktree` of `701a40f66` (`/tmp/opencode/wt-701a40f66`) also reports 45 passed. `git diff 701a40f66..HEAD` contains no change to the six target areas, to `tests/conftest.py`, or to any capacity module, so no code change and no test change explains the passing runs; the difference between the reported run and this cycle's runs is host state.
- Injection demonstration (this cycle, `Verified by test`): a throwaway pytest plugin that pins the module-level tracker to `critical` for store `mdq` (record on `mdq_server._capacity.tracker` at `scripts/shared/capacity_metrics.py:210`, freshness-gated so `refresh()` does not re-measure) reproduces exactly the four reported failures with the reported messages: `KeyError: 'indexed_count'` at `tests/mcp_servers/test_mdq_audit.py:148` and `tests/mcp_servers/test_mdq_audit.py:171`, and `assert 'degraded' == 'ok'` at `tests/mcp_servers/mdq/test_mdq_health.py:124` and `tests/mcp_servers/mdq/test_mdq_health_endpoint.py:232`. This proves the code side: a ready condition plus a `critical` level reports `degraded` exactly as `scripts/mcp_servers/health_response.py:70-75` and `scripts/mcp_servers/mdq/health_check.py:111` document, and a `critical` level refuses the write before the audit detail is built (`scripts/mcp_servers/mdq/mdq_service.py:158-176`, refusal at `:173`, before the lock), so the persisted detail carries the error shape without the counts. The behavior matches the intent recorded in `f57033105` ("a critical level refuses ... mdq writes").
- Why the four tests are host-dependent: none of the three files supplies its own capacity input. `_get_health` patches only `mdq_server._cfg` (`tests/mcp_servers/mdq/test_mdq_health.py:62`, `tests/mcp_servers/mdq/test_mdq_health_endpoint.py:161`), and the audit `client` fixture posts to the app whose handlers consult the process-global sampler built at import time from the production config (`scripts/mcp_servers/mdq/mdq_server.py:84`, `:90`; health handler refresh at `:547` and passes the tracker at `:549`; write handlers refresh at `:290` and `:302`). The level the tests assert is therefore the level the shared tracker holds for store `mdq`.
- What that measurement can see in a test run: `tests/conftest.py` rewrites the state paths into the isolation root (`tests/conftest.py:49`, `:66`, env at `:200`), so the sampled `db_path` is the isolation root's `mdq.sqlite`, never a `/opt/llm` path. `measure_store` yields no size for a missing file (`scripts/db/maintenance.py:718-759`) and the isolation root provisions no mdq store, so `db_size` and `wal_size` contribute nothing; the only measured configured metric is `free_disk` at the isolation root's parent (`worst_level` contributes only measured-and-configured metrics, `scripts/db/maintenance.py:664`), and the `free_disk` direction is the low-water one (`scripts/shared/capacity_metrics.py:77`). The second variable input is the integrity result, because `record()` reports `critical` at once on an integrity failure (`scripts/shared/capacity_metrics.py:210`, branch at `:220`).
- Current host state: the isolation root's filesystem reports about 298,850 MB free, above the warning gate of 20000 MB (`config/mdq_mcp_server.toml:36-37`), so the level classifies `ok` and all 45 tests pass. A run that failed all four tests required `critical`: warning would explain only the two health asserts, while the two audit `KeyError` failures require a refusal, which needs `critical`. So at report time the host must have reported either free disk below 5000 MB at the isolation root or an integrity failure for the isolated mdq store; neither can be re-established now (`UNK-01`).
- The suite already has the correct convention elsewhere: `tests/mcp_servers/mdq/_startup.py:8` states that no test reads a host path and no test depends on an implicit default, and `tests/mcp_servers/mdq/test_mdq_capacity_wiring.py` builds levels from its own thresholds and its own fixture store (`:59`, `:69`) and asserts the `critical` mapping and the `ok` mapping from supplied trackers (`:151`, `:167`). The three failing files are the ones that read the host-measured level through the global sampler.

## Problem
The four tests' result is decided by host state: the readiness assertion and the audit-detail assertion read a level that comes from a measurement of the filesystem the isolation root sits on, not from an input the tests control. The suite is green today only because the current host happens to report a level the assertions expect; on a host whose isolation root has a small filesystem (or on an integrity failure), the same tests turn red again and cannot be distinguished from a real regression, which is exactly the condition the Issue filed them under.

## Reason for Change
Every full-suite run can now show or hide these four tests depending on the machine, so a red run no longer means a regression. Making the capacity input an explicit fixture input restores the Issue's acceptance criteria: the three files pass on a clean checkout and in a clean worktree of the fixing commit, deterministically, on any host.

## Implementation Intent
Fix the test side only. In each of the three test files, add an autouse capacity-seam fixture that replaces the process-global `mdq_server._capacity` with a stand-in whose `refresh()` performs no measurement and whose `tracker` is a test-owned `RevalidationTracker` pinned to `ok` for store `mdq` through `record()`, so the level the handlers, the guard, and the health body read comes from the test, not from the host. Add one host-independence pin per family: in the health file, a test that patches `shutil.disk_usage` to a value below the critical gate, keeps the pinned level, and asserts the ready body still reports `ok` with no degraded reasons; in the audit file, the same host condition with the seam pinned `ok` and the write completing with its counts. Assertions are not weakened, the thresholds are not touched, no test is added to the baseline, and no production file changes.

## Requirements
- `REQ-001`: Record the cause as a fixture gap at the evidence revision, with the injection demonstration as the proof that the production mapping is correct as `f57033105` intended; the three production files are verify-only rows and change no code.
- `REQ-002`: Add the deterministic capacity seam as an autouse fixture in `tests/mcp_servers/test_mdq_audit.py`, `tests/mcp_servers/mdq/test_mdq_health.py`, and `tests/mcp_servers/mdq/test_mdq_health_endpoint.py`: a stand-in sampler (no-op `refresh`, pinned test-owned tracker) replaces `mdq_server._capacity` for the duration of each test, so the handler reads (`scripts/mcp_servers/mdq/mdq_server.py:290`, `scripts/mcp_servers/mdq/mdq_server.py:302`, `scripts/mcp_servers/mdq/mdq_server.py:547`, `scripts/mcp_servers/mdq/mdq_server.py:549`) consult the test's level.
- `REQ-003`: Keep every existing assertion unchanged, including `report.degraded_reasons == ()` (`tests/mcp_servers/mdq/test_mdq_health.py:125`) and the write-count assertions (`tests/mcp_servers/test_mdq_audit.py:148`, `:171`); the existing degraded/unavailable tests that pin dependency failures stay as they are because they do not read a level from measurement.
- `REQ-004`: Add the two host-independence pins described in Implementation Intent, each proving the asserted result no longer changes when the host would classify `critical`, which is the failure mode recorded in the Issue.
- `REQ-005`: Record how the tests are isolated from host state, as the Issue's Required Changes demand: the seam supplies the level instead of a measurement, and `tests/conftest.py` still keeps every `/opt/llm` path closed.
- `REQ-006`: Run the three files alone, then the default full selection once, and confirm the four tests pass in a clean worktree of the fixing commit; `tools/compare_test_baseline.py` must report none of the four as a known failure.
- `REQ-007`: Constraints: `config/mdq_mcp_server.toml` unchanged (`:27-28`, `:31-32`, `:36-37`, `:40-41`); no skip, xfail, or baseline addition; no production path touched; no assertion loosened; `ruff`, `mypy`, and `bandit` run on the changed test files.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/mcp_servers/mdq/test_mdq_health.py` | Modify: add the autouse capacity-seam fixture and the host-independence pin | The helper patches only `_cfg` (`:62`, patch at `:64`), so the ready-state assertion at `:124` reads the host-measured level through the global tracker | REQ-002, REQ-003, REQ-004; AC-001, AC-002 | `tests/mcp_servers/mdq/test_mdq_health.py`: helper `:62`, failing assertion `:124`, unchanged pin `:125` (checked in Step 2) | the file itself plus the added pin | Verified |
| `tests/mcp_servers/mdq/test_mdq_health_endpoint.py` | Modify: add the autouse capacity-seam fixture | The helper patches only `_cfg` (`:161`, patch at `:163`), so the `TestHealthEndpointReady` assertion at `:232` reads the host-measured level | REQ-002, REQ-003; AC-001, AC-002 | `tests/mcp_servers/mdq/test_mdq_health_endpoint.py`: helper `:161`, class `:173`, failing assertion `:232` (checked in Step 2) | the file itself | Verified |
| `tests/mcp_servers/test_mdq_audit.py` | Modify: add the autouse capacity-seam fixture and the host-independence pin | The `client` fixture (`:74`) posts to handlers that consult the global sampler, so the count assertions at `:148` and `:171` fail when the host reports `critical` | REQ-002, REQ-004; AC-001, AC-002 | `tests/mcp_servers/test_mdq_audit.py`: audit fixture `:36`, service fixture `:54`, client fixture `:74`, assertions `:148`, `:171` (checked in Step 2) | the file itself plus the added pin | Verified |
| `scripts/mcp_servers/mdq/mdq_capacity.py` | Verify only: no change | The sampler measures and records as designed; the tests read its tracker without supplying their own input, which is the fixture gap, not a sampler fault | REQ-001 | `scripts/mcp_servers/mdq/mdq_capacity.py`: tracker property and freshness-gated `refresh` verified in Step 2 | injection demonstration; `tests/mcp_servers/mdq/test_mdq_capacity_wiring.py` stays green | Verified |
| `scripts/mcp_servers/mdq/mdq_server.py` | Verify only: no change | The handler wiring (global sampler at `:90`, refresh-then-pass at `:290`, `:302`, `:547`, `:549`) is the intended `f57033105` behavior; tests must supply the seam, the server must not be changed to make tests pass | REQ-001, REQ-007 | `scripts/mcp_servers/mdq/mdq_server.py`: import `:42`, module state `:84`, `:90`, handler reads `:290`, `:302`, `:547`, `:549` (checked in Step 2) | `tests/mcp_servers/mdq/test_mdq_capacity_wiring.py` pins the handler convention | Verified |
| `scripts/mcp_servers/mdq/health_check.py` | Verify only: no change | The capability composition (`:95`, documented `ok`-to-`degraded` mapping at `:111`, applied at `:124`) is the documented contract; the injection demonstration confirms it | REQ-001 | `scripts/mcp_servers/mdq/health_check.py`: `:95`, `:111`, `:124` (checked in Step 2) | `scripts/mcp_servers/health_response.py:56` mapping tests | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tests/conftest.py` | The isolation root and path guard the changed tests must keep working with (`:49`, `:66`, `:200`, `:534`); no change | REQ-002, REQ-005 |
| `scripts/db/maintenance.py` | `measure_store` (`:718-759`) and `worst_level` (`:664`) show which metrics the test-path measurement can contribute | REQ-001 |
| `scripts/shared/capacity_metrics.py` | `record()` integrity branch (`:210`, `:220`), `level()` (`:240`), `free_disk` direction (`:77`); the tracker the seam implements | REQ-001, REQ-002 |
| `scripts/mcp_servers/health_response.py` | `capability_state_for_level` (`:56`, `:70-75`) is the mapping the injected demonstration confirmed | REQ-001 |
| `scripts/mcp_servers/mdq/mdq_service.py` | The write guard (`:158-176`) is the refusal path the audit `KeyError` comes from | REQ-001, REQ-004 |
| `config/mdq_mcp_server.toml` | The thresholds the host measurement is classified against; unchanged (`:16`, `:27-28`, `:31-32`, `:36-37`, `:40-41`) | REQ-007 |
| `tests/mcp_servers/mdq/_startup.py` | The fixture convention the seam follows (`:8`) | REQ-002 |
| `tests/mcp_servers/mdq/test_mdq_capacity_wiring.py` | The existing injected-tracker pattern and its pins (`:59`, `:69`, `:151`, `:167`, `:204`) that must stay green | REQ-002, REQ-006 |
| `tools/known_test_failures_baseline.txt` | Contains none of the four tests; must stay unchanged | REQ-006, REQ-007 |

## Acceptance Criteria
- `AC-001`: The cause is recorded as a fixture gap with the injection demonstration as evidence, and no production file changes (REQ-001).
- `AC-002`: The three test files pass alone (`45 passed`) and in the default full selection, in a clean checkout and in a clean worktree of the fixing commit, on a host whose free disk at the isolation root would classify `critical`; the added pins prove the asserted result no longer depends on the host measurement (REQ-002, REQ-004, REQ-006).
- `AC-003`: No assertion is weakened, no test is added to the baseline, the thresholds are unchanged, and no test touches a `/opt/llm` path (REQ-003, REQ-007).
- `AC-004`: `ruff`, `mypy`, and `bandit` report clean on the changed test files, and `tools/compare_test_baseline.py` reports none of the four tests (REQ-006, REQ-007).

## Tests
- Added pins (the gap the Issue names): the host-independence test in `tests/mcp_servers/mdq/test_mdq_health.py` (host would classify `critical`, seam pinned `ok`, ready body still `ok` with no degraded reasons) and the host-independence test in `tests/mcp_servers/test_mdq_audit.py` (same host condition, write completes and `details_json` carries `indexed_count` as the existing assertions read it) (REQ-004).
- Impact-based execution: the three changed files, `tests/mcp_servers/mdq/test_mdq_capacity_wiring.py` (shared convention, unchanged), the conftest production-path guard behavior during the run, then the default full selection once (`-p no:randomly` order, per `rules/toolchain.md`) (REQ-006).
- Mutation check on the seam: an added test that the fixture actually replaces the sampler, so the seam cannot rot silently — the seam fixture itself is the pin; a run with the pinned level and no patch must fail the ready-state assertion the same way the report-time host did. Recorded as part of the added pins (REQ-004).

## Documentation Impact
None expected. One recorded difference, not rewritten here: `tests/mcp_servers/mdq/_startup.py:8` claims no test depends on a host path, which is true for paths but was not true for the level the three failing files read; the changed files' own docstrings state the seam so the claim becomes true for them. No `docs/` contract changes; the health and audit contracts match the code as verified.

## Assumptions
- The injection demonstration is proof of the code side, not a committed artifact: the throwaway plugin under `/tmp/opencode` was used once to reproduce the exact failure messages; nothing from it enters the repository.
- The reported failures at report time required a `critical` recorded level (all four symptoms together cannot come from `warning` alone), so the report-time host state was either free disk below 5000 MB at the isolation root's filesystem or an integrity failure for the isolated mdq store; this cycle cannot re-establish which, recorded in `UNK-01`.
- The change is test-only, so `rules/persisted-schema-change.md` is not applicable, and no production service reads or restarts are involved; `fuser /opt/llm/db/mdq.sqlite` reported no holding process at check time, and no port is involved.
- Citation drift from the Issue, reported not adopted: the Issue names six target areas, of which three become verify-only rows in this Plan; the cause field it records as `Needs confirmation` is resolved to the fixture gap by this cycle's demonstration.
- Citation drift from this Plan (`tools/check_plan_citations.py --drift`, report-only, not adopted), re-run in this procedure cycle on 2026-12-20 at HEAD `c7e9b686e`: 35 citations, at 15, near 10, far 4, absent 1, unchecked 5. The planning run recorded 2 far, 5 near, 1 absent, 5 unchecked; the current run adds one far (`tests/conftest.py:49`, symbol `critical`, offset +574) and re-resolves the duplicate-attribution lines, so the counts differ. All findings are symbol-attribution artifacts, not citation errors: each cited line was re-read against current source in this cycle and holds the claimed assertion or definition, for example `tests/mcp_servers/test_mdq_audit.py:148` is the audited count assertion while the symbol `mdq` appears in the surrounding sentence, and `tests/conftest.py:49` is the production db-dir definition while `critical` belongs to the guard's docstring far below. No citation is changed.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | What host condition produced the `critical` level at report time: free disk below 5000 MB at the isolation root, or an integrity-check failure on the isolated mdq store | The report-time host state is not recorded anywhere; the current host classifies `ok` from the same path, so the reported failures do not reproduce | Recommended option recorded in this Plan: fix the fixture side so the outcome is host-independent regardless of what the host state was; no retroactive reconstruction is attempted | False |
| UNK-02 | Whether the Issue's report-time full-suite run was executed through `tools/run_tests_isolated.py` (tmpfs state roots) or directly, which decides which filesystem the `free_disk` gate read | The Issue quotes only the pytest command, which the tool also invokes; the run record from 2026-12-19/20 does not survive | Recorded as immaterial to the fix: the seam supplies the level in both modes, so the plan holds under either; if the owner supplies the report-time command, it can confirm UNK-01's branch | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/mcp_servers/mdq/test_mdq_health.py` | Modify | Low: test-only seam and added pin | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/mdq/test_mdq_health_endpoint.py` | Modify | Low: test-only seam | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/test_mdq_audit.py` | Modify | Low: test-only seam and added pin | 2 | High (100% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/mdq/mdq_capacity.py` | Verify only | Low: no change; fan-in 1 | 1 | High (100% single author) | not applicable |
| `scripts/mcp_servers/mdq/mdq_server.py` | Verify only | Low: no change; runtime server module, fan-in 1 | 12 | High (96% single author) | not applicable |
| `scripts/mcp_servers/mdq/health_check.py` | Verify only | Low: no change; fan-in 1 | 5 | High (95% single author) | not applicable |

## Design
- Path B classification: the change moves a test seam across three test files and rests on a cause decision that cannot be settled from source alone (the report-time host state is gone); three target rows.
- Seam design (decision D1): the fixture supplies a stand-in sampler with a no-op `refresh` and a test-owned tracker pinned to `ok` through `record()`. Chosen over pinning the level on the existing global tracker because a no-op refresh cannot be silently re-measured by a handler call inside the same freshness window, and chosen over loosening the assertions per the Issue's constraint. Chosen over changing the thresholds because the thresholds are production policy the Issue forbids touching.
- The seam must be autouse per test (restored after each test) so xdist workers and the full selection see no cross-test state, matching the existing autouse convention in the audit file (`tests/mcp_servers/test_mdq_audit.py:36`).
- Existing pins kept: `tests/mcp_servers/mdq/test_mdq_capacity_wiring.py` asserts the handler convention (refresh-then-pass) against its own sampler construction, so the seam must not contradict it: the seam is a test input, not a production change, and the wiring test remains the production-behavior control.
- Import-layer contract unchanged: no import edge is added or removed; `scripts/mcp_servers/mdq/mdq_capacity.py` fan-in 1, `mdq_server.py` fan-in 1, `health_check.py` fan-in 1 at the evidence revision, no cycle.

## Implementation steps
1. **Phase 1: Record the decision**
   - [ ] Record the fixture-gap cause and the injection demonstration (REQ-001; this Plan), no file change.
2. **Phase 2: Seam fixtures**
   - [ ] Add the autouse capacity-seam fixture to `tests/mcp_servers/mdq/test_mdq_health.py`, `tests/mcp_servers/mdq/test_mdq_health_endpoint.py`, and `tests/mcp_servers/test_mdq_audit.py` (REQ-002; the three target test files).
3. **Phase 3: Host-independence pins**
   - [ ] Add the `critical`-host health pin in `tests/mcp_servers/mdq/test_mdq_health.py` and the `critical`-host audit pin in `tests/mcp_servers/test_mdq_audit.py` (REQ-004; the two test files).
4. **Phase 4: Verify-only rows**
   - [ ] Verify that the sampler contract in `scripts/mcp_servers/mdq/mdq_capacity.py` is unchanged: construction performs no measurement, `refresh()` measures only when unmeasured or past the window, and `tracker` reports the recorded level for store `mdq` (REQ-001; row 4).
   - [ ] Verify that the handler wiring in `scripts/mcp_servers/mdq/mdq_server.py` is the intended `f57033105` behavior and stays unchanged, with the import-layer contract unchanged (REQ-001, REQ-007; row 5).
   - [ ] Verify that the capability composition and the documented `ok`-to-`degraded` mapping in `scripts/mcp_servers/mdq/health_check.py` are unchanged, which is what the injection demonstration confirmed (REQ-001; row 6).
5. **Phase 5: Validation & Deployment**
   - [ ] Run the three files alone with `-p no:randomly`, the three-file run plus `tests/mcp_servers/mdq/test_mdq_capacity_wiring.py`, the default full selection once, and `tools/compare_test_baseline.py` on its junitxml; then `ruff`, `mypy`, `bandit` on the changed files (REQ-006, REQ-007; `AC-002`, `AC-004`).
   - [ ] Re-run the three files in a clean worktree of the fixing commit to satisfy the Issue's second acceptance criterion (REQ-006; `AC-002`). Test-only change; no deploy hand-off applies.

### Release units
**Unit**: seam and pins | **Phases**: 2, 3 | **Reason**: the pins assert the behavior the seam provides, so Phase 2 alone would add files without the host-independence proof; the test-only change lands in one commit. Phase 4 cites the verify-only rows and is outside the unit, so its documents record `N/A: not part of a release unit`.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/mcp_servers/mdq/test_mdq_health.py` | Existing assertions plus added host-independence pin | `uv run pytest tests/mcp_servers/mdq/test_mdq_health.py -p no:randomly` | Green on the current host and under the pinned `critical` host condition. |
| `tests/mcp_servers/mdq/test_mdq_health_endpoint.py` | Existing assertions plus the seam | `uv run pytest tests/mcp_servers/mdq/test_mdq_health_endpoint.py -p no:randomly` | Green; ready body `ok` from the pinned level. |
| `tests/mcp_servers/test_mdq_audit.py` | Existing count assertions plus added host-independence pin | `uv run pytest tests/mcp_servers/test_mdq_audit.py -p no:randomly` | Green; `details_json` carries the counts under the pinned `ok` seam. |
| `tests/mcp_servers/mdq/` | Control for the unchanged wiring convention | `uv run pytest tests/mcp_servers/mdq/test_mdq_capacity_wiring.py -p no:randomly` | Green; the production-behavior pins are untouched. |
| `tests/` | Default full selection | `uv run pytest tests/ -n logical -m "not integration and not production_paths_allowed and not repo_scan" --junitxml=/tmp/opencode/run.xml`, then `uv run python tools/compare_test_baseline.py /tmp/opencode/run.xml` | The four tests absent from findings; baseline unchanged. |
| Changed test files | Lint/type/security gates | `ruff`, `mypy`, `bandit` on the three changed files | Clean. |

## Risks
- **Risk**: the report-time cause cannot be re-verified, so the recorded classification rests on the demonstrated mechanism plus the unchanged code between `701a40f66` and HEAD → **Mitigation**: the deterministic seam removes the dependency regardless of which host branch produced the failures; the demonstration reproduces the exact messages, so the mechanism is the same one the Issue observed.
- **Risk**: the seam could be read as weakening the tests' realism, because the ready-state assertion now asserts a supplied level rather than a measured one → **Mitigation**: the production measurement path is still covered by `tests/mcp_servers/mdq/test_mdq_capacity_wiring.py`, which asserts level classification from real measurements against fixture thresholds; the changed files assert the composition, which is what their names claim.
- **Risk**: the pending `mcpready001` health-response procedures touch `scripts/mcp_servers/health_response.py`, the same mapping the demonstration reads → **Mitigation**: this Plan changes no production file, so no target overlap; if `mcpready001` changes the mapping, the changed tests assert the mapping through the seam, and the added pins must be re-run against the new mapping.
- **Risk**: a future test in the same files could patch the global tracker without the seam and reintroduce host dependence → **Mitigation**: the added pins are the assertion that the seam controls the level; the autouse fixture is the only capacity input these files read.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Record the fixture-gap cause (`REQ-001`) | Completed | — | — | N/A: decision recorded in this Plan's Background and Design sections decision recorded at planning (fixture gap, injection demonstration as evidence); re-confirmed in this cycle: the three production rows verified unchanged against current source, and the pins are red when the seam is removed |
| 2 | Add the autouse capacity-seam fixtures (`REQ-002`) | Completed | — | 20261220-171720 | `tests/mcp_servers/mdq/test_mdq_health.py`, `tests/mcp_servers/mdq/test_mdq_health_endpoint.py`, `tests/mcp_servers/test_mdq_audit.py` |
| 3 | Add the two host-independence pins (`REQ-004`) | Completed | — | 20261220-171720 | the two test files |
| 4 | Verify the three verify-only rows (REQ-001, REQ-007) | Completed | — | 20261220-171720 | no file change; unmapped by the Step 4 mapping rule (runs checks only). Per-row verification was performed in this cycle's Step 3a; the recorded results are in the three procedure documents. |
| 5 | Run targeted suites, full selection, baseline, gates, and the worktree re-run (`REQ-006`, `REQ-007`; `AC-002`, `AC-004`) | Completed | 2026-12-20 | 2026-12-20 | test-only; no deploy hand-off validation 2026-12-20: three files plus the wiring control green in the clean worktree re-run at `d119d5f2b` (58 passed); default full selection green (20200 passed, 1 skipped); compare_test_baseline.py reports 0 known failures; gates clean on the three changed files; baseline and thresholds unchanged |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker recorded in this cycle | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261220-153420_01_tests_mcp_servers_mdq_test_mdq_health.py.md | 2,3 | Procedure | Completed | — | — |
| implementations/20261220-153420_02_tests_mcp_servers_mdq_test_mdq_health_endpoint.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261220-153420_03_tests_mcp_servers_test_mdq_audit.py.md | 2,3 | Procedure | Completed | — | — |
| implementations/20261220-153420_04_scripts_mcp_servers_mdq_mdq_capacity.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261220-153420_05_scripts_mcp_servers_mdq_mdq_server.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261220-153420_06_scripts_mcp_servers_mdq_health_check.py.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261220-110343_mdqcap001_mdq-capacity-test-failures.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261220-153420 -->
