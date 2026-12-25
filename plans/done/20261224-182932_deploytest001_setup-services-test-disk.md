## Goal
- Make the two `tests/deploy/test_setup_services_eventbus.py` tests that read the real Event Bus `/health` payload independent of the free space of the host filesystem, so a full `pytest` run no longer fails them intermittently with `readiness: false`.

## Priority
Medium

## Scope
- **In-Scope**: the in-process readiness-payload test and the sandbox config of the Event Bus gate tests in `tests/deploy/test_setup_services_eventbus.py`; recording the measured free space of the temporary-directory filesystem during a full run.
- **Out-of-Scope**: production Event Bus health logic and thresholds; moving or generalizing the `free_disk_band` fixture of `tests/eventbus/conftest.py`; the `/tmp/pytest-of-*` retention policy; the Python 3.14 migration and deploy.
- **Dependencies**: N/A: none (no open issue or plan touches this test file; the completed Plan ebhealth001 is the precedent for the same defect class in `tests/eventbus`).

## Background
- Full run on 2026-12-24 after the Python 3.14 migration and deploy: `2 failed, 20765 passed, 14 skipped`. The failures were `test_setup_services_healthy_start_passes` and `test_setup_services_accepts_real_health_payload`, both with `readiness: false` (Explicit in issue).
- Reruns right after the full run failed the same two tests; later reruns passed all 7 (Explicit in issue).
- `scripts/eventbus/health_route.py` classifies `free_disk_low` from `shutil.disk_usage` of the directory of the config's `db_path`, and sets `readiness = False` when that signal is `critical` (free space at or below `retention_free_disk_critical_mb`, 128 by default) (Confirmed by repository evidence; checked in Step 2).
- The in-process test builds the real app through `make_eventbus_client` with `db_path` under `tmp_path`; the gate tests copy `config/eventbus.toml` into a sandbox under `tmp_path` and run the real Event Bus as a subprocess (Confirmed by repository evidence; checked in Step 2).
- The same defect class was fixed for `tests/eventbus` by the `free_disk_band` autouse fixture (Plan ebhealth001, REQ-002). That fixture is scoped to `tests/eventbus`, so the `tests/deploy` tests do not receive it (Confirmed by repository evidence; checked in Step 2).
- Reproduction at plan time: with `shutil.disk_usage` replaced by a 64 MB-free reading through a one-off pytest plugin, `test_setup_services_accepts_real_health_payload` fails (`1 failed, 6 passed`). The subprocess-based `healthy_start` test is not affected by an in-process stand-in (Verified by test; checked in Step 2).

## Problem
The two tests assert `readiness` is true while the value depends on the free space of the machine running the suite. A full run can leave the temporary filesystem (a 1.9G tmpfs on this host) low enough to reach the 128 MB critical gate, so a red run does not mean a real regression. The free space at the moment of the original failure was not measured.

## Reason for Change
The failure appeared in the first full run after the migration and deploy, and cost an investigation to show it was unrelated. It can recur on any full run. It is not time-critical: a rerun passes and production is unaffected.

## Implementation Intent
Follow the precedent of `free_disk_band`: supply the free-disk reading the health route classifies from, instead of reading the host. For the in-process test, supply a fixed reading above the warning gate. For the sandbox subprocess, which no in-process stand-in can reach, set the sandbox copy of the critical free-disk gate to its smallest valid value so a host reading cannot make readiness false. Production semantics, thresholds, and the existing critical-disk tests stay as they are.

