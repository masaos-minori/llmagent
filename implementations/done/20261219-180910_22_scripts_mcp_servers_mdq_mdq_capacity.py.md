## Goal

Create the mdq-side sampler owning the tracker, the `mdq.sqlite` measurement through the shared DB-layer vocabulary, and freshness-gated refresh (`REQ-011`, the mdq process measures its own store).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the new module `scripts/mcp_servers/mdq/mdq_capacity.py`.
- Out of scope: the server wiring (row 23); the health mapping (row 24); `StartupConfig` parsing (unchanged).

## Assumptions
- The freshness window mirrors the Agent monitor (300 s, Decision D1); thresholds come from `StartupConfig.values` via `build_capacity_thresholds`, not from a `DbConfig` (Decision D3).

## Design decisions

- Decision D3: `mdq` has no `DbConfig`-shaped typed config, so thresholds are built from `StartupConfig.values` via `db.config.build_capacity_thresholds()` and the measurement reuses `db.maintenance.CapacityCollector.measure_store` / `StoreMeasurement.worst_level` directly (call the method per store; never call `CapacityCollector.collect()` — it iterates `CAPACITY_STORE_PATH_KEYS` and would classify the platform stores with mdq thresholds, `scripts/db/config.py:175` carries `mdq` only through a `db_path` field a `DbConfig` does not have).
- Report-only: `refresh` never raises on a measurement failure (the level stays at its last recorded value), so importing and constructing the sampler cannot break server import-path tests (Plan `Risks`).

## Alternatives considered

- Forcing a synthetic `DbConfig` to call `collect()`: rejected (Decision D3) — `collect()` measures every path field it finds and would measure the wrong stores; `measure_store` itself takes the path as an argument and needs no `DbConfig` semantics.

## Implementation
### Target file
`scripts/mcp_servers/mdq/mdq_capacity.py` (new)

### Procedure
1. Define the class `MdqCapacitySampler` (new): constructor takes `StartupConfig`, builds thresholds from its `values` mapping, and holds a `CapacityCollector` instance only for its `measure_store` method and its internal `tracker`; expose the `tracker`.
2. Implement `refresh` as a method (new) with a module constant `_FRESHNESS_WINDOW_SECONDS` (new) (300 s, same cadence decision as the Agent monitor): measure `mdq` at `Path(cfg.db_path)` when unrecorded or stale, then record `worst_level(thresholds)` with `integrity_ok`.
3. Wrap the measurement in a catch that reports (log) and returns without recording on failure.

### Method
`sampler` flow: `thresholds = build_capacity_thresholds(cfg.values)` → `collector.measure_store("mdq", Path(cfg.db_path))` → `tracker.record(measurement.worst_level(thresholds), measurement.integrity_ok)`. Freshness tracked with `time.monotonic()` like the Agent monitor.

### Details
- Import contract: `mcp_servers → db` is allowed (Plan Design); no `DbConfig` import needed beyond what `CapacityCollector`'s constructor requires — constructing it needs a `DbConfig` instance, but `measure_store` uses only its `db_path` argument and its internal growth-sample state (`scripts/db/maintenance.py:718-759`), so no platform store path is ever read by this module.

## Compatibility considerations

The module must stay importable with unconfigured values: `build_capacity_thresholds` maps absent keys to `None` (report-only), so server tests importing row 23's module keep passing before row 5's values ship.

## Security considerations
N/A: no new external input, secret, or network surface; a config value or in-process wiring only.

## Rollback considerations
N/A: revert the commit.

## Validation plan

- Row 25's tests (`tests/mcp_servers/mdq/test_mdq_capacity_wiring.py`, its own document) drive the sampler directly and through the server.

## Completion criteria

- The sampler records a level for `mdq` from the configured pairs after one `refresh`, re-measures only after the window, never raises, and never measures a store other than `mdq` (`AC-2` source for `mdq.sqlite`).

## Out of Scope

- Passing the tracker to `index_paths`/`refresh_index`/`check_health` (row 23); the health body composition (row 24).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Write the sampler module per Procedure/Method/Details (`REQ-011`) | Completed | 2026-12-19 | 2026-12-19 | `scripts/mcp_servers/mdq/mdq_capacity.py`: `MdqCapacitySampler(cfg: StartupConfig)` follows the Agent `capacity_monitor` shape (module constant `_FRESHNESS_WINDOW_SECONDS = 300.0`, aging freshness gate, report-only try/except + `logger.warning`, construction performs no measurement); thresholds via `build_capacity_thresholds(cfg.values)`; `CapacityCollector` built with `DbConfig` whose required fields carry `cfg.db_path` (Decision D3 semantics: `measure_store` reads only its `db_path` argument); `MDQ_STORE_KEY = "mdq"` defined locally, mirroring the `RAG_STORE_KEY` precedent; stdlib `logging.getLogger(__name__)` |
| 2 | Add or update tests per Validation plan | N/A | — | — | wiring tests landed in row 25's file (`tests/mcp_servers/mdq/test_mdq_capacity_wiring.py`, 11 cases incl. a `TestSamplerConstruction` class driving this module directly) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-19 | 2026-12-19 | ruff check/format and mypy clean on `mdq_capacity.py`; the whole `tests/mcp_servers/` tree re-ran after rows 22-25 landed: 4810 passed, 4 skipped |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | row 24 holds the docstring text; rows 27-31 hold the docs text |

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
- **Requirement ID**: `REQ-011` (mdq-side sampler for `mdq.sqlite`)
- **Source issue**: issues/20261219-110220_capthr001_apply-capacity-thresholds-activation.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-160356_capthr001_apply-capacity-thresholds-activation.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-180910
- **Related target files**: `scripts/mcp_servers/mdq/mdq_capacity.py`
