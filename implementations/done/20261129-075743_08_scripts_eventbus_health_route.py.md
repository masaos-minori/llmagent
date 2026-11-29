## Goal

Add the capacity and retention health signals with warning and critical levels, and make a critical disk shortage or retention-invariant failure set readiness false while keeping warning semantics (503, readiness true) (REQ-004; AC-4).

## Scope
**Release unit**: retention-core

- Extends `scripts/eventbus/health_route.py` with six new capacity and retention signals plus the readiness rule; the seventh Plan AC-4 signal (oldest retained Event age) stays a documented gap (Plan row 8).

## Assumptions

- Existing signals cover only `subscribers_at_capacity`, `lock_wait_high`, `query_duration_high` (`health_route.py:129-138`); readiness is `db_ok` only (`:161`); the capacity-only 503 behavior is documented at `:65-71` and must be preserved.
- Threshold values come from the fields added by document 02; measured values come from `db_conn` (database file size), SQLite `PRAGMA` WAL information, `shutil.disk_usage` on the database directory, and the persisted retention state readers from document 04.

## Design decisions

- Signal names (payload keys under the existing degraded-reason structure): `db_size_high` (new), `wal_size_high` (new), `free_disk_low` (new), `purge_lag_high` (new), `retention_blocked_high` (new), `retention_last_result_failed` (new); each reports `ok`/`warning`/`critical` from the paired config thresholds. `free_disk_low` is low-water (the measured value is at critical when it falls below `retention_free_disk_critical_mb`, at warning when below `retention_free_disk_warning_mb`); the other five pairs are high-water, matching document 02's direction-aware validation.
- The Plan AC-4 list also names "oldest retained Event age". It is not reported by this Plan (Plan UNK-04, resolved 2026-11-29): `events` carries no EventBus-generated event timestamp, and ADR-006 excludes publisher-supplied `published_at` from retention use, so the signal is documented as a gap in `docs/24_eventbus/eventbus_10_health_endpoint.md` instead of being faked from `published_at`.
- Readiness rule (ADR-006 INV-22): `readiness = db_ok and not critical_disk_shortage and not retention_invariant_failure`, where `critical_disk_shortage` (new) is a critical `free_disk_low` (new) or `db_size_high` (new), and `retention_invariant_failure` (new) is a critical retention signal (failed last result, or blocked count past critical). Warnings keep the existing degraded 503 with `readiness` true.
- Levels for the two signals with no config threshold pair: `retention_blocked_high` has no paired threshold (Plan UNK-04 leaves no numeric blocker bound), so it derives its level from the blocker ratio — `warning` when some but not all retained Events are blocked, `critical` when every retained Event is blocked (`blocked == retained > 0`: retention cannot make progress, the INV-22 invariant failure). `retention_last_result_failed` reads `critical` when `last_retention_result` is `failed`, `ok` when it is null (no cycle has run) or `ok`/`no_eligible_event`, and `warning` for any unrecognized value (fail closed rather than silently ok). Both levels are computed only while `retention_enabled` is true: with retention disabled no cycle has run and every retention-derived signal reads `ok`.
- Level evaluation is a small helper reused by all six signals rather than six inline comparisons; liveness stays unchanged.

## Alternatives considered

- Folding retention signals into the existing three booleans: rejected — AC-4 requires distinct named signals with per-signal levels, and the deployment gate needs to distinguish disk critical from capacity warning.

## Implementation
### Target file
`scripts/eventbus/health_route.py`

### Procedure

- Add the level helper and the six signal computations next to the existing signal block (`:129-138`).
- Extend the readiness computation (`:161`) with the rule above, and update the behavior comment block at `:65-71` so it states which new critical states flip readiness.
- Keep the payload additive: existing keys, statuses, and the existing degraded-only 503 path stay as they are.

### Method

- Measurements are read-only and cheap: file size via `os.path.getsize` on the configured `db_path`, WAL via the `-wal` sidecar file size, free disk via `shutil.disk_usage`, retention values via document 04 readers; none acquires the write lock beyond the reads the route already performs.

### Details

- With `retention_enabled` false the retention-derived signals report `ok` (no purge has run, floor 0), so the deployment gate (`deploy/setup_services.sh:212`) sees today's behavior; `docs/24_eventbus/eventbus_10_health_endpoint.md` (document 15) documents the gate contract.
- Payload additions are additive keys: `signals` (an object mapping the six signal names to `ok`/`warning`/`critical`), `retention_task` (`disabled` when `retention_enabled` is false, otherwise `running`/`stopped`), and `retention` (the persisted-state snapshot: `earliest_available_seq`, `legal_hold`, `last_result`, `last_run_at`, `blocked_events`, `retained_events`; an empty object while retention is disabled or the state read fails). A non-ok level also appends the signal name to `degraded_reasons`, which is what produces the existing 503 path.
- `retention_task_stopped` is a degraded reason only while `retention_enabled` is true: retention disabled is the supported default configuration, so a disabled deployment's payload keeps the pre-change reason set.

## Compatibility considerations

- Payload growth is additive; `tests/eventbus/test_eventbus_health.py` existing assertions (`:181-223`) must keep passing (Plan AC-4).

## Security considerations

- The payload reports sizes and counts only — no event content, consumer identifiers, or paths beyond what the health route already exposes.

## Rollback considerations

- N/A: revert the commit; the deployment gate returns to the previous readiness rule.

## Validation plan

- `uv run pytest tests/eventbus/test_eventbus_health.py -q` (document 11 adds the level and readiness tests).
- `uv run python tools/check_docs_consistency.py --domain eventbus` (signal names cross-checked by document 15).

## Completion criteria

- AC-4 as adjusted by Plan UNK-04: the six measurable signals exist with warning and critical levels; critical disk or retention-invariant failure sets `readiness` false; a warning returns 503 with `readiness` unchanged; the age signal is documented as a gap (documents 15 and 24).

## Out of Scope

- Threshold definitions (documents 02-03), retention measurements (document 04), and the tests (document 11).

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
- **Requirement ID**: `REQ-004` (capacity and retention health signals)
- **Source issue**: issues/20261125-103310_adrr004_eventbus-retention-replay.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-182251_adrr004_eventbus-retention-replay.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-075743
- **Related target files**: `scripts/eventbus/health_route.py`