## Requirements
- `REQ-001`: The in-process readiness-payload test must not depend on the host free disk space.
- `REQ-002`: The sandbox Event Bus used by the gate tests must not depend on the host free disk space, and a drift of the copied config must fail loudly instead of silently restoring the dependency.
- `REQ-003`: Production readiness semantics and the 128 MB threshold stay unchanged, and the critical-disk behaviour of the real health route stays covered by `tests/eventbus/test_eventbus_health.py`.
- `REQ-004`: The cause is confirmed with a measured value: the free space of the temporary filesystem is sampled during a full run, and the result is recorded in this Plan's Execution Status notes.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/deploy/test_setup_services_eventbus.py` | Modify `_write_configs` to set the sandbox `retention_free_disk_critical_mb` to 1 and fail when the line is absent, and modify `test_setup_services_accepts_real_health_payload` to supply a fixed free-disk reading. | The sandbox config copies the 128 MB critical gate and the in-process test reads the host disk, so both can see `readiness: false` on a low-space host. | `REQ-001`, `REQ-002`, `REQ-004`, `AC-1`, `AC-2`, `AC-4` | `_write_configs` copies `config/eventbus.toml` with only port and path replacements; `test_setup_services_accepts_real_health_payload` asserts `payload["readiness"] is True` at the `make_eventbus_client` call; a 64 MB stand-in made it fail (checked in Step 2) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tests/eventbus/conftest.py` | The `free_disk_band` fixture is the precedent: a 900 MB reading above the warning gate, applied by `monkeypatch` on `shutil.disk_usage`. | `REQ-001` |
| `scripts/eventbus/health_route.py` | `_signal_level` (low-water: critical at or below the threshold) and the `readiness = False` condition define what the tests must neutralize. | `REQ-001`, `REQ-002`, `REQ-003` |
| `scripts/eventbus/config.py` | The validation rejects a retention threshold at or below 0, so 0 is not an option, and requires warning greater than critical. | `REQ-002` |
| `config/eventbus.toml` | Holds the line `retention_free_disk_critical_mb = 128` that the sandbox copy must replace exactly. | `REQ-002` |
| `tests/eventbus/test_eventbus_health.py` | Covers the free-disk signal bands and critical readiness; it must keep passing unchanged. | `REQ-003` |
| `tests/eventbus/eventbus_helpers.py` | `make_eventbus_client` and `eventbus_test_config` show that `db_path` is under `tmp_path` and that the helper offers no threshold override. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `test_setup_services_accepts_real_health_payload` passes when `shutil.disk_usage` reports 64 MB free, and still asserts the real payload's `liveness` and `readiness` are true.
- `AC-2` (`REQ-002`): The sandbox `eventbus.toml` written by `_write_configs` contains `retention_free_disk_critical_mb = 1`, and `_write_configs` raises if the source line is not found.
- `AC-3` (`REQ-003`): No file under `scripts/` or `config/` changes, and `tests/eventbus/test_eventbus_health.py` still passes (48 tests at plan time).
- `AC-4` (`REQ-004`): A full run sampled the `df` of the temporary filesystem at an interval, and the lowest value seen is recorded in the Execution Status notes with whether `free_disk_low` was reached.
- `AC-5` (`REQ-001`, `REQ-002`): `tests/deploy/test_setup_services_eventbus.py` passes in three consecutive full-suite runs.

## Tests
- `REQ-001`: `test_setup_services_accepts_real_health_payload` itself, run under a simulated low free-disk reading (detector: it failed before the change).
- `REQ-002`: `test_setup_services_healthy_start_passes` and `test_setup_services_accepts_real_health_payload` through the sandbox config; the guard in `_write_configs` fails the whole file if `config/eventbus.toml` drifts.
- `REQ-003`: `tests/eventbus/test_eventbus_health.py` unchanged.
- No new test function is added: the design adds no branch beyond the loud-failure guard, which every test of the file exercises through `_write_configs`.

## Documentation Impact
N/A: test-only change; no `docs/*.md` describes this test's disk assumption.

