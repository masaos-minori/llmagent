## Goal
Replace the audit capacity module's own states, direction table, and level function with the shared `CapacityLevel` vocabulary, and make free disk a megabyte measure, so the Writer classifies each reading through the shared direction rule and `classify()` (`REQ-001`, `REQ-002`, `REQ-003`; AC-1, AC-2, AC-3).

## Scope
**Release unit**: capacity-vocabulary

- **In scope**: `scripts/audit_store/capacity.py` and its companion test `tests/audit_store/test_capacity.py`.
- **Not in scope**: the configuration keys (row 3), the Writer server and the socket client (rows 6 and 7), and the health mapping (row 13); they are separate procedures of the same release unit.

## Assumptions
- The release unit `capacity-vocabulary` spans rows 1 to 16: removing the `STATE_*` constants and renaming the threshold and reading fields breaks `scripts/audit_store/writer_server.py`, `scripts/audit_store/socket_writer.py`, `scripts/mcp_servers/health_response.py`, and their tests until every member lands, so the unit is validated after the last member procedure, not after this one.
- The shared `classify()` returns no level only when a value or a threshold is missing (`scripts/shared/capacity_metrics.py`); the thresholds here are always set, so a missing level can come only from a code defect and is mapped to `critical` (fail closed).
- The measure names `store_size`, `wal_size`, and `free_disk` stay: the reason strings built from them (for example `store_size=4096 critical`) are pinned by `tests/audit_store/test_capacity.py`.
- A reason string now carries `warning` where it carried `degraded`; the worst-level measures still decide the reasons.

## Design decisions
- The capacity module keeps three audit-specific parts and reuses the rest of the shared module: the measure-to-metric map, the unreadable-measure rule, and the worst-of aggregation with a local rank over `CapacityLevel`.
- Each measure is classified by the shared `classify()` using the direction `direction_for()` returns for its shared metric (database size for `store_size`, WAL size for `wal_size`, free disk for `free_disk`); the module no longer defines `HIGH_WATER`, `LOW_WATER`, or `SEVERITY_DIRECTION`.
- Free disk is read in MB (`shutil.disk_usage(...).free` over `BYTES_PER_MB`), the canonical unit of the shared free-disk metric, so the reading, the threshold pair, and the configuration keys share one unit.

## Alternatives considered
- Keep a local direction table and call only the shared `classify()`: rejected, because it keeps a second source of the direction rule that `check_pair_direction` and the other stores already take from the shared module.
- Add a worst-of helper to `scripts/shared/capacity_metrics.py`: rejected, because the Issue and the Plan keep the shared module unchanged.

## Implementation
### Target file
`scripts/audit_store/capacity.py`

### Procedure
1. Update the module docstring: the states are `ok`, `warning`, and `critical`; levels, direction, and per-measure classification come from `scripts/shared/capacity_metrics.py`; every size and free-disk reading is in MB; remove the sentence that says the state names and direction diverge from the shared vocabulary.
2. Import from `shared.capacity_metrics` the names `CapacityLevel`, `METRIC_DB_SIZE`, `METRIC_FREE_DISK`, `METRIC_WAL_SIZE`, `direction_for`, and `classify` (the last under the alias `shared_classify` (new), because this module defines its own `classify`).
3. Delete `STATE_HEALTHY`, `STATE_DEGRADED`, `STATE_CRITICAL`, `HIGH_WATER`, `LOW_WATER`, and `SEVERITY_DIRECTION`; keep `MEASURE_STORE_SIZE`, `MEASURE_WAL_SIZE`, `MEASURE_FREE_DISK`, `MEASURES`, `WINDOW_MAX_ENTRIES`, `PERCENTILES`, `BYTES_PER_MB`, and `_UNREADABLE`.
4. Add the mapping `_SHARED_METRIC` (new) from each measure name to its shared metric name, and rewrite `_RANK` over `CapacityLevel` (`OK` 0, `WARNING` 1, `CRITICAL` 2).
5. In `Thresholds`, replace `free_disk_warning_percent` and `free_disk_critical_percent` with `free_disk_warning_mb` and `free_disk_critical_mb` (floats) and update `Thresholds.measures`; in `Reading`, replace `free_disk_percent` with `free_disk_mb` and update `Reading.measures`; type `Decision.state` as `CapacityLevel`.
6. Rewrite `_level` to return a `CapacityLevel`: a missing value is `CapacityLevel.CRITICAL`; otherwise call `shared_classify` (new) with the shared direction for the measure and map a missing level to `CapacityLevel.CRITICAL`.
7. In `_reason` print the level through its string value; in `classify` rank levels with `_RANK` and report the reasons of the worst measures only when that level is above `CapacityLevel.OK`.
8. Replace `_free_percent` with `_free_mb` (new), which returns the free bytes of the directory over `BYTES_PER_MB` or None when `shutil.disk_usage` raises `OSError`; call it in `sample` for `free_disk_mb`.

### Method
- Edit the module in place; keep `Window`, `_nearest_rank`, `_size_mb`, `sample`'s other fields, and the public names `Thresholds`, `Reading`, `Decision`, `classify`, and `sample`.
- Do not add an import from `db`, `agent`, `mcp_servers`, or `rag` (the `audit-store-is-leaf` contract); the new import is from `shared`, which `audit_store` may use.

### Details
Target shape of the classification core (names that exist after the edit):

