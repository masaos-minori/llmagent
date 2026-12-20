# Make the archive-retention cadence claims match the unwired sweeps

## Priority
Medium

## Summary

`docs/41_db/db_06` section 7 states `purge_archive_artifacts()` "runs on the same weekly schedule as `purge_corrupt_archives()`" while the same file's "Note on retention" states rotation archives "have no automatic cleanup", and `scripts/db/maintenance.py`'s cadence table lists both sweeps as Weekly — yet no production path in the repository calls either sweep, per the maintainer's own recorded decision.

## Background

`rg "purge_archive_artifacts|purge_corrupt_archives"` across `scripts/ deploy config tools init.d` matches only `scripts/db/maintenance.py` (definitions plus the "Typical maintenance schedule" docstring lines that list both as Weekly), `scripts/db/__init__.py` (re-exports), and `tests/db/test_db_maintenance.py`. `scripts/agent/services/db_maintenance_service.py` — the production maintenance surface — imports and calls `checkpoint_wal`, `vacuum_db`, `purge_old_sessions`, `run_retention`, and `recover_corruption`, and never references either sweep; the command layer exposes `purge` and `retention` for sessions only. `plans/done/20261115-054021_dbreview008_artifact-retention-gaps.md` records the decision explicitly (work item WI-008-1, 2026-11-16): add the six config keys, "do NOT schedule `purge_archive_artifacts()` weekly at this stage — no caller wired", and measured UNK-01 on the production host as no user crontab and only standard system-cron jobs. Re-measured on 2026-12-21: `crontab -l` reports no crontab, `systemctl list-timers` shows nothing matching, `/etc/cron.d` and `/etc/cron.daily` carry only standard jobs, and the configured archive directory `/opt/llm/db/archive` (from `config/agent.toml::sqlite_archive_dir`) does not exist — no rotation has run on this host. The contradiction is inside one file: `db_06` section 7 promises the weekly sweep of rotation archives, drill JSON artifacts, quarantine directories, and stale working files; the "Note on retention" in the same file says archives written by `rotate_all_dbs()`/`rotate_workflow_db()` "have no automatic cleanup — they accumulate indefinitely". `_sweep_rotation_archives` in `scripts/db/artifact_retention.py` globs exactly `{stem}_*{suffix}` excluding `{stem}_corrupt_*` — the same names `rotation._archive_db_file` produces — so both statements describe the same files. `db_07` section 12 and section 9 additionally describe the sweeps as operative ("an orphan left by a crashed run is removed by the stale-work sweep of `purge_archive_artifacts()`"). `tools/check_docs_consistency.py --domain db` reports `No issues found`: prose claims of this shape are not machine-checked.

## Problem

An operator reading the maintenance runbook cannot tell whether cleanup happens: the recovery docs promise the crashed-run backstop sweep, and the same domain's Note says nothing is automatic. Whichever way the operator resolves it, one of the two documents is wrong. The cadence table in `maintenance.py` reinforces the automation claim for functions nothing calls.

## Reason for Change

`dbreview008` landed the sweeps with scheduling deliberately left operator-side; the docs landed a weekly-cadence claim in the same release that the plan itself refused to wire. The residue is the docs asserting an automation the owner decided against, not the absence of wiring.

## Implementation Intent

Choose one cadence story and make all three texts say it: either state in `db_06` section 7, `db_07`, and the `maintenance.py` cadence table that these sweeps are operator-scheduled procedures with no in-repo caller (matching the "Note on retention"), or wire both sweeps into the maintenance job framework and expose them on the existing command surface so the weekly claim becomes true. In either case leave exactly one claim about `rotate_all_dbs()`/`rotate_workflow_db()` archives in `db_06`.

## Target Files or Areas

- `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` (section 7 paragraph and the "Note on retention")
- `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` (section 12 drill-artifact lifecycle, section 9 quarantine reference)
- `scripts/db/maintenance.py` (module docstring cadence table)
- `scripts/agent/services/db_maintenance_service.py` and the maintenance job framework, only under the wiring route

## Required Changes

- `db_06` section 7 and the "Note on retention" no longer contradict each other about automatic cleanup of rotation archives.
- The `maintenance.py` cadence table either drops the Weekly lines or the Weekly claim is backed by a real caller.
- `db_07`'s crashed-run backstop sentence states who runs the sweep.

## Constraints

- The sweep implementations, their six config keys, and their tests are landed and correct; this issue changes scheduling claims, not sweep behavior.
- The `*_corrupt_*` exclusion rule and the never-delete-the-newest protection stay as implemented.
- Any wiring route must respect the shutdown write-gate contract, since the sweeps delete files on the volume hosting the live databases.

## Acceptance Criteria

- `rg` over `docs/41_db/db_06*.md` yields one consistent claim about rotation-archive cleanup.
- Either the cadence table matches a real invocation path, or no cadence table claims weekly execution for an uncalled function.

## Testing Expectations

`uv run python tools/check_docs_consistency.py --domain db` and `tools/check_docs_structure.py`. No behavior tests unless the wiring route is chosen, in which case targeted pytest on `tests/db/test_db_maintenance.py` and `tests/agent/services/`.

## Documentation Impact

`db_06` and `db_07` are the change; the `maintenance.py` module docstring is the code-side doc.

## Out of Scope

- Production archive-directory growth measurement (the archive directory does not exist on this host; nothing is accumulating yet).
- The drill cadence, tracked as `UNK-01` in `db_07` section 12.
- `CorruptArchiveRetentionConfig` semantics, landed under `dbreview008`.

## Dependencies

- `issues/done/20261114-092857_dbreview008_artifact-retention-gaps.md` and `plans/done/20261115-054021_dbreview008_artifact-retention-gaps.md` (landed) — the sweeps and the recorded "do NOT schedule at this stage" decision this issue reports as docs residue.
- `issues/done/20261214-215050_ingestrev006_capacity-guard-inactive-production.md` (landed) — the precedent for filing implemented-but-unwired capacity controls.

## Unresolved Questions

- Docs-only restatement versus wiring the sweeps as maintenance jobs is the owner decision (`Needs confirmation`). What to check first: whether the operator runs the sweeps out-of-band on the production host, since `dbreview008` UNK-01 measured no cron on 2026-11-16 and this review re-measured the same on 2026-12-21.

## AI Implementation Instruction

Documentation-first fix unless the owner chooses wiring; do not add a scheduler or cron entry without that decision.

## Traceability

- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-055131
- **Related target files**: `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`, `scripts/db/maintenance.py`