## Assumptions
- A critical gate of 1 MB is a valid value: the config validation requires every retention threshold greater than 0 and the warning gate (512) greater than the critical gate (`scripts/eventbus/config.py`) (Derived from confirmed evidence; checked in Step 2).
- With the warning gate still active, a host below 512 MB free makes `/health` return 503 with `readiness` true, and `deploy/setup_services.sh` accepts that case, as the capacity-only case of `test_setup_services_healthy_start_passes` already shows (Derived from confirmed evidence; checked in Step 2).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the free space of the temporary filesystem actually fell to the critical gate during the failing full run. | No `df` reading from the failing run. | Phase 3: sample `df` of the temporary filesystem during a full run and record the lowest value (`REQ-004`). | False |
| UNK-02 | Whether `test_setup_services_healthy_start_passes` failed through the same free-disk signal; its payload was not captured with `degraded_reasons`. | The failing run's `degraded_reasons`. | Phase 3: if the three consecutive runs and the sampling show no failure after the change, the cause is accepted; otherwise capture the payload and amend this Plan. | False |
| UNK-03 | Whether a small tmpfs is the only trigger, or other tests leave large files under `/tmp/pytest-of-*` during a full run. | Per-test temporary directory sizes. | Phase 3 sampling shows the trend; a retention change would be a separate issue. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/deploy/test_setup_services_eventbus.py` | Modify | Low: one test module; no other file imports it | N/A | N/A | not applicable (rsynced) |

## Design
- Target choice (Derived from confirmed evidence; checked in Step 3): the in-process test patches `shutil.disk_usage` through `monkeypatch` with the same 900 MB reading as `free_disk_band`, inside the test so no conftest or helper changes; the sandbox subprocess cannot be patched in-process, so its config copy carries the smallest valid critical gate (1).
- Replacement guard: `_write_configs` already replaces text with `str.replace`, which is silent when the line is missing; the new replacement checks the source line is present and raises otherwise (`REQ-002`).
- Alternative not chosen: promoting `free_disk_band` to a shared fixture (touches `tests/conftest.py` and `tests/eventbus/conftest.py`; out of scope).
- Alternative not chosen: setting the critical gate to 0; rejected by the config validation.
- Predictable fallout check (Step 3): module size gate and skill size gate apply to `scripts/`, `tools/`, and covered instruction files only, so not affected: the target is a test file; pinned counts: not affected: no list or inventory changes; tool inventory: not affected: no tool added or removed; generated blocks: not affected: no generated-reference domain changes. Consumer scan: not affected: no symbol is renamed or removed; `deploy/setup_services.sh` only mentions the test in a comment.
- Complexity: Path A (one file, no public interface, no schema). Direct verification found the target imports `db.schema_sql` and `eventbus.db_tools` and has no importer in `tests/`, `tools/`, `scripts/`, or `.github`.

## Implementation steps
1. **Phase 1: Sandbox config**
   - [ ] Replace the `retention_free_disk_critical_mb = 128` line in the sandbox copy with `retention_free_disk_critical_mb = 1` inside `_write_configs`, and raise when the line is absent (`REQ-002`; `tests/deploy/test_setup_services_eventbus.py`).
2. **Phase 2: In-process payload test**
   - [ ] Add a `monkeypatch` of `shutil.disk_usage` that supplies a 900 MB-free reading to `test_setup_services_accepts_real_health_payload` before the app is built, with a comment citing `free_disk_band` (`REQ-001`; `tests/deploy/test_setup_services_eventbus.py`).
3. **Phase 3: Verification**
   - [ ] Run `tests/deploy/test_setup_services_eventbus.py` normally and under a 64 MB stand-in, then run `tests/eventbus/test_eventbus_health.py` (`REQ-001`, `REQ-002`, `REQ-003`; `tests/deploy/test_setup_services_eventbus.py`).
   - [ ] Run the full suite three times while sampling `df` of the temporary filesystem, and record the lowest reading in the Execution Status notes (`REQ-004`; `tests/deploy/test_setup_services_eventbus.py`).
   - [ ] Hand off the deployment of `tests/` to `skills/deploy/SKILL.md`: the change must be committed and pushed first, and deploying is the user's decision (it has an approval gate); `deploy/deploy.sh` rsyncs `tests/` (`REQ-003`; `tests/deploy/test_setup_services_eventbus.py`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tests/deploy/test_setup_services_eventbus.py` | Integration: real app in process and as a sandbox subprocess | `uv run pytest tests/deploy/test_setup_services_eventbus.py -q -p no:cacheprovider` | 7 passed | 7 passed (normal disk, two runs) |
