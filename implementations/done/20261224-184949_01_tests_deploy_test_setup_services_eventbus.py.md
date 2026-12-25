## Goal
Make the two Event Bus readiness tests of `tests/deploy/test_setup_services_eventbus.py` independent of the host free disk space: `REQ-001` (the in-process payload test reads the real `/health`), `REQ-002` (the sandbox Event Bus copies the 128 MB critical gate), and `REQ-004` (record the measured free space of the temporary filesystem during full runs).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `_write_configs` and `test_setup_services_accepts_real_health_payload` of the one target file, plus the verification runs of Plan Phase 3.
- Not in scope: any file under `scripts/` or `config/`, the `free_disk_band` fixture, and other tests.

## Assumptions
- A sandbox critical gate of 1 is valid: `scripts/eventbus/config.py` rejects every retention threshold at or below 0 and requires the warning gate (512) to be greater than the critical gate.
- With the warning gate active and the host below 512 MB free, `/health` answers 503 with `readiness` true, and `deploy/setup_services.sh` accepts that, as the capacity-only case of `test_setup_services_healthy_start_passes` shows.
- `scripts/eventbus/health_route.py` calls `shutil.disk_usage` through the `shutil` module attribute, so a `monkeypatch` of `shutil.disk_usage` reaches it, as `free_disk_band` in `tests/eventbus/conftest.py` relies on.
- Overlap check: no other Frozen Plan targets this file (`tools/check_plan_target_overlaps.py` lists none for it); compatible.

## Design decisions
- The in-process test supplies a 900 MB-free reading, the value `free_disk_band` uses (above the 512 MB warning gate), by `monkeypatch` inside the test; no conftest or helper is touched.
- The sandbox Event Bus runs as a subprocess, which no in-process stand-in reaches, so its config copy carries the smallest valid critical gate (1) and the replacement fails loudly when the source line is missing.

## Alternatives considered
- Promote `free_disk_band` to a shared fixture (rejected: touches `tests/conftest.py` and `tests/eventbus/conftest.py`, out of scope). Critical gate 0 (rejected: the config validation raises `ValueError`).

## Implementation
### Target file
`tests/deploy/test_setup_services_eventbus.py`

### Procedure
1. In `_write_configs`, replace the `retention_free_disk_critical_mb = 128` line of the copied `config/eventbus.toml` text with `retention_free_disk_critical_mb = 1`, and fail when the source line is absent.
2. In `test_setup_services_accepts_real_health_payload`, supply a fixed free-disk reading before the app is built.
3. Run the verification of Plan Phase 3 and record the sampled free space.

### Method
- Step 1: `_write_configs` already derives the sandbox `eventbus.toml` by `str.replace` on the repository file text (port and the three directories). Add one more replacement, held in a local `critical_line` (new), preceded by `assert critical_line in text` with a message that names `config/eventbus.toml`, so a changed source line fails every test of the file instead of silently restoring the dependency.
- Step 2: inside the test, before `make_eventbus_client` is called, `monkeypatch.setattr(shutil, "disk_usage", _supplied_disk_usage)` where `_supplied_disk_usage` (new) is a local function that ignores its path argument and returns a `SimpleNamespace` with `total`, `used`, and `free` for 2000, 1100, and 900 MB. `shutil` is already imported at module level; import `SimpleNamespace` locally in the test, like its other local imports. Add a comment that cites `free_disk_band` in `tests/eventbus/conftest.py` and states that the reading replaces the host's, and that `monkeypatch` restores the real function after the test.
- No new test function: the guard in step 1 runs through every test that calls `_prepare`.

### Details
- Do not change `scripts/eventbus/health_route.py`, `scripts/eventbus/config.py`, or `config/eventbus.toml`; they are read-only references.
- Keep the existing assertions (`liveness` and `readiness` true, then the gate run with the canned payload) unchanged.
- Keep the replacement text exactly `retention_free_disk_critical_mb = 1`; the warning gate line stays 512.

## Compatibility considerations
N/A: test-only change; no public interface, schema, or production behaviour changes.