- `_level(measure, value, warning, critical)` returns `CapacityLevel.CRITICAL` for a missing value, else the level the call `shared_classify` (new) makes with `value`, `warning`, `critical`, and `direction_for(_SHARED_METRIC[measure])` returns, with a missing level treated as `CapacityLevel.CRITICAL`.
- `classify(reading, thresholds)` builds `decided` per measure exactly as today, takes `worst = max(decided.values(), key=lambda level: _RANK[level])`, and lists the reasons of the measures whose rank equals the worst rank when the worst rank is above `_RANK[CapacityLevel.OK]`.
- The reason text is `f"{measure}={shown} {level.value}"` where `shown` is `unreadable` for a missing value.

The free-disk reading is megabytes of free space, a low-water measure: a smaller value is worse, so the shared direction for the free-disk metric already gives warning above critical.

### Companion test files
- `tests/audit_store/test_capacity.py`
  - Procedure: Import `CapacityLevel` from `shared.capacity_metrics`; build `THRESHOLDS` with `free_disk_warning_mb=4096.0` and `free_disk_critical_mb=1024.0`; in `HEALTHY` and `_reading` use the key `free_disk_mb` with a neutral value of `100000.0`; replace every `mod.STATE_HEALTHY`, `mod.STATE_DEGRADED`, and `mod.STATE_CRITICAL` with `CapacityLevel.OK`, `CapacityLevel.WARNING`, and `CapacityLevel.CRITICAL`; move the four free-disk boundary rows to MB (4096.0 is `WARNING`, 4097.0 is `OK`, 1024.0 is `CRITICAL`, 1025.0 is `WARNING`); change the sample-based and worst-of tests to the `free_disk_mb` field; add a case that an unreadable free-disk reading (None) is `CRITICAL` with the reason `free_disk=unreadable critical`, a case that `Decision.state` is a `CapacityLevel`, and a case that `mod.sample` reports a positive `free_disk_mb` for a temporary directory.
  - Validation: `uv run pytest tests/audit_store/test_capacity.py -v` (valid once the release unit has landed because the module imports are shared).

## Compatibility considerations
- The state values change from `healthy`, `degraded`, `critical` to `ok`, `warning`, `critical`, the threshold and reading field names change, and the module no longer exports `STATE_*`; every importer is a row of this release unit (`scripts/audit_store/writer_server.py`, `scripts/audit_store/socket_writer.py`, `scripts/mcp_servers/health_response.py`, and the tests listed in the Plan), found by the consumer scan.
- No persisted data and no running process carries the old names: the Writer is not running and `/opt/llm/db/audit.sqlite` does not exist.

## Security considerations
N/A: the change reads file sizes and free space only; no path, identity, or secret is added to a reading or a reason.

## Rollback considerations
Revert the commit of the release unit; the module has no persisted state, so no data migration is needed.

## Validation plan
- `uv run pytest tests/audit_store/test_capacity.py -v` after the unit's last row lands.
- `uv run ruff format scripts/audit_store/capacity.py && uv run ruff check scripts/audit_store/capacity.py && uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`.
- `PYTHONPATH=scripts uv run lint-imports` (the module imports only `shared`).
- `rg -n 'STATE_(HEALTHY|DEGRADED|CRITICAL)|HIGH_WATER|SEVERITY_DIRECTION|free_disk_percent' scripts/audit_store/capacity.py` finds nothing.

## Completion criteria
- The module defines no state string, direction table, or local level function and takes the level and the direction from `shared.capacity_metrics`.
- An unreadable measure classifies as `CapacityLevel.CRITICAL`, and the worst contributing measure decides the level and the reasons.
- Free disk is read, thresholded, and reported in MB; `Thresholds` and `Reading` carry `free_disk_warning_mb`, `free_disk_critical_mb`, and `free_disk_mb`.
- `tests/audit_store/test_capacity.py` pins the new levels, the MB boundaries, the unreadable measure, and the worst-of rule.

## Out of Scope
- The configuration loader and shipped keys (rows 3 and 4), the Writer server and its tracker (row 6), the socket client (row 7), the health mapping (row 13), and documents (rows 17 to 19).
- Any change to `scripts/shared/capacity_metrics.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261209-150053 | 20261209-153015 | Step 2: stale check clean 2026-12-09; baseline git status clean Files: scripts/audit_store/capacity.py |
| 2 | Update `tests/audit_store/test_capacity.py` per the companion procedure | Completed | 20261209-150157 | 20261209-153015 | tests/audit_store/test_capacity.py updated; targeted run 28 passed; Files: tests/audit_store/test_capacity.py |
| 3 | Run the validation sequence (`rules/toolchain.md`) after the release unit has landed | Completed | 20261209-150157 | 20261209-153015 | release unit capacity-vocabulary: rows 1 to 16 ruff clean; lint-imports 10 kept; mypy: 6 errors in socket_writer, health_response, writer_server attributed to later members (rows 6, 7, 13), allowed red state; row stays In Progress until the end-of-unit run end-of-unit run 2026-12-09: 18630 passed, 22 failed; all 22 are tests/audit_store/test_maintenance_cli.py reading the stale deployed /opt/llm/config/audit_writer.toml (old percentage keys, rejected by the new loader); with AUDIT_WRITER_CONFIG_PATH pointing at no file the 544 audit tests pass; diff-cover 100%; mypy, lint-imports, ruff clean; bandit shows only the 4 pre-existing findings in scripts/db/episodic_retention.py; detect_stale_references flags removed names until archival |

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
- **Requirement ID**: `REQ-001` (shared vocabulary), `REQ-002` (free disk in MB), `REQ-003` (unreadable measure and worst-of stay audit-local)
- **Source issue**: issues/20261209-134122_auditcap001_audit-capacity-vocabulary-alignment.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261209-135819_auditcap001_audit-capacity-vocabulary-alignment.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-144659
- **Related target files**: `scripts/audit_store/capacity.py`, `tests/audit_store/test_capacity.py`
