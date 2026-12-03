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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Depends on Plan row 1 |
| 2 | Add or update tests per Validation plan (companion `tests/db/test_db_maintenance.py`) | Pending | — | — | — |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | — |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | — |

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