## Security considerations
N/A: no credential, trust boundary, or external input is touched.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Before the change (baseline recorded in the Plan): `tests/deploy/test_setup_services_eventbus.py` gives 7 passed on a normal disk and `1 failed, 6 passed` under a 64 MB free-disk stand-in loaded with a one-off `-p` plugin.
- After the change: `uv run pytest tests/deploy/test_setup_services_eventbus.py -q -p no:cacheprovider` gives 7 passed, and the same run with the 64 MB stand-in plugin gives 7 passed.
- `uv run pytest tests/eventbus/test_eventbus_health.py -q -p no:cacheprovider` still gives 48 passed.
- `uv run ruff format --check` and `uv run ruff check` on the target file, then `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, per `rules/toolchain.md`.
- Three consecutive full runs (`uv run pytest -q -p no:cacheprovider`) while sampling `df` of the temporary filesystem at a fixed interval; record the lowest reading and whether `free_disk_low` was reached.

## Completion criteria
- `_write_configs` writes `retention_free_disk_critical_mb = 1` into the sandbox config and raises when the source line is absent.
- `test_setup_services_accepts_real_health_payload` passes with the free-disk stand-in at 64 MB.
- The target file passes in three consecutive full runs, and the lowest sampled free space is recorded in the Execution Status notes.
- No file outside `tests/deploy/test_setup_services_eventbus.py` changed.

## Out of Scope
- Production Event Bus health logic and thresholds; the shared `free_disk_band` fixture; the retention of `/tmp/pytest-of-*`; the Python 3.14 migration.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the sandbox critical free-disk gate in `_write_configs` and guard the replacement. | Completed | 20261226-011943 | 20261226-011943 | Applied: _write_configs holds the source line in local critical_line, asserts it in text with a message naming config/eventbus.toml, then replaces retention_free_disk_critical_mb = 128 with retention_free_disk_critical_mb = 1 (warning gate stays 512); guard runs through every test calling _prepare |
| 2 | Supply the fixed free-disk reading to `test_setup_services_accepts_real_health_payload`. | Completed | 20261226-011943 | 20261226-011943 | Applied: before make_eventbus_client the test monkeypatches shutil.disk_usage with a local _supplied_disk_usage returning SimpleNamespace(total/used/free = 2000/1100/900 MB), mirroring free_disk_band in tests/eventbus/conftest.py; SimpleNamespace imported locally; monkeypatch restores the real function after the test |
| 3 | Run the target file normally and under the 64 MB stand-in, then the Event Bus health tests, ruff, and mypy. | Completed | 20261226-011943 | 20261226-011943 | Normal run: 7 passed; 64 MB one-off -p stand-in plugin run (plugin outside repo): 7 passed (pre-change baseline under the stand-in was 1 failed, 6 passed); tests/eventbus/test_eventbus_health.py: 48 passed; ruff format --check + ruff check on the target file: pass; mypy --no-namespace-packages scripts/ tests/eventbus tools: Success, no issues in 687 source files |
| 4 | Run the full suite three times while sampling `df` of the temporary filesystem, and record the lowest reading. | Completed | 20261226-022935 | 20261226-022935 | Three consecutive full runs (uv run pytest -q -p no:cacheprovider, serial) on 2026-12-25: run1 exit=1 16:30:30-16:47:49Z, run2 exit=1 16:47:49-17:05:17Z, run3 exit=1 17:05:17-17:22:53Z, each 8 failed 20858 passed 10 skipped in ~17 min; the 8 failures are the identical pre-existing set in every run (tests/deploy/test_init_db_schema_gate.py x5, test_init_db_eventbus_schema.py x3; Python 3.13 prod venv eager-evaluates the scripts/db/helper.py SQLiteHelper annotation, repo targets 3.14; separate follow-up issue, not blocking per the plan criterion that the target file passes); target file test_setup_services_eventbus.py has no FAILED line in any of the three runs (passes in all three); df of /tmp sampled every 30 s (105 samples 16:30:30-17:22:30Z): lowest reading 297449 MB free, highest 298523 MB; free_disk_low (512 MB warning gate) not reached; /tmp is on /dev/sda3 with real host free space, not the 1.9G tmpfs the plan assumed (environment drift, recorded as-is); logs in /tmp/opencode/deploytest001-step4/ |
| 5 | Hand off the deployment of `tests/` to `skills/deploy/SKILL.md` after the change is committed and pushed; deploying is the user's decision. | Completed | 20261226-022935 | 20261226-022935 | Hand-off recorded: deploying tests/ to the production host goes through skills/deploy/SKILL.md (deploy/deploy.sh rsyncs tests/); it requires this change committed and pushed first and deploying is the user's decision behind an approval gate, so it was not executed in this batch; flagged in the Final Report for user approval |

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
- **Requirement ID**: REQ-001, REQ-002, REQ-004
- **Source issue**: issues/20261224-175013_deploytest001_setup-services-test-disk.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/done/20261224-182932_deploytest001_setup-services-test-disk.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-184949
- **Related target files**: `tests/deploy/test_setup_services_eventbus.py`