| `tests/deploy/test_setup_services_eventbus.py` | Detector: the in-process test under a 64 MB free-disk stand-in, loaded with a one-off `-p` plugin that replaces `shutil.disk_usage` | `PYTHONPATH=<plugin dir> uv run pytest -p <plugin> tests/deploy/test_setup_services_eventbus.py -q -p no:cacheprovider` | 7 passed after the change | 1 failed, 6 passed before the change (fails before the fix) |
| `tests/eventbus/test_eventbus_health.py` | Unit: free-disk bands and critical readiness | `uv run pytest tests/eventbus/test_eventbus_health.py -q -p no:cacheprovider` | 48 passed, unchanged | 48 passed |
| `tests/deploy/test_setup_services_eventbus.py` | Diff-scoped coverage | N/A: no `scripts/` Python target | N/A | N/A: no `scripts/` Python target |
| Full suite | Regression: no new failure against `tools/known_test_failures_baseline.txt`, three consecutive runs | `uv run pytest -q -p no:cacheprovider` | no new failure | Not run on host at plan time: a full run takes about 22 minutes; the 2026-12-24 run showed the two target failures only; hand off to the implementation phase |

## Risks
- **Risk**: A critical gate of 1 MB in the sandbox hides a real disk-related readiness regression in the gate path. → **Mitigation**: the critical-disk behaviour of the real route stays covered by `tests/eventbus/test_eventbus_health.py` (48 tests, unchanged); the gate tests only need the readiness predicate.
- **Risk**: `config/eventbus.toml` changes the line text, so the sandbox replacement silently stops applying. → **Mitigation**: the replacement raises when the source line is absent, so every test of the file fails loudly.
- **Risk**: The cause is not the free-disk signal (UNK-01, UNK-02), so the change leaves the intermittent failure. → **Mitigation**: Phase 3 requires three consecutive full runs with `df` sampling; if a failure remains, capture the payload and amend this Plan instead of guessing a second fix.
- **Risk**: A patch of `shutil.disk_usage` leaks into other tests. → **Mitigation**: apply it through `monkeypatch`, which restores the real function after the test, as `free_disk_band` does.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the sandbox critical free-disk gate with 1 and guard the replacement in `_write_configs` of `tests/deploy/test_setup_services_eventbus.py`. | Completed | — | 20261226-022943 |  |
| 2 | Supply a fixed free-disk reading to `test_setup_services_accepts_real_health_payload` in `tests/deploy/test_setup_services_eventbus.py`. | Completed | — | 20261226-022943 |  |
| 3 | Verify the file normally and under the low-disk stand-in, sample `df` over three full runs, and hand off the deployment of `tests/`. | Completed | — | 20261226-022943 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-184949_01_tests_deploy_test_setup_services_eventbus.py.md | 1,2,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-175013_deploytest001_setup-services-test-disk.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-182932
- **Evidence revision**: 83a48f5bde3ab1349b7859eb3561e5768a786bf4
- **Related target files**: `tests/deploy/test_setup_services_eventbus.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes (remove the host dependency); Implementation Intent | `tests/deploy/test_setup_services_eventbus.py` | 2, 3 | AC-1, AC-5 | `tests/deploy/test_setup_services_eventbus.py` | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes (remove the host dependency); Constraints | `tests/deploy/test_setup_services_eventbus.py` | 1, 3 | AC-2, AC-5 | `tests/deploy/test_setup_services_eventbus.py` | Derived from confirmed evidence |
| REQ-004 | Issue Required Changes (reproduce and record `df`); Unresolved Questions | `tests/deploy/test_setup_services_eventbus.py` | 3 | AC-4 | `tests/deploy/test_setup_services_eventbus.py` | Needs confirmation |
| REQ-003 | Issue Constraints (production semantics unchanged) | N/A: verification only, no file row | 3 | AC-3 | `tests/eventbus/test_eventbus_health.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-184949 -->
