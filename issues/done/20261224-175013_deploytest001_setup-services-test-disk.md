# Make the setup_services Event Bus readiness tests independent of host free disk space

## Priority
Medium

## Summary
Two tests in `tests/deploy/test_setup_services_eventbus.py` failed once in a full `pytest` run and then passed when the file was rerun alone. Confirm the cause (suspected: the host free-disk signal of the real `/health` payload) and make the tests deterministic.

## Background
- Full run on 2026-12-24 (after the Python 3.14 migration and deploy): `2 failed, 20765 passed, 14 skipped` (`uv run pytest -q -p no:cacheprovider`, 22m22s). The two failures were `test_setup_services_healthy_start_passes` and `test_setup_services_accepts_real_health_payload` (`Operationally observed`).
- Both failures reported `readiness` as `False` in the `/health` payload (`assert payload["readiness"] is True` at `tests/deploy/test_setup_services_eventbus.py:347`; the other test saw `"readiness":false` in the gate output) (`Operationally observed`).
- Rerunning the file twice right after the full run failed the same two tests; later reruns passed all 7 tests (`7 passed`, twice). Running `-k accepts_real` alone also passed (`Operationally observed`).
- `scripts/eventbus/health_route.py:255` computes the `free_disk_low` signal from `shutil.disk_usage(os.path.dirname(config.db_path))`, and `health_route.py:332-340` sets `readiness = False` when that signal is `critical`. The critical threshold is `retention_free_disk_critical_mb = 128` (`scripts/eventbus/config.py:150`, `config/eventbus.toml:71`) (`Explicit in code`).
- The failing test builds the real app through `make_eventbus_client(app_dir, ...)` with `app_dir` under `tmp_path`, so the measured filesystem is where pytest's temporary directory lives. On this host `/tmp` is a 1.9G tmpfs; it showed 583M used (31%) after the failing run (`df -h /tmp`) (`Operationally observed`).
- Related completed work on the same test file concerned shortening waits and the Writer start, not disk space: `implementations/done/20261221-100522_02_tests_deploy_test_setup_services_eventbus.py.md` and `implementations/done/20261207-102141_24_tests_deploy_test_setup_services_eventbus.py.md`.

## Problem
The tests fail intermittently with `readiness: false` and pass on rerun, so a red full run cannot be trusted to mean a real regression. The suspected mechanism is that the test depends on the free space of the host filesystem holding pytest's temporary directory, which a full run can fill. The free space at the moment of failure was not measured, so this is not confirmed.

## Reason for Change
The failure appeared in the first full run after the Python 3.14 migration and deploy, and cost an investigation to show it was unrelated to the migration. Any later full run can hit it again. It is not time-critical because a rerun passes and production behaviour is unaffected.

## Implementation Intent
First confirm the cause by measuring free space on the temporary-directory filesystem and the `free_disk_low` signal during a full run. If confirmed, make the tests independent of the host: the readiness gate contract under test should not vary with the free space of the machine running the suite (for example by fixing the disk signal for these tests). Keep the production readiness semantics (a critical disk shortage makes readiness false) unchanged and covered by its existing tests.

## Target Files or Areas
- `tests/deploy/test_setup_services_eventbus.py`
- `tests/eventbus/eventbus_helpers.py` (`make_eventbus_client`), only if the fix belongs in the shared helper
- `scripts/eventbus/health_route.py` and `scripts/eventbus/config.py` are read-only references for the signal and its threshold

## Required Changes
- Reproduce: record `df` of the temporary-directory filesystem and the health payload `degraded_reasons` / signals when the two tests fail inside a full run.
- If the free-disk signal is the cause, remove the dependency on host free space from the two tests, without changing production code behaviour.
- If another cause is found, record it in this issue's follow-up plan and fix that cause instead.

## Constraints
- Production readiness semantics must not change: `free_disk_low == critical` still makes readiness false (ADR-006 INV-22 tiers).
- No change to the 128 MB production threshold to make tests pass.
- The tests must stay valid on hosts with small tmpfs and on hosts with large disks.

## Acceptance Criteria
- The cause is identified with evidence (a measured value or a captured signal), not only inferred.
- Both tests pass in three consecutive full-suite runs, including a run started with a deliberately small free space on the temporary-directory filesystem if the cause is the disk signal.
- A test that asserts the critical-disk behaviour of the real health route still exists and passes.
- `uv run python tools/run_validation_gates.py` reports no failure for the changed files.

## Testing Expectations
- Run `uv run pytest tests/deploy/test_setup_services_eventbus.py` alone and as part of the full suite.
- Run the existing Event Bus health tests (`tests/eventbus`) to confirm the production semantics are unchanged.
- Lint and type checks per `rules/toolchain.md` for the changed test files.

## Documentation Impact
No documentation update is expected. If the fix adds a test-environment assumption (for example a documented minimum free space), record it where the test setup is documented; otherwise none.

## Out of Scope
- Changing production Event Bus health logic or thresholds.
- The Python 3.14 migration, the deploy, and other failures from the same run (none remained).
- Cleaning `/tmp/pytest-of-*` retention policy for the whole suite, unless the confirmed cause requires it (then file it separately).

## Dependencies
N/A: none (no open issue or plan touches this test file; the completed items named in Background are context only).

## Unresolved Questions
- 不明: the free space of the temporary-directory filesystem at the moment of failure was not measured; the disk-signal cause is a hypothesis (`Needs confirmation`, Confidence: Low to Medium).
- 不明: whether the fault depends on the host's small tmpfs only, or also on other tests leaving large files in `/tmp/pytest-of-*` during a full run.

## AI Implementation Instruction
Do not change production code or thresholds. Measure first; fix only what the measurement confirms. Keep changes to the two failing tests and, if needed, one shared test helper. If the cause is not the disk signal, stop and report what was found instead of guessing a fix.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-175013
- **Related target files**: `tests/deploy/test_setup_services_eventbus.py`, `tests/eventbus/eventbus_helpers.py`
