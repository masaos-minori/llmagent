## Goal

Add an adapter that maps the dedup module's existing status to the shared capacity level, with no change to its recorded behavior (REQ-001, REQ-004, AC-4).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `scripts/shared/mcp_dedup_metrics.py`.

## Assumptions
- The three `dedup` keys stay operator-supplied with no default (U-1) and stay unregistered in the config-ownership manifest, so no registry entry is added.
- The keys remain excluded from `_config_fingerprint` (D-5), which lives in `scripts/shared/mcp_dedup_config.py`, a reference file this document does not modify.

## Design decisions
- Only an adapter is added: the module's status computation calls the shared `classify()` with warning at `DEFAULT_WARNING_FRACTION` of the configured threshold and critical at the threshold.
- Correction on ownership of the fraction: `DEFAULT_WARNING_FRACTION` in `scripts/shared/capacity_metrics.py:86` is the single definition, so `WARNING_FRACTION` here becomes an alias of it. The plan sentence "WARNING_FRACTION = 0.8 becomes the shared default warning fraction" cannot hold in the other direction: the vocabulary is the leaf, so `capacity_metrics` cannot import this module, and importing it would create a cycle the moment the metrics module imports the vocabulary. The stale comment at `capacity_metrics.py:84` that names this module as the source is corrected. `threshold * WARNING_FRACTION` and `warning_from_critical(threshold)` give the same number, so the recorded boundaries are unchanged.
- Correction on the reported shape: `_metric_status` cannot return a `CapacityLevel` directly. The existing cases in `tests/shared/test_mcp_dedup_metrics.py:196-199` and `:205-209` assert the recorded status names (`ok`, `warning`, `fail`), and this row's test target is required to keep passing, so `fail` cannot become `critical` in the payload. The adapter computes the shared level through `classify()` and maps it back to the recorded constants through `STATUS_FOR_LEVEL`; the shared level itself is exposed as `metric_level()`, which is what the health mapping consumer (Plan row 37) reads.
- Correction on direction: `direction_for()` cannot be used here. The three dedup quantities — total row count, rows created per hour, and the `-wal` sidecar in MB — are not members of the closed `SEVERITY_DIRECTION` name set (`shared.capacity_metrics.py:74-82`), and `METRIC_GROWTH_RATE` names MB per hour, not rows per hour, so the adapter passes `HIGH_WATER` directly for all three blocks.
- Correction on the facade: `shared.mcp_dedup.py` re-exports `METRICS_SCHEMA_VERSION` and `collect_dedup_metrics` and is not a target row of this plan, so `metric_level()` is not added to the facade; the health consumer imports it from this module.
- Correction on the tracker: the adapter is stateless and records no sample, so it feeds nothing; no plan row wires a `RevalidationTracker` for the `mcp_dedup` store. The adapter reports a level, and the store cannot leave `critical` through it.
- A `None` threshold stays unconfigured and assigns no level, which is what keeps operator-supplied values from producing a level.
- The computed status remains report-only and never gates store or dispatcher behavior, and `scripts/mcp_servers/dedup_gate.py` is unchanged, so the retry-class fail-open/fail-closed behavior is preserved.

## Alternatives considered
- Replacing the module's own status values with the shared levels — rejected: the recorded decision D-6 keeps the status report-only, and replacing it would make a report a gate.
- Registering the dedup keys in the field registry — rejected: the Plan keeps them outside the manifest scope.

## Implementation
### Target file
`scripts/shared/mcp_dedup_metrics.py`
### Procedure
- Add `metric_level(value, threshold)`, the adapter that returns the shared level for one dedup metric through `classify()` and `warning_from_critical()`.
- Change `_metric_status` to compute its status through that adapter and map the level back to the recorded status constants, so the reported values stay `ok`/`warning`/`fail`.
- Keep `WARNING_FRACTION` as the name the module documents, as an alias of `shared.capacity_metrics.DEFAULT_WARNING_FRACTION`.
### Method
- The adapter is a call to the shared vocabulary; no measurement, no threshold, and no gating decision is added here. `HIGH_WATER` is passed directly, per the direction correction above.
- The import direction stays inside the `shared` layer (metrics module to the leaf vocabulary), so no import contract changes.
### Details
- `collect_dedup_metrics` keeps its current complexity (B(6)), so no exemption is needed.

