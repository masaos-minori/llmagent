## Goal

Add the retention configuration fields to `EventBusConfig` with fail-closed validation and a disabled-by-default flag (REQ-004 capacity/retention thresholds; AC-4 precondition).

## Scope
**Release unit**: retention-core

- Adds the retention fields to `scripts/eventbus/config.py` and extends `load_config()`'s accepted-key validation (Plan row 2).

## Assumptions

- Existing fields and constructor signatures are unchanged; every importer (`admin_route.py`, `app.py`, `auth.py`, `authz_ttl.py`, `broker.py`, `dlq.py`, `db_tools.py`, `deploy/load_env.sh`) stays unaffected because all new fields carry defaults.

## Design decisions

- Field set (defaults chosen so the feature is inert until enabled): `retention_enabled: bool = False`, `retention_interval_seconds: float = 3600.0`, `retention_db_size_warning_mb: int = 256`, `retention_db_size_critical_mb: int = 1024`, `retention_wal_size_warning_mb: int = 64`, `retention_wal_size_critical_mb: int = 256`, `retention_free_disk_warning_mb: int = 512`, `retention_free_disk_critical_mb: int = 128`, `retention_purge_lag_warning_seconds: float = 86400.0`, `retention_purge_lag_critical_seconds: float = 604800.0`.
- Validation lives in the existing `EventBusConfig.__post_init__` block (`config.py:106-137` pattern): positive values for sizes/interval/lag, and direction-aware warning/critical pairs (same style as the existing `backlog_health_threshold` cross-field rules): `retention_db_size_*`, `retention_wal_size_*`, and `retention_purge_lag_*` are high-water signals, so warning must be strictly below critical; `retention_free_disk_*` is a low-free-disk signal, so `retention_free_disk_warning_mb` must be strictly above `retention_free_disk_critical_mb` (the 512/128 defaults match this direction); `load_config()`'s fail-closed key validation (`test_eventbus_config.py:207` pins the unknown-key rejection) accepts the new keys.

## Alternatives considered

- Reusing the DLQ outbox keys for retention thresholds: rejected — different measured quantities (message attempts vs byte/disk/lag levels) and different docs owners (`eventbus_07`).
- Single generic threshold map instead of typed fields: rejected — `EventBusConfig` is a validated dataclass and per-field validation is the module's existing pattern.

## Implementation
### Target file
`scripts/eventbus/config.py`

### Procedure

- Add the ten dataclass fields above after the existing fields, all with defaults.
- Extend `__post_init__` with the validation rules stated in Design decisions.
- Extend the accepted-key handling in `load_config()` so the new TOML keys (`config/eventbus.toml`, document 03) are read and mapped to the fields; unknown-key rejection behavior is unchanged.

### Method

- New fields only; no existing field, default, or error message is edited.

### Details

- Units: MB for the three size pairs (database file, WAL file, free disk), seconds for the interval and the two purge-lag thresholds; the health route (document 08) reads the same fields.
- Retention is unusable unless `retention_enabled` (new) is true; documents 04/05 gate the task on this flag.

## Compatibility considerations

- `tests/eventbus/test_eventbus_config.py` must gain per-field tests in the same commit (document 32); diff-cover (`rules/toolchain.md` section 7) requires coverage of the new validation lines.

## Security considerations

- Config values are operator-supplied and validated fail-closed; no new secrets or endpoints.

## Rollback considerations

- N/A: revert the commit; config keys in `config/eventbus.toml` revert with it (document 03).

## Validation plan

- `uv run pytest tests/eventbus/test_eventbus_config.py -q` (documents 32 provides the new tests).
- `uv run python tools/check_docs_consistency.py --domain eventbus` (config-key cross-check per `rules/tool-gates.md`).

## Completion criteria

- AC-4 precondition: the flag defaults to disabled; every new threshold has a validated warning/critical pair; invalid values raise before startup.

## Out of Scope

- The TOML keys themselves (document 03), the health signal mapping (document 08), and the new tests (document 32).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261129-103411 | 20261129-103411 | Implemented and validated 2026-11-29: targeted eventbus pytest plus ruff/mypy/bandit/module-size/lint-imports and manifest parity checks. |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261129-103411 | 20261129-103411 | Implemented and validated 2026-11-29: targeted eventbus pytest plus ruff/mypy/bandit/module-size/lint-imports and manifest parity checks. |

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
- **Requirement ID**: `REQ-004` (capacity and retention signals configuration)
- **Source issue**: issues/20261125-103310_adrr004_eventbus-retention-replay.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-182251_adrr004_eventbus-retention-replay.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-075743
- **Related target files**: `scripts/eventbus/config.py`
