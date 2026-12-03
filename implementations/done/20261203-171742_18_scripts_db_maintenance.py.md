## Goal

Make the DB layer the measurement point for the capacity metrics: store size, WAL sidecar size, free disk at the DB directory, growth from two samples, the report-only backup-age value, and the integrity condition, on the cycle that already runs, and feed the shared revalidation tracker (REQ-001, REQ-006, REQ-008, REQ-009, AC-3).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `scripts/db/maintenance.py`. The vocabulary it reads and the thresholds it uses are other Plan rows.

## Assumptions
- Numeric values stay unconfirmed (UNK-01); the collector classifies against whatever the thresholds provide, and a `None` threshold assigns no level.
- Growth needs two samples, so the previous sample is held as in-process state; no table or file is added for it.
- Backup age has no producer in this repository, so the value stays `None` and is classified report-only; it is never read by a write path (REQ-006).

## Design decisions
- The collector lives here because this module already owns the maintenance cycle and `DbMaintenanceConfig.from_mapping()`, and it is the only place with a periodic pass over the stores reachable through the DB layer.
- Integrity failure is reported immediately as `critical`, bypassing the revalidation counts, by calling the existing owner `scripts/db/recovery.py` `run_integrity_check()` rather than adding a second integrity check.
- Measurement is separated from classification: the collector produces values and calls `classify()` from the shared vocabulary, so no level rule is duplicated here.
- The tracker is fed per store through the store-to-path map, so the revalidation counts are per store, not process-wide.

## Alternatives considered
- Measuring in `scripts/db/rotation.py` — rejected: rotation runs only on a rotation event, not on the maintenance cycle, and it is a reference file in this Plan.
- Persisting the previous sample in a table — rejected: no schema change is planned, and the growth rule only needs the last sample of the running process.

## Implementation
### Target file
`scripts/db/maintenance.py`
### Procedure
- Add a measurement step that runs on the existing maintenance cycle for each store in the store-to-path map.
- Compute file size, WAL sidecar size, free disk at the DB directory, growth from the previous sample, and the report-only backup-age value; call the existing integrity check.
- Pass each value with its thresholds to `classify()` and feed the tracker.
### Method
- `Path.stat().st_size` for the DB file and the `-wal` sidecar, `shutil.disk_usage(db_path.parent).free` for free disk, and the stored previous sample for growth.
- The step is additive: the existing maintenance functions keep their own responsibilities and are not called through a new gate.
### Details
- A store with no configured threshold yields no level, so an unconfigured metric does not change the cycle's behavior.
- Backup age is reported only; the collector does not fabricate a value, and a `None` value assigns no level.
- Finding recorded during verification: the plan lists `retention_lag` as a metric and `CapacityThresholds` defines
  its pair, but this row's procedure measures size, WAL size, free disk, growth, backup age, and integrity only,
  and no other Plan row produces a lag value. A configured retention-lag pair is therefore read and validated
  and never compared with a measurement. The configuration blocks name the keys because the typed class defines
  them; the measurement point needs a follow-up issue, so nothing is invented here.
- Correction to the plan claim that this module "owns the maintenance cycle": no periodic cycle exists in the
  repository. The maintenance functions are called on demand by `scripts/agent/services/db_maintenance_service.py`
  and by the CLI commands, and that service is not a Plan target row, so this row exposes the measurement step
  (`CapacityCollector.collect()`) and adds no call site. The processes that are Plan targets (rows 27 and 29) are
  the ones that call the collector for their own stores.
- Execution note on the store level: a metric contributes a level only when it is both measured and configured,
  so a store whose every pair is unconfigured reports no level while a store with configured pairs reports `ok`
  when nothing crosses a threshold. The two cases are different and the classification keeps them apart.
- Execution note on the sidecar name: the WAL sidecar is `{db_path}-wal`, so it is resolved by appending the
  suffix to the path, not with `Path.with_suffix`.
- Execution note on size: the module is 30832 B after the collector, inside `tools/check_module_size.py`'s
  32768 B limit. No `*_db_path` field was added, so the DB-count claim is unchanged.

### Companion test files
- `tests/db/test_db_maintenance.py`
  - Procedure: add measurement cases for size, WAL size, free disk, growth from two samples, and the immediate-critical integrity case.
  - Validation: `uv run pytest tests/db/test_db_maintenance.py` reports the new cases passing.

## Compatibility considerations
- The module has 9 importers; the measurement step is additive and no existing maintenance function changes signature or return value.
- Do not add a `*_db_path` field here: `tools/check_docs_consistency.py` derives the SQLite database count from `DbConfig`, and a new field would change the DB count claims.

## Security considerations
- Reads the filesystem the maintenance cycle already reads; no new boundary. `bandit` reports no finding on this module.

## Rollback considerations
- Revert the commit; the collector has no consumer before the admission call sites land.

## Validation plan
- `uv run pytest tests/db/test_db_maintenance.py`
- `uv run ruff check`, `uv run mypy`, `uv run python tools/check_module_size.py`

## Completion criteria
- Every metric the vocabulary names is measured for each store in scope, the tracker receives the samples, and an integrity failure is classified critical immediately (AC-3, AC-4).

## Out of Scope
- The vocabulary module, the thresholds, write admission, and readiness reporting.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-03 | 2026-12-03 | StoreMeasurement and CapacityCollector added; the step is exposed as a callable because no periodic cycle exists in the repository. Integrity uses the existing run_integrity_check owner. No call site added: the Agent service is not a Plan target row. |
| 2 | Add or update tests per Validation plan (companion `tests/db/test_db_maintenance.py`) | Completed | 2026-12-03 | 2026-12-03 | TestCapacityCollector added (13 cases): size, WAL sidecar, free disk, growth from two samples, unmeasured backup age and retention lag, unconfigured thresholds, direction rule, immediate-critical integrity, per-store revalidation counts, skipped stores. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-03 | 2026-12-03 | tests/db/test_db_maintenance.py reports 142 passed; ruff, mypy, check_module_size.py (30832 B of 32768) and the validation gates pass. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 2026-12-03 | 2026-12-03 | documentation is out of scope for this row; the measurement-point prose is Plan row 47. |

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
- **Requirement ID**: `REQ-001`, `REQ-006`, `REQ-008`, `REQ-009`, `AC-3`
- **Source issue**: `issues/20261127-085934_amem006_sqlite-capacity-policies.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-155954_amem006_sqlite-capacity-policies.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-171742
- **Related target files**: `scripts/db/maintenance.py`, `tests/db/test_db_maintenance.py`