### Companion test files
- `tests/shared/test_mcp_dedup_metrics.py`
  - Procedure: add non-regression cases that `None` thresholds assign no level, the adapter and the reported status agree through `STATUS_FOR_LEVEL`, the reported status stays the recorded vocabulary while the level is the shared one, the metrics call writes nothing (so the status does not gate), and an acquisition outcome is the same with a breached threshold as without one (retryability untouched).
  - Validation: `uv run pytest tests/shared/test_mcp_dedup_metrics.py tests/mcp_servers/test_mcp_dispatch.py` reports the cases passing.

## Compatibility considerations
- The module has 1 importer; the adapter changes the value's type only, not the reported shape, so the caller's output is unchanged.
- `tests/mcp_servers/test_shipped_dedup_config.py` compares the dedup table across the shipped MCP configuration files and must keep passing.

## Security considerations
- No new boundary; behavior is report-only as before.

## Rollback considerations
- Revert the commit; the adapter has no consumer before the health mapping lands.

## Validation plan
- `uv run pytest tests/shared/test_mcp_dedup_metrics.py tests/mcp_servers/test_mcp_dispatch.py tests/mcp_servers/test_shipped_dedup_config.py`
- `uv run ruff check`, `uv run mypy`

## Completion criteria
- Dedup reports the shared level while remaining report-only, with unconfigured thresholds and retry-class behavior unchanged (AC-4).

## Out of Scope
- The dedup configuration module, the dispatcher, the gate, and the readiness mapping.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-04 | 2026-12-04 | Adapter metric_level() added; _metric_status computes through classify() and warning_from_critical() and maps the level back through STATUS_FOR_LEVEL, so the reported names stay ok/warning/fail as the existing cases in tests/shared/test_mcp_dedup_metrics.py pin them. WARNING_FRACTION is now an alias of shared.capacity_metrics.DEFAULT_WARNING_FRACTION, the single definition, and the stale comment there naming this module as the source is corrected. HIGH_WATER is passed directly because the dedup quantities are not members of the closed metric-name set. The facade is not a target row, so metric_level() is not re-exported. |
| 2 | Add or update tests per Validation plan (companion `tests/shared/test_mcp_dedup_metrics.py`) | Completed | 2026-12-04 | 2026-12-04 | TestAdapterToTheSharedLevels added (4 cases): unconfigured thresholds assign no level, the level and the reported status agree through STATUS_FOR_LEVEL and critical is never written as a status, a breached report writes nothing (rows and history identical before and after), and a fresh acquisition resolves the same way after a fail report, so retryability is untouched. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-04 | 2026-12-04 | test_mcp_dedup_metrics.py reports 13 passed (9 existing unchanged, 4 new); tests/mcp_servers/test_mcp_dispatch.py and test_shipped_dedup_config.py report 214 passed; ruff and mypy pass, radon reports collect_dedup_metrics B(6) unchanged, check_test_taxonomy reports no findings, lint-imports 10 kept 0 broken, and the validation gates pass. Importer count verified as 1 (the shared.mcp_dedup facade). |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 2026-12-04 | 2026-12-04 | documentation is out of scope for this row; no docs/ row in the Plan target table maps to scripts/shared/mcp_dedup_metrics.py. |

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
- **Requirement ID**: `REQ-001`, `REQ-004`, `AC-4`
- **Source issue**: `issues/20261127-085934_amem006_sqlite-capacity-policies.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-155954_amem006_sqlite-capacity-policies.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-171742
- **Related target files**: `scripts/shared/mcp_dedup_metrics.py`, `tests/shared/test_mcp_dedup_metrics.py`
