## Goal

Create the Agent-side capacity monitor that owns the collector, tracker, owned-store filter, freshness-gated refresh, and level-report text (`REQ-006`, one monitor for exactly the stores the Agent owns).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the new module `scripts/agent/capacity_monitor.py`.
- Out of scope: context construction (row 10); the gate call sites (rows 11 to 16); `scripts/db/` and `scripts/shared/` vocabulary modules (used, not edited).

## Assumptions
- The freshness window (300 s) is this Plan's sampling-cadence decision (Decision D1); the thresholds classify against the configured pairs once row 1 lands.

## Design decisions

- Decision D1: sample at startup and re-measure only when the last sample is older than a bounded freshness window carried as the module constant `_FRESHNESS_WINDOW_SECONDS` (new) (default 300 s); a write gate never waits on I/O because `RevalidationTracker.level` persists the last recorded level (`scripts/shared/capacity_metrics.py:240`).
- Decision D2: measure only `session` and `workflow`. `CapacityCollector.collect()` iterates `CAPACITY_STORE_PATH_KEYS` (`scripts/db/config.py:170-176`) and the Agent's `DbConfig` also carries `rag_db_path`, so the monitor calls `measure_store` per owned store instead of `collect()`.

## Alternatives considered

- Periodic timer task (the audit-writer precedent `_sampling_task`, `scripts/audit_store/writer_server.py:279-283`): rejected in the Plan — the REPL/CLI process has no long-lived event loop for it.
- Per-write sampling: rejected in the Plan — `measure_store` runs `run_integrity_check` (`scripts/db/maintenance.py:718-759`) on every sample.

## Implementation
### Target file
`scripts/agent/capacity_monitor.py` (new)

### Procedure
1. Define the class `CapacityMonitor` (new): constructor takes `DbConfig` and `CapacityThresholds`, builds a `CapacityCollector` (db layer) internally, and exposes its `tracker`.
2. Implement `refresh` as a method (new): for each owned store, measure only when nothing was recorded yet or the last sample age exceeds `_FRESHNESS_WINDOW_SECONDS` (new), then feed `tracker.record(measurement.worst_level(thresholds), measurement.integrity_ok)`.
3. Implement `level` as a method (new) (delegating to `tracker.level(store)`) and `report_lines` (new) as a method returning the startup-report text lines naming the `session` and `workflow` levels (`REQ-008`).
4. Keep the module report-only: measurement failure must not raise out of `refresh` (record nothing and keep the last level).

### Method
Per owned store: `collector.measure_store(store, path)` with the path taken from the `DbConfig` field named by `CAPACITY_STORE_PATH_KEYS` (`session_db_path`, `workflow_db_path`), then `tracker.record(measurement.worst_level(thresholds), measurement.integrity_ok)` — the same vocabulary the audit writer and the db-layer tests use. Track the last sample time with `time.monotonic()` per store for the freshness gate.

### Details
- Import contract: `agent → db` is allowed (`.importlinter`, Plan Design); the monitor imports `db.maintenance.CapacityCollector` and `db.config` types, and `shared.capacity_metrics.RevalidationTracker` transitively through the collector's tracker — do not import `shared` capacity vocabulary directly if the collector already feeds one (its `tracker` property exists).
- `StoreMeasurement.worst_level` returns None when nothing classifies; a None level is still recorded (it means ok-or-unclassified per the shared rule) — record what `worst_level` returns together with `integrity_ok` exactly as `scripts/db/maintenance.py` defines it.

## Compatibility considerations

No existing module imports this file yet (rows 10 and 17 wire it); the import-linter contract `agent → db` is already allowed, and `shared` stays free of the wiring (shared-is-leaf contract).

## Security considerations
N/A: no new external input, secret, or network surface; a config value or in-process wiring only.

## Rollback considerations
N/A: revert the commit.

## Validation plan

- Row 18's unit tests (`tests/agent/test_capacity_monitor.py`, its own document): freshness gate fires once per window, `rag` is never measured, levels are recorded.
- `uv run python tools/check_module_size.py` stays satisfied (a small module).

## Completion criteria

- A constructed monitor records a level for `session` and `workflow` after one `refresh`, measures no other store, and re-measures only after the freshness window; `report_lines` (new) names both levels (`AC-2`, `AC-3` text source).

## Out of Scope

- Attaching the tracker to the write gates (rows 11 to 16); tests (row 18 owns the file); any change to `scripts/db/maintenance.py` or `scripts/shared/capacity_metrics.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Write the module per Procedure/Method/Details (`REQ-006`, `REQ-008`) | Completed | 2026-12-19 | 2026-12-19 | `scripts/agent/capacity_monitor.py` created: `CapacityMonitor` (collector-owned tracker, freshness window 300 s, owned stores session/workflow, report-only refresh with warning log) |
| 2 | Add or update tests per Validation plan | N/A | — | — | unit tests are row 18's document |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-19 | 2026-12-19 | ruff check/format clean; mypy clean; lint-imports 10 kept; module-size gate ALL OK (no tests to run until row 18) |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | N/A: docs rows hold the text |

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
- **Requirement ID**: `REQ-006` (Agent-side monitor for exactly its owned stores), `REQ-008` (level-report text)
- **Source issue**: issues/20261219-110220_capthr001_apply-capacity-thresholds-activation.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-160356_capthr001_apply-capacity-thresholds-activation.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-180910
- **Related target files**: `scripts/agent/capacity_monitor.py`
