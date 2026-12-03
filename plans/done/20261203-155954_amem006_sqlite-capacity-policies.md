# Implement capacity policies for the five non-EventBus SQLite stores

## Goal
- Give every non-EventBus SQLite store one measurable capacity policy: a single shared
  metric vocabulary, per-store thresholds in the owning process configuration, per-store
  write admission at the owning write path, and readiness reporting through one health
  vocabulary, so ADR-008 DD-26 and `SHARED-006` become verifiable instead of aspirational.

## Priority
High

## Scope
- **In-Scope**:
  - The shared capacity vocabulary module (metric names, levels, unit contract, classification,
    revalidation state).
  - Thresholds for `session.sqlite`, `workflow.sqlite`, `rag.sqlite`, `mcp_dedup.sqlite`,
    `mdq.sqlite` in the owning process configuration, registered through the field registry.
  - Per-store write admission at the owning write path, and readiness/health reporting.
  - The CI evidence for ADR-008 INV-23 and the `SHARED-006` ledger entry.
- **Out-of-Scope**:
  - EventBus capacity and retention (`AMEM-004`): existing EventBus keys and units are not
    changed; the vocabulary must stay compatible with them.
  - Episodic retention policy (`AMEM-005`).
  - `audit.sqlite` capacity monitoring: owned by `AMEM-011`'s sibling audit work
    (`auditsql005`), which must import this Plan's vocabulary instead of defining its own.
  - A verified-backup producer, dashboards, alerting delivery, and runbook tooling: the Plan
    defines the contract only.
  - Renaming existing configuration keys (config isolation and deployed files).
- **Dependencies**: none blocking. This Plan is upstream of the documentation-sync issue
  (`AMEM-009`): its ledger rows need the owners and specifications this Plan produces. The
  audit-store monitor (`auditsql005`) reuses this Plan's vocabulary module but does not depend
  on this Plan's order of execution.

## Background
Source: bundle item H-06, verified against master on 2026-11-27 and re-verified in this pass.
ADR-008 DD-26 requires a capacity policy with configuration-managed thresholds for every store,
and per-store warning, critical, write-admission, readiness, and operator-recovery behavior.
`SHARED-006` (open, Medium, Area: Shared/DB) records that no code provides it: only WAL
checkpoint counts exist. `docs/41_db/db_08_active_databases.md` states that no backup schedule is
defined by the code in this repository. `docs/10_adr/adr_01_index.md` records ADR-008 INV-23 as
`Not verified (no capacity policy exists, SHARED-006)`, gate Non-Blocking, expected evidence a
test that a capacity-critical store is not reported as normally available.

The archived issue for the earlier retention/capacity monitoring work was not read (archived
directory); the overlap was assessed from the code it delivered: `scripts/shared/mcp_dedup_metrics.py`
and `scripts/shared/mcp_dedup_config.py`.

## Problem
Capacity support is incomplete and internally inconsistent. Measured facts:

- Only single-store measurement exists today: `scripts/shared/mcp_dedup_metrics.py` (rows, growth
  per hour, WAL size, `WARNING_FRACTION = 0.8`), `scripts/db/rotation.py:124` (`dest.stat().st_size`),
  `scripts/agent/wal_checkpoint_manager.py` (`os.path.getsize` on the WAL sidecar), and
  `scripts/agent/commands/cmd_session.py:251-257` (`shutil.disk_usage(...).free >= 2 * db size` as a
  VACUUM precondition). No store has a warning/critical policy.
- Dedup's optional `[dedup]` keys (`max_dedup_rows`, `max_dedup_growth_per_hour`,
  `max_dedup_wal_mb`) deliberately have no default (recorded decision U-1), are excluded from
  `_config_fingerprint` (D-5), and the module states its computed status is reported only and never
  gates store or dispatcher behaviour (D-6). The Issue's proposed dedup defaults and dedup write
  admission collide with three recorded owner decisions.
- The Issue's thresholds are internally inconsistent: filesystem usage critical at 85% implies 15%
  free, which is already worse than "free disk warning below 20%", so two metrics describe one
  quantity with interleaved severities.
- "Verified backup age critical above 72 hours" is blocking in practice: no backup producer and no
  verified-backup record exist, so every store would read as critical, and combined with the
  acceptance rule "no capacity-critical store is reported as normal" plus critical write admission
  the Agent would stop on the first run.
- Units: `scripts/eventbus/config.py` already defines the convention the repository uses — absolute
  units with the unit in the key name (`retention_db_size_warning_mb`, `retention_free_disk_*_mb`,
  `retention_purge_lag_*_seconds`) and an explicit severity direction documented in
  `config/eventbus.toml` (high-water: warning < critical; low-free-disk: warning > critical). The
  Issue's ratios and percentages do not fit that convention.
- `scripts/db/write_gate.py` is a process-wide shutdown gate consulted by `SQLiteHelper`
  (`scripts/db/helper.py:173`); the Issue forbids a generic capacity gate, so admission must sit at
  the owning write path.
- Owner files resolved: `session.sqlite` and `workflow.sqlite` → `config/agent.toml`; `mdq.sqlite` →
  `config/mdq_mcp_server.toml`; `mcp_dedup.sqlite` → the `[dedup]` table in each
  `config/*_mcp_server.toml` (ten identical copies); `rag.sqlite` has no single owner file —
  `rag_db_path` appears in `config/agent.toml`, `config/rag_pipeline_mcp_server.toml`,
  `config/ingester.toml`, and `config/crawler.toml`.
- `registry/manifests/config_ownership.yaml` is a generated artifact produced from
  `scripts/agent/services/config_field_registry.py` (`_MANIFEST_SOURCES`, `UNBOUND_MANIFESTS`), so
  registration goes through the registry module plus a generator refresh, not hand-editing.

## Reason for Change
ADR-008 requires a policy for every store and `SHARED-006` is open with no CI evidence for INV-23.
The work is independent of EventBus retention and the Episodic schema, so it can proceed without
waiting for the sibling issues.

## Implementation Intent
Keep numeric thresholds outside ADR-008. Put one metric vocabulary in a `shared` leaf module that
every layer may import, put thresholds in each owning process's typed configuration, and enforce
behavior at each store's own write path. Do not add a shared `capacity.toml`, do not reuse the
process-wide write gate, and do not change the dedup contract.

## Requirements
- `REQ-001`: One capacity metric vocabulary (metric names, levels, severity direction) owned by a
  `shared` leaf module; classification is a pure function that takes the measurement and the
  thresholds, and no layer-specific module is imported by it.
- `REQ-002`: One unit contract: absolute units, the unit named in the key, and one quantity per
  metric (free disk measured in MB, not both free-disk and filesystem-usage percentages). The
  existing EventBus convention is the reference and is not modified.
- `REQ-003`: Thresholds are read from the owning process configuration through a typed
  configuration class, ship code defaults only for metrics with an unambiguous meaning, are
  validated on reload, and appear in the generated config-ownership manifest.
- `REQ-004`: `mcp_dedup.sqlite` keeps its recorded decisions: operator-supplied values with no
  default (U-1), status reported only and never gating store or dispatcher behavior (D-6), keys
  excluded from `_config_fingerprint` (D-5), and the retry-class fail-open/fail-closed behavior of
  `scripts/mcp_servers/dedup_gate.py` unchanged. Dedup gains only an adapter to the shared levels.
- `REQ-005`: Write admission is per store at the owning write path (Session, Message, Episodic,
  workflow task creation, RAG ingestion and rebuild, mdq index refresh). The process-wide write
  gate is not reused, and no admission overrides dedup retryability.
- `REQ-006`: Verified backup age is defined as a metric and classified, but its default is
  unconfigured (`None`) and it is excluded from write admission until a verified-backup producer
  exists.
- `REQ-007`: One readiness vocabulary: a capacity-critical store maps to `ready = false` for the
  owning process only, reported through the closed health reason-code set, and a store at critical
  is never reported as normally available.
- `REQ-008`: Revalidation: leaving `critical` requires two consecutive normal samples plus one
  integrity confirmation.
- `REQ-009`: Integrity failure is `critical` immediately, using the existing
  `PRAGMA integrity_check` owner.
- `REQ-010`: ADR-008 INV-23 gets real CI evidence, and the ADR index row plus the generated
  invariant-coverage manifest move from `Not verified` to `Confirmed`.
- `REQ-011`: Operator recovery is documented per store in the operations specification, with the
  policy in prose and no concrete threshold values in prose.

## Implementation Target Files
**Freeze status**: Frozen (2026-12-03, `issue-to-plan` Step 8b). All 51 rows pass the four
checks of `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan Freeze),
no path appears in both `Implementation Target Files` and `Reference Files`, and no row is a
directory, glob pattern, component, file group, or vague phrase. `tools/audit_plan_target_paths.py`
passed at `2043c2f0953e2a466750abec2dbdd15fb9b48bee`; the three `create` rows have no path yet
(`scripts/shared/capacity_metrics.py`, `tests/shared/test_capacity_metrics.py`,
`tests/integration/test_capacity_policy_invariant.py`) and their containing directories exist.

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/shared/capacity_metrics.py` | create | Metric names, `CapacityLevel`, severity-direction rule, `classify()`, unit contract, and the revalidation state tracker; the single definition every layer reads | REQ-001, REQ-002, REQ-008, REQ-009, AC-2, AC-3 | `shared` is the only layer every other layer may import (`rules/env.md` Architecture; `lint-imports` 10 contracts KEPT); precedent `scripts/shared/mcp_health_contract.py` is a pure vocabulary leaf | `tests/shared/test_capacity_metrics.py` (checked in Step 3) | Verified |
| `tests/shared/test_capacity_metrics.py` | create | Unit tests for metric names, direction rule, classification, revalidation, and unit normalization | REQ-001, REQ-002, REQ-008, AC-3 | `tests/shared/` is the Shared layer test directory | — (checked in Step 3) | Verified |
| `scripts/db/config.py` | modify | Typed `CapacityThresholds` dataclass and a builder that reads the `[capacity]` table from the mapping the owning process passes; per-store thresholds and the store-to-path map | REQ-002, REQ-003, AC-2 | `build_db_config(cfg)` already takes the owning mapping and does not load a file (`scripts/db/config.py:86-91`); `DbConfig` is the DB-layer typed config | `tests/db/test_db_config.py` (checked in Step 3) | Verified |
| `tests/db/test_db_config.py` | modify | Threshold defaults, unit-suffixed key parsing, unconfigured (`None`) metrics, and rejection of a severity-direction violation | REQ-002, REQ-003, AC-2 | Existing DB-layer configuration test | — (checked in Step 3) | Verified |
| `scripts/agent/services/config_field_registry.py` | modify | Register the new `capacity` section fields so the reload path validates them and the generated manifest gains rows | REQ-003, AC-2 | `registry/manifests/config_ownership.yaml` is generated from this module (`tools/generate_reference_table.py:525`, `UNBOUND_MANIFESTS`); existing entries carry `section_path` and `hot_reloadable` | `tests/agent/services/test_config_reload.py`, `tests/agent/services/test_config_reload_parity.py` (checked in Step 3) | Verified |
| `scripts/agent/production_config_validator.py` | modify | The accepted key set is derived from the typed configuration classes, so the new `capacity` keys must be accepted | REQ-003, AC-2 | `scripts/agent/production_config_validator.py:170-196` derives `valid_keys` from dataclasses and from `DbConfig`/`DbMaintenanceConfig` field names | `tests/shared/test_config_loader.py` (checked in Step 3) | Verified |
| `tests/shared/test_config_loader.py` | modify | Add the `[capacity]` keys to the accepted-key assertion and a case for an unknown capacity key | REQ-003, AC-2 | `TestUnknownTopLevelKeyRejection` (`tests/shared/test_config_loader.py:478-529`); `test_retention_keys_pass_in_production` is the model for a registered-keys test (checked in Step 3) | — | Verified |
| `tests/agent/services/test_config_reload.py` | modify | A `capacity` section case is needed: the file filters entries by `section_path` for each registered section | REQ-003, AC-2 | `tests/agent/services/test_config_reload.py:1018-1136` enumerates the registered sections (checked in Step 3) | — (checked in Step 3) | Verified |
| `tests/agent/services/test_config_reload_parity.py` | modify | The new fields must run through the parity table so startup build and `/reload` give identical accept/reject results | REQ-003, AC-2 | Parity contract documented at the head of the file (AC-1, REQ-001, REQ-002) (checked in Step 3) | — (checked in Step 3) | Verified |
| `registry/manifests/config_ownership.yaml` | modify | Regenerated artifact: rows for the registered `capacity` fields | REQ-003, AC-2 | Generated by `tools/generate_reference_table.py --check` from the registry module; no pinned-count test asserts its size (`tests/tools/test_generate_reference_table.py:911`, `:981` are dynamic limits) | `tests/tools/test_generate_reference_table.py` (checked in Step 3) | Verified |
| `config/agent.toml` | modify | `[capacity]` block for `session.sqlite` and `workflow.sqlite` (the owning process configuration) | REQ-003, AC-1, AC-2 | `session_db_path` and `workflow_db_path` are read from `config/agent.toml` | `tests/integration/test_standard_config_integration.py` (checked in Step 3) | Verified |
| `config/ingester.toml` | modify | `[capacity]` block for `rag.sqlite`; the ingester is the RAG capacity owner because it is the write path that can refuse | REQ-002, REQ-003, AC-1, AC-2 | RAG config files that name `rag_db_path` (four files, `docs/41_db/db_08_active_databases.md` requires them to refer to the same database) | `tests/rag/test_config_resolution.py` (checked in Step 3) | Verified |
| `config/crawler.toml` | modify | `[capacity]` block with the same values as the owner file, for the crawler's own readiness reporting | REQ-002, REQ-003, AC-1, AC-2 | `config/crawler.toml` names `rag_db_path`; the crawler process cannot read another process's file (`ConfigLoader.restrict_to`, `scripts/shared/config_loader.py:41`) | `tests/rag/test_config_resolution.py` (checked in Step 3) | Verified |
| `config/rag_pipeline_mcp_server.toml` | modify | `[capacity]` block with the same values as the owner file, for the read-side server's readiness reporting | REQ-002, REQ-003, AC-1, AC-2 | `config/rag_pipeline_mcp_server.toml` names `rag_db_path` | `tests/rag/test_config_resolution.py` (checked in Step 3) | Verified |
| `config/mdq_mcp_server.toml` | modify | `[capacity]` block for `mdq.sqlite` | REQ-003, AC-1, AC-2 | `mdq.sqlite` owner file (`docs/41_db/db_08_active_databases.md`) | `tests/mcp_servers/mdq/test_mdq_config.py` (checked in Step 3) | Verified |
| `scripts/shared/config_validator.py` | modify | One capacity-block rule applied to each RAG configuration mapping: unit-suffixed keys, high-water ordering, and equality with the owner values | REQ-002, REQ-003, AC-2 | `RagConfigValidator.validate()` already runs as the schema stage for RAG configuration (`scripts/rag/config_resolution.py:180`, `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py:112`) | `tests/shared/test_config_validator.py` (checked in Step 3) | Verified |
| `tests/shared/test_config_validator.py` | modify | Tests for the capacity-block rule and for a severity-direction violation | REQ-002, AC-2 | Existing RAG validator test file | — (checked in Step 3) | Verified |
| `scripts/db/maintenance.py` | modify | Store measurement: DB file size, WAL sidecar size, free disk at the DB directory, growth from two samples, the report-only backup-age value, and the integrity condition; runs on the existing maintenance cycle and feeds the tracker | REQ-001, REQ-006, REQ-008, REQ-009, AC-3 | `scripts/db/maintenance.py` owns `DbMaintenanceConfig.from_mapping()` and the maintenance cycle; today only `scripts/db/rotation.py:124` measures a file size | `tests/db/test_db_maintenance.py` (checked in Step 3) | Verified |
| `tests/db/test_db_maintenance.py` | modify | Measurement tests for size, WAL size, free disk, growth, and integrity failure | REQ-001, REQ-009, AC-3, AC-4 | Existing DB maintenance test file | — (checked in Step 3) | Verified |
| `scripts/agent/session_persister.py` | modify | Refuse new Session and Message writes at `critical`; keep the safe diagnostic write path available | REQ-005, REQ-008, AC-4 | `persist_session_diagnostics` (`scripts/agent/session_persister.py:239`) and `persist_session_memories` (`:375`) are the owning write paths; the diagnostics store (`scripts/agent/diagnostic_store.py`) stays writable | `tests/agent/test_session_persister.py` (checked in Step 3) | Verified |
| `scripts/agent/memory/write_ops.py` | modify | Refuse Episodic writes at `critical` while reads and retention continue | REQ-005, REQ-008, AC-4 | The memory write path (3 importers in the grimp graph) | `tests/agent/memory/test_memory_layer.py` (checked in Step 3) | Verified |
| `scripts/agent/workflow/task_ops.py` | modify | Refuse new task creation at `critical` and return a failed result rather than a success result | REQ-005, AC-4 | `create_task(db, ...)` (`scripts/agent/workflow/task_ops.py:13`) is the task-creation write path | `tests/agent/workflow/test_workflow_engine.py` (checked in Step 3) | Verified |
| `tests/agent/test_session_persister.py` | modify | Admission test: refused at `critical`, diagnostics still written | REQ-005, AC-4 | Existing test file for the persister | — (checked in Step 3) | Verified |
| `tests/agent/memory/test_memory_layer.py` | modify | Admission test for Episodic writes | REQ-005, AC-4 | Existing memory-layer test file | — (checked in Step 3) | Verified |
| `tests/agent/workflow/test_workflow_engine.py` | modify | Admission test: no new task at `critical`, and no success reported when persistence fails | REQ-005, AC-4 | Existing test file that exercises `task_ops` | — (checked in Step 3) | Verified |
| `scripts/rag/config_resolution.py` | modify | Resolve the `capacity` keys for the RAG process from the mapping the owning process passes, with the RAG owner decision applied | REQ-002, REQ-003, AC-2 | `_ALL_FIELDS` and `_DEFAULTS_FOR_ALL` are the existing field-and-default definitions (`scripts/rag/config_resolution.py:18`, `:123`) | `tests/rag/test_config_resolution.py` (checked in Step 3) | Verified |
| `scripts/rag/ingestion/ingester.py` | modify | Refuse ingestion and rebuild at `critical`; safe reads from a consistent index remain available | REQ-005, AC-4 | `scripts/rag/ingestion/ingester.py` is the RAG write path named in `docs/41_db/db_08_active_databases.md` | `tests/rag/ingestion/test_rag_ingester.py` (checked in Step 3) | Verified |
| `scripts/mcp_servers/mdq/mdq_models.py` | modify | Optional capacity fields on `MdqConfig` (today every key is required and has no implicit default) | REQ-002, REQ-003, AC-2 | `MdqConfig` (`scripts/mcp_servers/mdq/mdq_models.py:127`) | `tests/mcp_servers/mdq/test_mdq_config.py` (checked in Step 3) | Verified |
| `scripts/mcp_servers/mdq/mdq_service.py` | modify | Refuse index refresh and `index_paths` at `critical`; safe reads stay available | REQ-005, AC-4 | `index_paths` (`scripts/mcp_servers/mdq/mdq_service.py:351`), `self._is_indexing` (`:115`), `refresh_in_progress` (`:130`) | `tests/mcp_servers/mdq/test_mdq_incremental_refresh.py` (checked in Step 3) | Verified |
| `tests/rag/test_config_resolution.py` | modify | Default, unit, and equality-with-owner tests for the `capacity` keys across the three RAG configuration files | REQ-002, REQ-003, AC-2 | Existing RAG configuration test file | — (checked in Step 3) | Verified |
| `tests/rag/ingestion/test_rag_ingester.py` | modify | Admission test for ingestion and rebuild | REQ-005, AC-4 | Existing ingester test file | — (checked in Step 3) | Verified |
| `tests/mcp_servers/mdq/test_mdq_config.py` | modify | Capacity key tests for `MdqConfig` | REQ-002, REQ-003, AC-2 | Existing mdq configuration test file | — (checked in Step 3) | Verified |
| `tests/mcp_servers/mdq/test_mdq_incremental_refresh.py` | modify | Admission test for index refresh | REQ-005, AC-4 | Existing mdq refresh test file | — (checked in Step 3) | Verified |
| `scripts/shared/mcp_dedup_metrics.py` | modify | Adapter to the shared levels; behavior preserved (`None` thresholds stay unconfigured, status stays report-only) | REQ-001, REQ-004, AC-4 | `WARNING_FRACTION = 0.8` and the report-only statement at the head of the module (`scripts/shared/mcp_dedup_metrics.py:6`, `:29`, `:53`) | `tests/shared/test_mcp_dedup_metrics.py` (checked in Step 3) | Verified |
| `tests/shared/test_mcp_dedup_metrics.py` | modify | Non-regression tests: `None` thresholds assign no level, status does not gate, retryability untouched | REQ-004, AC-4 | Existing dedup metrics test file | `tests/mcp_servers/test_mcp_dispatch.py` (checked in Step 3) | Verified |
| `scripts/shared/mcp_health_contract.py` | modify | Add the capacity codes to the closed degraded reason-code vocabulary | REQ-007, AC-3 | `HEALTH_DEGRADED_REASON_CODES` (`scripts/shared/mcp_health_contract.py:36-40`) is the closed set both sides read; documented in `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` | `tests/shared/test_mcp_health_contract.py` (checked in Step 3) | Verified |
| `scripts/mcp_servers/health_response.py` | modify | Map the shared level to the capability state and reason code in the health body | REQ-007, AC-3 | `make_health_response(degraded_reasons=..., capabilities=...)` (`scripts/mcp_servers/health_response.py:38`) already carries the closed vocabulary | `tests/mcp_servers/test_mcp_dispatch.py` (checked in Step 3) | Verified |
| `scripts/mcp_servers/mdq/health_check.py` | modify | Report the mdq store level in the health body for the owning process | REQ-007, AC-3 | `_health_response()` composes `details`, `posture`, and `condition` (`scripts/mcp_servers/mdq/health_check.py:112`, `:125`, `:404`) | `tests/mcp_servers/mdq/test_mdq_health_posture.py` (checked in Step 3) | Verified |
| `scripts/agent/services/mcp_health.py` | modify | Readiness classification: capacity `critical` maps to `ready = false` for the owning process only | REQ-007, AC-3 | Existing Agent health/posture consumer of the shared contract (6 importers in the grimp graph) | `tests/agent/test_mcp_health_posture.py` (checked in Step 3) | Verified |
| `tests/shared/test_mcp_health_contract.py` | modify | The test pins the exact reason-code set (`:107`), so it must gain the capacity codes | REQ-007, AC-3 | `tests/shared/test_mcp_health_contract.py:11`, `:107` (checked in Step 3) | — (checked in Step 3) | Verified |
| `tests/mcp_servers/test_health_response.py` | modify | Assert the health body carries the capacity level and reason code through the shared mapping | REQ-007, AC-3 | Existing health-response test file (checked in Step 3) | — (checked in Step 3) | Verified |
| `tests/mcp_servers/mdq/test_mdq_health_posture.py` | modify | Health-body test for the capacity level and reason code | REQ-007, AC-3 | Existing mdq posture test file | — (checked in Step 3) | Verified |
| `tests/agent/test_mcp_health_posture.py` | modify | Readiness mapping test for the Agent's own store | REQ-007, AC-3 | Existing Agent posture test file | — (checked in Step 3) | Verified |
| `tests/integration/test_capacity_policy_invariant.py` | create | The INV-23 integration test: no capacity-critical store is reported as normally available, for each store's owning path | REQ-010, AC-3 | `registry/manifests/invariant_coverage.yaml:403` records INV-23 as `Not verified`, Integration Test, CI, Non-Blocking | — (checked in Step 3) | Verified |
| `registry/manifests/invariant_coverage.yaml` | modify | Generated artifact: INV-23 row moves to `Confirmed` with the test citation | REQ-010, AC-5 | Generated from `docs/10_adr/adr_01_index.md` (`tools/generate_reference_table.py:525`) | `tests/tools/test_generate_reference_table.py` (checked in Step 3) | Verified |
| `docs/40_shared/shared_01_overview.md` | modify | New `shared` module: responsibility and the import-direction note (pure leaf, no layer imports) | REQ-001 | `docs/00_index.md` task mapping: "Shared infra spec (config, logging, types, constants)" | N/A: documentation only (checked in Step 3) | Verified |
| `docs/41_db/db_08_active_databases.md` | modify | Per-store capacity policy, owner configuration, and operator recovery; state that backup age is report-only because no backup producer exists | REQ-006, REQ-011, AC-1, AC-5 | The file already states no backup schedule is defined by the code in this repository; its DB Path Reference block is generated | N/A: documentation only (checked in Step 3) | Verified |
| `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` | modify | The capacity codes enter the documented closed reason-code vocabulary | REQ-007, AC-3 | The doc documents the shared contract as the single definition both sides read (`:32`) | N/A: documentation only (checked in Step 3) | Verified |
| `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md` | modify | Monitoring specification: metric names, revalidation rule, report-only metrics, and readiness behavior, with no numeric thresholds in prose | REQ-007, REQ-008, REQ-011, AC-1, AC-5 | `docs/00_index.md` task mapping for Agent startup/monitoring | N/A: documentation only (checked in Step 3) | Verified |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | modify | Update `SHARED-006` with the owners, specifications, and evidence, and register the `Needs confirmation` markers for the unconfirmed default values | REQ-003, REQ-011, AC-5 | `SHARED-006` at `:234-247`; `tools/check_needs_confirmation_inventory.py` enforces the inventory | N/A: documentation only (checked in Step 3) | Verified |
| `docs/10_adr/adr_01_index.md` | modify | ADR-008 INV-23 matrix row changes from `Not verified (no capacity policy exists, SHARED-006)` to `Confirmed` with the CI test citation | REQ-010, AC-5 | `docs/10_adr/adr_01_index.md:225` | N/A: documentation only (checked in Step 3) | Verified |

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/db/helper.py` | `get_write_gate().check_write(operation)` at `:173` is the only process-wide write consult; the plan must show that capacity admission is not added here | REQ-005 (decision: no change, generic gate prohibited) |
| `scripts/db/write_gate.py` | The shutdown gate (`open`, `closing`, `closed`) must not be reused as a capacity gate | REQ-005 |
| `scripts/db/recovery.py` | `run_integrity_check()` (`:168`) and `_run_integrity_check()` (`:40`) are the existing integrity-check owner the collector calls | REQ-009 |
| `scripts/db/rotation.py` | The only existing file-size measurement (`:124`) and integrity call (`:136`); read to confirm no policy change is required | REQ-001 |
| `scripts/agent/diagnostic_store.py` | The safe diagnostic write path that must remain writable at critical | REQ-005 |
| `scripts/shared/mcp_dedup_config.py` | Recorded decisions D-5 (`_config_fingerprint` exclusion, `:52`, `:77`) and U-1 (no default); the three `[dedup]` keys and their ranges | REQ-004 |
| `scripts/mcp_servers/dedup_gate.py` | `dedup_store_error` (`:44`) is the retry-class behavior that must not regress | REQ-004, AC-4 |
| `scripts/eventbus/config.py` | The existing unit and direction convention (`:109-117`) the unit contract follows; out of scope for modification | REQ-002 |
| `config/eventbus.toml` | The documented direction comments (`:58-75`) and the existing capacity keys | REQ-002 |
| `scripts/agent/commands/cmd_session.py` | `_free_space_guard()` (`:251-257`) is a VACUUM precondition, not a capacity level; read to confirm it stays unchanged | REQ-002 (decision: no change) |
| `scripts/agent/workflow/state_store.py` | Already reports failure when persistence fails (`:258-345`); read to confirm no change is required | REQ-005 (decision: no change) |
| `scripts/agent/services/config_validators.py` | Field rules and validators reused by the registry entry; no new validator is expected | REQ-003 |
| `tools/generate_reference_table.py` | Generator behavior for the generated manifest rows (`_MANIFEST_SOURCES`, `UNBOUND_MANIFESTS`) | REQ-003 |
| `tests/mcp_servers/test_shipped_dedup_config.py` | Asserts the `[dedup]` table is identical across the shipped MCP configuration files; the dedup boundary must not break it | REQ-004 |
| `tests/mcp_servers/test_config_isolation_fail_closed.py` | Shows that a process cannot read another process's configuration file, which is why the RAG owner equality is enforced by validation and tests rather than a runtime cross-file read | REQ-003, UNK-04 |
| `tests/agent/workflow/test_session_diagnostics_wiring.py` | The existing test that the diagnostic write path stays available; the admission rule must keep it writable at critical | REQ-005, AC-4 |
| `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` | DD-25 (store-separation prohibitions), DD-26 (mandatory capacity policy), DD-22/DD-23 (schema mismatch and retention), Recovery Policy Matrix | REQ-005, REQ-010 |
| `docs/00_index.md` | Task-to-document mapping used for `Documentation Impact` | REQ-011 |
| `rules/toolchain.md` | §7 coverage gate and the full validation sequence | Validation plan |

## Acceptance Criteria
- AC-1 (REQ-003, REQ-011): every store in scope has an identified owning configuration file and an
  operations specification; `mdq.sqlite`, `session.sqlite`, `workflow.sqlite` owners are recorded,
  `rag.sqlite` has one owner file by decision with the other RAG configurations validated against it,
  and `mcp_dedup.sqlite` keeps its operator-supplied values with no default.
- AC-2 (REQ-002, REQ-003): thresholds change by editing configuration only; no numeric threshold
  appears in ADR-008, in the ADR index, or in documentation prose; the unconfirmed values carry a
  `Needs confirmation` marker registered in the governance inventory.
- AC-3 (REQ-001, REQ-007, REQ-010): no capacity-critical store is reported as normally available,
  and the integration test proves it for each store's owning reporting path.
- AC-4 (REQ-004, REQ-005, REQ-008, REQ-009): store-specific safety behavior is enforced and tested;
  dedup stays report-only, no generic gate is added, revalidation requires two consecutive normal
  samples plus an integrity confirmation, and integrity failure is critical.
- AC-5 (REQ-010, REQ-011): `SHARED-006` is updated with owners, specifications, and evidence, and the
  ADR-008 INV-23 row plus the generated invariant-coverage manifest report `Confirmed`; prose keeps no
  threshold values. `SHARED-006` is closed only when the CI evidence of AC-3 exists and the maintainer
  confirms the default values — documentation alone does not close it (the Issue's constraint).

## Tests
- REQ-001, REQ-002: unit tests for metric names, levels, the direction rule, unit normalization, and
  rejection of a severity-direction violation (`tests/shared/test_capacity_metrics.py`,
  `tests/db/test_db_config.py`, `tests/shared/test_config_validator.py`).
- REQ-003: configuration ownership and defaults, accepted-key set, and reload parity
  (`tests/shared/test_config_loader.py`,
  `tests/agent/services/test_config_reload.py`, `tests/agent/services/test_config_reload_parity.py`,
  `tests/integration/test_standard_config_integration.py`, `tests/tools/test_generate_reference_table.py`).
- REQ-004: dedup non-regression — `None` thresholds assign no level, status is report-only, and the
  existing dedup gate tests continue to pass (`tests/shared/test_mcp_dedup_metrics.py`, the existing
  dedup gate test set).
- REQ-005: per-store write admission (`tests/agent/test_session_persister.py`,
  `tests/agent/memory/test_memory_layer.py`, `tests/agent/workflow/test_workflow_engine.py`,
  `tests/rag/ingestion/test_rag_ingester.py`, `tests/mcp_servers/mdq/test_mdq_incremental_refresh.py`).
- REQ-006, REQ-009: integrity-failure and backup-age cases — backup age unconfigured by default reads
  as no level, and an integrity failure reads as critical immediately
  (`tests/db/test_db_maintenance.py`, `tests/shared/test_capacity_metrics.py`).
- REQ-007, REQ-008, REQ-010: readiness classification and revalidation
  (`tests/agent/test_mcp_health_posture.py`, `tests/mcp_servers/mdq/test_mdq_health_posture.py`,
  `tests/shared/test_mcp_health_contract.py`, `tests/integration/test_capacity_policy_invariant.py`).
- Baseline: `uv run pytest` at the current HEAD is 17650 passed, 1 failed
  (`tests/agent/test_agent_session.py::TestSessionIdConcurrency::test_concurrent_starts_produce_unique_ids`),
  which passes on a single-test rerun and is recorded as pre-existing flaky, not caused by this Plan.
  `diff-cover` currently reports "No lines with coverage information in this diff"; the Plan must raise
  new-code coverage to the `rules/toolchain.md` §7 gate (90%) for the changed lines.
- Run the full `rules/toolchain.md` sequence: format, lint, type, arch, security, test, coverage.

## Documentation Impact
Yes, `docs/*.md` must be updated for `REQ-001`, `REQ-006`, `REQ-007`, `REQ-010`, and `REQ-011`:
the Shared layer overview for the new module, the DB active-databases specification for the per-store
capacity policy and operator recovery, the MCP health reason-code vocabulary, the Agent monitoring
specification, and the governance issue ledger (`SHARED-006` plus the `Needs confirmation` markers),
each named through `docs/00_index.md`'s "Document References by Task" mapping. Prose states the
policy without numeric threshold values. The broader ledger and manifest sync is handled by the
documentation-sync issue (`AMEM-009`), which this Plan feeds.

## Assumptions
- `shared` stays a pure leaf: the vocabulary module imports no layer module, so measurements and the
  integrity check are supplied by the caller (`scripts/db/maintenance.py`, `scripts/db/recovery.py`).
- For processes that already have a periodic cycle (the Agent maintenance job) the level is cached and
  refreshed on that cycle; for processes without one (`mdq-mcp`, the dedup servers, the RAG pipeline
  server) the level is computed when health or an admission decision is needed. Recorded as an
  assumption because the Issue asks for a timer, and no scheduler exists in those processes.
- The free-disk metric is measured at the DB directory in MB; the VACUUM precondition in
  `scripts/agent/commands/cmd_session.py` remains a separate, documented safety rule and is not
  reclassified as a capacity level.
- The three `[dedup]` keys are not registered as manifest fields: the generated manifest covers Agent
  configuration fields derived from `scripts/agent/services/config_field_registry.py`, and MCP server
  keys are outside its scope. Recorded as an assumption pending maintainer confirmation.
- Numeric default thresholds are unconfirmed (needs-confirmation marker, per ADR-005); the direction
  (absolute units, warning/critical pairs, no default for backup age) is fixed by this Plan, so the
  values do not block the rows.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | The numeric default thresholds for each metric (free disk, WAL ratio or WAL size, growth rate, retention lag, backup age, integrity) | Maintainer decision; ADR-008 keeps values out of the ADR | Maintainer confirms the values; the Plan ships code defaults only for unambiguous metrics and marks each unconfirmed value with a `Needs confirmation` marker registered in `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | False (direction fixed: absolute units, one quantity per metric, backup age unconfigured by default) |
| UNK-02 | Whether verified backup age may gate write admission once a verified-backup producer exists | No backup producer or verified-backup record exists in this repository (`docs/41_db/db_08_active_databases.md`) | Maintainer decision; until then the metric is report-only and excluded from admission. Follow-up issue for the producer | False (no row depends on it) |
| UNK-03 | The RAG capacity owner file among the four configuration files that name `rag_db_path` | No single owner file exists; `docs/41_db/db_08_active_databases.md` only requires the files to refer to the same database | Decided in `Design`: `config/ingester.toml` (the write path that can refuse); the other RAG files carry the same values and are validated against the owner by `tests/rag/test_config_resolution.py` | False (rows exist either way) |
| UNK-04 | Whether a cross-file runtime drift check is possible for the RAG owner values | `ConfigLoader.restrict_to()` confines each process to its own file (`scripts/shared/config_loader.py:41`), so a runtime cross-file read would break configuration isolation | Decided in `Design`: equality is enforced by the RAG validator rule plus a test, not by a runtime cross-file read | False |
| UNK-05 | Whether the `audit.sqlite` capacity monitor reuses this vocabulary or keeps its own definition | `auditsql005` builds its own capacity monitor | Record the boundary in `docs/41_db/db_08_active_databases.md`; the audit store must import `scripts/shared/capacity_metrics.py`. Follow-up issue | False (out of scope) |
| UNK-06 | Bus Factor for the new module | Not measurable before the module exists | `tools/fill_affected_areas.py` reports the mechanical columns after the module lands | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/shared/capacity_metrics.py` | Create | Medium (new shared leaf; every reporting layer imports it) | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/shared/test_capacity_metrics.py` | Create | Low | N/A (new) | N/A (new) | not applicable (rsynced) |
| `scripts/db/config.py` | Modify | High (33 importers; `check_docs_consistency.py` derives the DB count from it) | 6 | High (96% single author) | not applicable (rsynced) |
| `tests/db/test_db_config.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/services/config_field_registry.py` | Modify | Medium (generates the config-ownership manifest; reload validation) | 12 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/production_config_validator.py` | Modify | Medium (accepted-key set for `config/agent.toml`) | 16 | High (100% single author) | not applicable (rsynced) |
| `tests/shared/test_config_loader.py` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/services/test_config_reload.py` | Modify | Low | 12 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/services/test_config_reload_parity.py` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `registry/manifests/config_ownership.yaml` | Modify | Medium (generated artifact consumed by the docs guard) | 13 | High (100% single author) | not applicable (rsynced) |
| `config/agent.toml` | Modify | Medium (Agent process configuration; compared with `scripts/db/config.py`) | 22 | High (98% single author) | existing cp line at deploy/deploy.sh:152; no change needed |
| `config/ingester.toml` | Modify | Low | 1 | High (100% single author) | existing cp line at deploy/deploy.sh:170; no change needed |
| `config/crawler.toml` | Modify | Low | 2 | High (100% single author) | existing cp line at deploy/deploy.sh:168; no change needed |
| `config/rag_pipeline_mcp_server.toml` | Modify | Low | 5 | High (100% single author) | existing cp line at deploy/deploy.sh:163; no change needed |
| `config/mdq_mcp_server.toml` | Modify | Low | 5 | High (100% single author) | existing cp line at deploy/deploy.sh:165; no change needed |
| `scripts/shared/config_validator.py` | Modify | Medium (schema stage for the RAG pipeline server and RAG configuration) | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/shared/test_config_validator.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `scripts/db/maintenance.py` | Modify | Medium (9 importers; the only store measurement owner) | 6 | High (96% single author) | not applicable (rsynced) |
| `tests/db/test_db_maintenance.py` | Modify | Low | 9 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/session_persister.py` | Modify | Medium (2 importers; write path that changes outcome at critical) | 6 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/memory/write_ops.py` | Modify | Medium (3 importers) | 5 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/workflow/task_ops.py` | Modify | Medium (4 importers; task-creation result changes at critical) | 2 | High (94% single author) | not applicable (rsynced) |
| `tests/agent/test_session_persister.py` | Modify | Low | 7 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_memory_layer.py` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/workflow/test_workflow_engine.py` | Modify | Low | 10 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/config_resolution.py` | Modify | Medium (5 importers; RAG schema stage) | 4 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/ingester.py` | Modify | Medium (ingestion entry point; 3 importers) | 8 | High (97% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/mdq/mdq_models.py` | Modify | Medium (mdq-mcp public configuration surface) | 7 | High (91% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/mdq/mdq_service.py` | Modify | Medium (index refresh path; refresh refusal is a caller-visible outcome) | 6 | High (92% single author) | not applicable (rsynced) |
| `tests/rag/test_config_resolution.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_rag_ingester.py` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/mdq/test_mdq_config.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/mdq/test_mdq_incremental_refresh.py` | Modify | Low | 6 | High (100% single author) | not applicable (rsynced) |
| `scripts/shared/mcp_dedup_metrics.py` | Modify | Low (1 importer, `scripts/shared/mcp_dedup.py`) | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/shared/test_mcp_dedup_metrics.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `scripts/shared/mcp_health_contract.py` | Modify | High (6 importers; closed vocabulary pinned by a test) | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/health_response.py` | Modify | High (every MCP server health endpoint builds its body through it) | 2 | High (86% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/mdq/health_check.py` | Modify | Medium (mdq health body content) | 3 | High (94% single author) | not applicable (rsynced) |
| `scripts/agent/services/mcp_health.py` | Modify | Medium (3 importers; readiness classification) | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/shared/test_mcp_health_contract.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/test_health_response.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/mdq/test_mdq_health_posture.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_mcp_health_posture.py` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/integration/test_capacity_policy_invariant.py` | Create | Low | N/A (new) | N/A (new) | not applicable (rsynced) |
| `registry/manifests/invariant_coverage.yaml` | Modify | Medium (generated from `docs/10_adr/adr_01_index.md`) | 20 | High (100% single author) | not applicable (rsynced) |
| `docs/40_shared/shared_01_overview.md` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `docs/41_db/db_08_active_databases.md` | Modify | Low | 12 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md` | Modify | Low | 8 | High (100% single author) | not applicable (rsynced) |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify | Medium (needs-confirmation inventory) | 45 | High (100% single author) | not applicable (rsynced) |
| `docs/10_adr/adr_01_index.md` | Modify | Medium (invariant matrix; drives the generated coverage manifest) | 34 | High (100% single author) | not applicable (rsynced) |

## Design
Architecture and design decisions, grounded in the Step 4 mapping and Step 5 analysis.

**Owner of the vocabulary.** `scripts/shared/capacity_metrics.py` is the single definition: metric
names (`db_size`, `wal_size`, `free_disk`, `growth_rate`, `backup_age`, `retention_lag`,
`integrity_state`), `CapacityLevel` (`ok`, `warning`, `critical`), `classify(value, warning,
critical, direction)`, and the revalidation state. `shared` is the only layer every other layer may
import (`rules/env.md` Architecture), so it is the only place a vocabulary can be read by `db`, `rag`,
`mcp_servers`, `agent`, and `eventbus` without an import-cycle or contract violation. Confirmed by the
grimp import graph (497 modules, 1858 imports) and `lint-imports` (10 contracts KEPT).
Candidates considered: `scripts/shared/capacity_metrics.py` (chosen), a `config/capacity.toml` shared
file (rejected — the Issue forbids it and ADR-002 configuration isolation confines each process to its
own file), `scripts/db/helper.py` (rejected — it would be a generic capacity gate, prohibited by
ADR-008 DD-25 and the Issue), `scripts/db/config.py` as the vocabulary owner (rejected — `db` cannot be
imported by `eventbus`, and `eventbus` already uses the same metric names).
The module stays pure: no I/O, no layer imports. Measurements and the integrity condition are supplied
by the caller; `scripts/db/maintenance.py` is the collector for the stores reachable through the DB
layer, and the RAG and mdq processes pass their own measurements.

**Unit contract.** Absolute units with the unit in the key name, following the existing EventBus
convention (`scripts/eventbus/config.py:109-117`), and the existing severity direction rule:
high-water metrics warn below critical; free disk warns above critical (less free space is worse).
The Issue's filesystem-usage percentage is dropped because it measures the same quantity as free disk
with interleaved severities (verified defect). EventBus files are not modified; the Plan records the
convention so the EventBus signals and the new signals stay compatible. `scripts/eventbus/config.py`
and `config/eventbus.toml` are reference files only, which also resolves the Issue's claim that the
vocabulary must "allow both units": one unit per metric, named in the key.

**Dedup boundary.** `scripts/shared/mcp_dedup_metrics.py` keeps its recorded decisions: operator-supplied
values with no default (U-1), status reported only and never gating store or dispatcher behavior
(D-6), keys excluded from `_config_fingerprint` (D-5), and the three keys stay unregistered in the
manifest. It gains only an adapter that maps its existing status to the shared level, so
`WARNING_FRACTION = 0.8` becomes the shared default warning fraction (warning at 0.8 of a configured
threshold, critical at the threshold). `scripts/mcp_servers/dedup_gate.py` is unchanged: the retry-class
fail-closed path for non-retryable tools with `dedup_store_error` and the dispatcher's already-resolved
`retryable` flag are preserved as tested behavior.

**Backup age.** No verified-backup producer exists in this repository (`docs/41_db/db_08_active_databases.md`:
no backup schedule is defined by the code; ADR-008's Recovery Policy Matrix records no backup source
for the audit store). A 72-hour critical default would make every store permanently critical, which
with the acceptance rule would stop the Agent on the first run. Decision: backup age defaults to
unconfigured (`None`), is classified report-only, and is excluded from write admission. The policy is
recorded in the monitoring specification; the producer is a follow-up issue.

**Admission.** Per-store admission is a small decision at the owning write path, consulting the cached
level: Session and Message (`scripts/agent/session_persister.py`), Episodic
(`scripts/agent/memory/write_ops.py`), workflow task creation (`scripts/agent/workflow/task_ops.py`),
RAG ingestion and rebuild (`scripts/rag/ingestion/ingester.py`), mdq index refresh
(`scripts/mcp_servers/mdq/mdq_service.py`). Dedup reports only. `scripts/db/helper.py` and
`scripts/db/write_gate.py` are unchanged, which is the resolution of the Issue's conflict with the
generic-gate prohibition. Safe reads and the safe diagnostic write path stay available at critical
(`scripts/agent/diagnostic_store.py`, `tests/agent/workflow/test_session_diagnostics_wiring.py`).

**Readiness vocabulary.** `scripts/shared/mcp_health_contract.py` remains the only owner of health reason
codes; the capacity codes are added to its closed set, which the pinned test
(`tests/shared/test_mcp_health_contract.py:107`) must reflect. `scripts/mcp_servers/health_response.py`
maps the level to the capability state and the reason code, `scripts/mcp_servers/mdq/health_check.py`
reports the store level for the process that owns it, and `scripts/agent/services/mcp_health.py` maps
capacity `critical` to `ready = false` for the owning process only. `scripts/agent/commands/cmd_session.py`
and `scripts/agent/workflow/state_store.py` need no change: the VACUUM guard is a separate precondition
and the state store already reports failure when persistence fails. Both are recorded as corrections to
the Issue's target list.

**Consumer scan (Step 3/5).** Scanned consumers of the changed public vocabulary:
`scripts/shared/mcp_health_contract.py` (6 importers), `scripts/shared/mcp_dedup_metrics.py`
(1 importer), `scripts/shared/mcp_dedup_config.py` (3), `scripts/db/config.py` (33),
`scripts/db/helper.py` (51), `scripts/db/maintenance.py` (9), `scripts/db/rotation.py` (3),
`scripts/db/write_gate.py` (3), `scripts/agent/services/mcp_health.py` (3),
`scripts/agent/session_persister.py` (2), `scripts/agent/memory/write_ops.py` (3),
`scripts/agent/workflow/task_ops.py` (4), `scripts/rag/config_resolution.py` (5),
`scripts/rag/ingestion/ingester.py` (3), `scripts/mcp_servers/mdq/mdq_models.py` (3).
Inventory-style candidates that pin an exact set were found only for the health vocabulary
(`tests/shared/test_mcp_health_contract.py:107`); no test pins the size of `config_ownership.yaml`
(`tests/tools/test_generate_reference_table.py:911`, `:981` are dynamic or size limits). No covered
instruction file gains text, and `tools/check_module_size.py` reports all current target files under
the 32768-byte limit, so the new module must stay within it.

**Predictable fallout.** `check_docs_consistency.py` compares any prose claim about the number of
SQLite databases with `scripts/db/config.py`'s `DbConfig` field count (`tools/check_docs_consistency.py:735-760`);
the Plan adds no database and changes no `*_db_path` field, so the DB count claims and the generated
DB Path Reference block in `docs/90_deployment/deployment_01_deployment.md` stay consistent.
`vulture --min-confidence 80` reports no findings on the affected files; `bandit -c pyproject.toml`
reports one pre-existing High at `scripts/agent/commands/cmd_session.py:115` (an assert), outside this
Plan's scope. Complexity for the files the Plan touches is at most B (`scripts/db/config.py` `DbConfig`
B(8), `scripts/shared/mcp_dedup_metrics.py` `collect_dedup_metrics` B(6),
`scripts/rag/config_resolution.py` `_require_search_fields` B(6)), so no new function needs a
complexity exemption.

**Operational check.** The EventBus service is live on port 8015 (pid 2733253) and holds only
`eventbus.sqlite` (`fuser`); every other `/opt/llm/db/*.sqlite` file is unheld, so the new policy does
not have to account for a live writer in another process at implementation time. The persisted schema
check is not applicable: no schema change is planned.

**Release sequencing.** The vocabulary module must land before the collector and before any admission
call site, because every later phase imports it. The dedup adapter lands after the vocabulary and
before the health mapping, so the report-only path is proven before any readiness change.

## Implementation steps
1. **Phase 1: Shared capacity vocabulary**
   - [ ] Create the metric vocabulary, level enum, direction rule, unit contract, `classify()`, and the
     revalidation state tracker (REQ-001, REQ-002, REQ-008, REQ-009; `scripts/shared/capacity_metrics.py`)
   - [ ] Unit tests for names, direction, classification, revalidation, and unconfigured metrics
     (REQ-001, REQ-002, REQ-008, AC-3; `tests/shared/test_capacity_metrics.py`)
2. **Phase 2: Typed thresholds, configuration, and registration**
   - [ ] Add the typed capacity configuration and the mapping-based builder (REQ-002, REQ-003;
     `scripts/db/config.py`)
   - [ ] Configuration tests for defaults, unit-suffixed keys, and direction violations
     (REQ-002, REQ-003, AC-2; `tests/db/test_db_config.py`)
   - [ ] Register the `capacity` fields for reload validation and for the generated manifest
     (REQ-003; `scripts/agent/services/config_field_registry.py`)
   - [ ] Extend the accepted-key set derived from the typed configuration (REQ-003;
     `scripts/agent/production_config_validator.py`)
   - [ ] Accepted-key, section, and parity tests for the new fields (REQ-003, AC-2;
     `tests/shared/test_config_loader.py`, `tests/agent/services/test_config_reload.py`,
     `tests/agent/services/test_config_reload_parity.py`)
   - [ ] Refresh the generated manifest with `uv run python tools/generate_reference_table.py --check`
     (REQ-003, AC-2; `registry/manifests/config_ownership.yaml`)
   - [ ] Add the `[capacity]` block to the owning configuration files: Agent, RAG owner, RAG read and
     crawl copies, mdq (REQ-003, AC-1; `config/agent.toml`, `config/ingester.toml`,
     `config/crawler.toml`, `config/rag_pipeline_mcp_server.toml`, `config/mdq_mcp_server.toml`)
   - [ ] Add the capacity-block validation rule for the RAG configuration mapping
     (REQ-002, REQ-003; `scripts/shared/config_validator.py`, `tests/shared/test_config_validator.py`)
3. **Phase 3: Measurement, growth, and integrity**
   - [ ] Collect DB size, WAL size, free disk, growth from two samples, the report-only backup-age value, and
     the integrity condition on the existing maintenance cycle, and feed the tracker
     (REQ-001, REQ-006, REQ-008, REQ-009; `scripts/db/maintenance.py`)
   - [ ] Measurement tests, including the immediate-critical integrity case
     (REQ-001, REQ-009, AC-3, AC-4; `tests/db/test_db_maintenance.py`)
4. **Phase 4: Session, memory, and workflow admission**
   - [ ] Refuse Session and Message writes at critical while keeping the diagnostic write path
     (REQ-005, REQ-008; `scripts/agent/session_persister.py`)
   - [ ] Refuse Episodic writes at critical (REQ-005; `scripts/agent/memory/write_ops.py`)
   - [ ] Refuse new task creation at critical and return a failed result (REQ-005;
     `scripts/agent/workflow/task_ops.py`)
   - [ ] Admission tests for each write path (REQ-005, AC-4; `tests/agent/test_session_persister.py`,
     `tests/agent/memory/test_memory_layer.py`, `tests/agent/workflow/test_workflow_engine.py`)
5. **Phase 5: RAG and mdq admission**
   - [ ] Resolve the capacity keys for the RAG process with the owner decision applied
     (REQ-002, REQ-003; `scripts/rag/config_resolution.py`)
   - [ ] Refuse ingestion and rebuild at critical; keep safe reads (REQ-005;
     `scripts/rag/ingestion/ingester.py`)
   - [ ] Optional capacity fields for mdq and refusal of index refresh at critical (REQ-002, REQ-003,
     REQ-005; `scripts/mcp_servers/mdq/mdq_models.py`, `scripts/mcp_servers/mdq/mdq_service.py`)
   - [ ] Owner-value equality test across the three RAG configuration files, and admission tests
     (REQ-002, REQ-005, AC-2, AC-4; `tests/rag/test_config_resolution.py`,
     `tests/rag/ingestion/test_rag_ingester.py`, `tests/mcp_servers/mdq/test_mdq_config.py`,
     `tests/mcp_servers/mdq/test_mdq_incremental_refresh.py`)
6. **Phase 6: Dedup adapter and readiness vocabulary**
   - [ ] Dedup adapter to the shared levels, behavior preserved as report-only (REQ-001, REQ-004;
     `scripts/shared/mcp_dedup_metrics.py`, `tests/shared/test_mcp_dedup_metrics.py`)
   - [ ] Add the capacity codes to the closed reason-code vocabulary and map the level in the health
     body (REQ-007; `scripts/shared/mcp_health_contract.py`, `scripts/mcp_servers/health_response.py`,
     `scripts/mcp_servers/mdq/health_check.py`, `scripts/agent/services/mcp_health.py`)
   - [ ] Readiness and reason-code tests, including the pinned reason-code set and the health-body
     mapping test (REQ-007, AC-3; `tests/shared/test_mcp_health_contract.py`,
     `tests/mcp_servers/test_health_response.py`, `tests/mcp_servers/mdq/test_mdq_health_posture.py`,
     `tests/agent/test_mcp_health_posture.py`)
7. **Phase 7: INV-23 evidence**
   - [ ] Integration test that no capacity-critical store is reported as normally available for each
     store's owning reporting path (REQ-010, AC-3; `tests/integration/test_capacity_policy_invariant.py`)
   - [ ] Record the evidence in the ADR index row and regenerate the coverage manifest
     (REQ-010, AC-5; `docs/10_adr/adr_01_index.md`, `registry/manifests/invariant_coverage.yaml`)
8. **Phase 8: Documentation, ledger, and deployment verification**
   - [ ] Per-store capacity policy, owners, report-only backup age, and operator recovery in the DB and
     monitoring specifications, and the new module in the Shared layer overview
     (REQ-006, REQ-011, AC-1, AC-5; `docs/41_db/db_08_active_databases.md`,
     `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md`,
     `docs/40_shared/shared_01_overview.md`, `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`)
   - [ ] Update `SHARED-006` with owners, specifications, and evidence, and register the
     `Needs confirmation` markers for the unconfirmed defaults (REQ-003, REQ-011, AC-5;
     `docs/00_governance/governance_03_issue-and-uncertainty-management.md`)
   - [ ] Deployment verification: `scripts/`, `tests/`, `docs/`, and `registry/` are rsynced as whole
     trees (`deploy/deploy.sh:73`, `:82`, `:199`, `:207`) and every configuration file in this Plan
     already has a `cp` line (`deploy/deploy.sh:152-167`), so no `deploy.sh` change is required; run
     `uv run python tools/run_validation_gates.py` for the changed `docs/` paths and confirm the
     generated blocks (`registry/manifests/config_ownership.yaml`, `registry/manifests/invariant_coverage.yaml`,
     the DB Path Reference block) are current. No service restart is required: the live EventBus
     process keeps its own configuration. (REQ-003, REQ-010, AC-2; `rules/env.md` Architecture)

### Release units
N/A: no release unit — every phase is validated alone at its own commit: Phase 1's vocabulary module is validated by its own unit tests before Phase 3 adds the caller, and Phase 6's vocabulary change and the test that pins the reason-code set are both inside that phase.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/shared/capacity_metrics.py` | Unit | `uv run pytest tests/shared/test_capacity_metrics.py`, `uv run ruff check`, `uv run mypy` | Classification, direction rule, revalidation, and unconfigured metrics pass; module under the 32768-byte limit |
| `scripts/db/config.py` | Unit | `uv run pytest tests/db/test_db_config.py` | Defaults, unit-suffixed keys, direction violation rejection |
| Registration and manifest | Unit + generated-artifact check | `uv run python tools/generate_reference_table.py --check`, `uv run pytest tests/tools/test_generate_reference_table.py tests/shared/test_config_loader.py tests/agent/services/test_config_reload_parity.py` | Generated manifest current; accepted-key set includes the new fields; parity holds |
| `scripts/db/maintenance.py` | Unit | `uv run pytest tests/db/test_db_maintenance.py` | Measurement and integrity-failure cases |
| Admission call sites | Unit | `uv run pytest tests/agent/test_session_persister.py tests/agent/memory/test_memory_layer.py tests/agent/workflow/test_workflow_engine.py tests/rag/ingestion/test_rag_ingester.py tests/mcp_servers/mdq/test_mdq_incremental_refresh.py` | Refusal at critical, safe read and diagnostic paths preserved |
| Dedup non-regression | Unit | `uv run pytest tests/shared/test_mcp_dedup_metrics.py tests/mcp_servers/` dedup gate tests | Report-only, no gating, retry-class behavior unchanged |
| Health vocabulary | Unit | `uv run pytest tests/shared/test_mcp_health_contract.py tests/mcp_servers/test_health_response.py tests/mcp_servers/mdq/test_mdq_health_posture.py tests/agent/test_mcp_health_posture.py` | Closed vocabulary includes the capacity codes; readiness mapping |
| INV-23 | Integration | `uv run pytest tests/integration/test_capacity_policy_invariant.py` | No capacity-critical store reported as normally available; ADR index row and generated manifest report `Confirmed` |
| Architecture | Contract | `uv run lint-imports` | 10 contracts KEPT; the new `shared` module imports no layer module |
| Docs and ledger | Guard | `uv run python tools/run_validation_gates.py` | No stale claim, no unregistered `Needs confirmation` marker, no `tools/`↔`TOOL_DESCRIPTIONS.md` drift |
| Coverage | Gate | `uv run pytest --cov` then `diff-cover` against the changed lines | 90% of changed lines covered (`rules/toolchain.md` §7); baseline reports no diff coverage today |
| Full suite | Regression | `uv run pytest` | 17650 passed as the baseline; the known flaky `TestSessionIdConcurrency::test_concurrent_starts_produce_unique_ids` is rerun once before any conclusion |

## Risks
- **Risk**: a numeric default makes a store permanently critical (the backup-age case) → **Mitigation**:
  defaults are `None` for metrics with no producer, so an unconfigured metric assigns no level;
  only metrics with a producer can reach `critical`.
- **Risk**: the dedup adapter changes behavior that three recorded decisions depend on (D-5, D-6, U-1)
  → **Mitigation**: the adapter maps names only; the fingerprint exclusion and the no-default rule are
  asserted by tests, and the dedup gate tests are run unchanged.
- **Risk**: a per-store admission implemented as a shared helper becomes the generic gate the ADR
  prohibits → **Mitigation**: admission lives at each owning write path; `scripts/db/helper.py` and
  `scripts/db/write_gate.py` are reference files that must not change, and the plan records this as a
  frozen constraint.
- **Risk**: the RAG owner decision cannot be enforced at runtime because configuration isolation
  confines each process to its own file → **Mitigation**: enforce equality through the validator rule and
  a test, not a runtime cross-file read; if a runtime check is required, it becomes a separate issue.
- **Risk**: the `audit.sqlite` monitor defines a second capacity vocabulary, recreating the drift this
  Plan is meant to remove → **Mitigation**: state the boundary in the DB specification and record the
  follow-up issue; the audit store is out of scope for this Plan's rows.
- **Risk**: the pre-existing flaky test is mistaken for a regression from this Plan → **Mitigation**:
  rerun it in isolation before attributing a failure; the baseline failure is recorded in the Tests
  section.
- **Risk**: coverage gate cannot be met because `diff-cover` currently reports no diff coverage
  → **Mitigation**: the Plan's test rows are the changed lines; the coverage step is run against the
  actual diff at implementation time.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`.

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: shared capacity vocabulary | Completed | — | 20261204-014959 | Must land before any importer |
| 2 | Phase 2: typed thresholds, configuration, registration | Completed | — | 20261204-014959 | Manifest is generated, not hand-edited |
| 3 | Phase 3: measurement, growth, integrity | Completed | — | 20261204-014959 | Release unit with Phase 1 |
| 4 | Phase 4: session, memory, workflow admission | Completed | — | 20261204-014959 |  |
| 5 | Phase 5: RAG and mdq admission | Completed | — | 20261204-014959 |  |
| 6 | Phase 6: dedup adapter and readiness vocabulary | Completed | — | 20261204-014959 | Release unit |
| 7 | Phase 7: INV-23 evidence | Completed | — | 20261204-014959 | Updates the ADR index and the generated manifest |
| 8 | Phase 8: documentation, ledger, deployment verification | Completed | — | 20261204-014959 | `run_validation_gates.py` for `docs/` paths |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | No Blocking unknown: direction is fixed by this Plan, and the numeric values remain `Needs confirmation` (UNK-01) | N/A at plan time | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| Follow-up: verified-backup producer for the backup-age metric | Phase 1, Phase 8 | Issue | To create | Repository owner | — |
| Follow-up: `audit.sqlite` capacity monitor must import the shared vocabulary | Phase 1, Phase 7 | Issue | To create | Repository owner | — |
| implementations/20261203-171742_01_scripts_shared_capacity_metrics.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261203-171742_03_scripts_db_config.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261203-171742_05_scripts_agent_services_config_field_registry.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261203-171742_06_scripts_agent_production_config_validator.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261203-171742_10_registry_manifests_config_ownership.yaml.md | 2,8 | Procedure | Completed | — | — |
| implementations/20261203-171742_11_config_agent.toml.md | 2 | Procedure | Completed | — | — |
| implementations/20261203-171742_12_config_ingester.toml.md | 2 | Procedure | Completed | — | — |
| implementations/20261203-171742_13_config_crawler.toml.md | 2 | Procedure | Completed | — | — |
| implementations/20261203-171742_14_config_rag_pipeline_mcp_server.toml.md | 2 | Procedure | Completed | — | — |
| implementations/20261203-171742_15_config_mdq_mcp_server.toml.md | 2 | Procedure | Completed | — | — |
| implementations/20261203-171742_16_scripts_shared_config_validator.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261203-171742_18_scripts_db_maintenance.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261203-171742_20_scripts_agent_session_persister.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261203-171742_21_scripts_agent_memory_write_ops.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261203-171742_22_scripts_agent_workflow_task_ops.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261203-171742_26_scripts_rag_config_resolution.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261203-171742_27_scripts_rag_ingestion_ingester.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261203-171742_28_scripts_mcp_servers_mdq_mdq_models.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261203-171742_29_scripts_mcp_servers_mdq_mdq_service.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261203-171742_30_tests_rag_test_config_resolution.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261203-171742_32_tests_mcp_servers_mdq_test_mdq_config.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261203-171742_34_scripts_shared_mcp_dedup_metrics.py.md | 6 | Procedure | Completed | — | — |
| implementations/20261203-171742_36_scripts_shared_mcp_health_contract.py.md | 6 | Procedure | Completed | — | — |
| implementations/20261203-171742_37_scripts_mcp_servers_health_response.py.md | 6 | Procedure | Completed | — | — |
| implementations/20261203-171742_38_scripts_mcp_servers_mdq_health_check.py.md | 6 | Procedure | Completed | — | — |
| implementations/20261203-171742_39_scripts_agent_services_mcp_health.py.md | 6 | Procedure | Completed | — | — |
| implementations/20261203-171742_41_tests_mcp_servers_test_health_response.py.md | 6 | Procedure | Completed | — | — |
| implementations/20261203-171742_44_tests_integration_test_capacity_policy_invariant.py.md | 7 | Procedure | Completed | — | — |
| implementations/20261203-171742_45_registry_manifests_invariant_coverage.yaml.md | 7,8 | Procedure | Completed | — | — |
| implementations/20261203-171742_46_docs_40_shared_shared_01_overview.md.md | 8 | Procedure | Completed | — | — |
| implementations/20261203-171742_47_docs_41_db_db_08_active_databases.md.md | 8 | Procedure | Completed | — | — |
| implementations/20261203-171742_48_docs_22_mcp_mcp_06_10_health-reasons-and-error-kinds.md.md | 8 | Procedure | Completed | — | — |
| implementations/20261203-171742_49_docs_23_agent_agent_10_05_operations-and-observability-monitoring.md.md | 8 | Procedure | Completed | — | — |
| implementations/20261203-171742_50_docs_00_governance_governance_03_issue-and-uncertainty-management.md.md | 8 | Procedure | Completed | — | — |
| implementations/20261203-171742_51_docs_10_adr_adr_01_index.md.md | 7 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261127-085934_amem006_sqlite-capacity-policies.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261203-155954
- **Evidence revision**: 2043c2f0953e2a466750abec2dbdd15fb9b48bee
  - Every `checked in Step 3` and `checked in Step 5` claim in `Problem`, `Design`, and the
    target-table `Repository Evidence` column, and the importer counts, were measured at this
    revision (`tools/check_evidence_freshness.py record`).
- **Related target files**: `scripts/shared/capacity_metrics.py`, `tests/shared/test_capacity_metrics.py`, `scripts/db/config.py`, `tests/db/test_db_config.py`, `scripts/agent/services/config_field_registry.py`, `scripts/agent/production_config_validator.py`, `tests/shared/test_config_loader.py`, `tests/agent/services/test_config_reload.py`, `tests/agent/services/test_config_reload_parity.py`, `registry/manifests/config_ownership.yaml`, `config/agent.toml`, `config/ingester.toml`, `config/crawler.toml`, `config/rag_pipeline_mcp_server.toml`, `config/mdq_mcp_server.toml`, `scripts/shared/config_validator.py`, `tests/shared/test_config_validator.py`, `scripts/db/maintenance.py`, `tests/db/test_db_maintenance.py`, `scripts/agent/session_persister.py`, `scripts/agent/memory/write_ops.py`, `scripts/agent/workflow/task_ops.py`, `tests/agent/test_session_persister.py`, `tests/agent/memory/test_memory_layer.py`, `tests/agent/workflow/test_workflow_engine.py`, `scripts/rag/config_resolution.py`, `scripts/rag/ingestion/ingester.py`, `scripts/mcp_servers/mdq/mdq_models.py`, `scripts/mcp_servers/mdq/mdq_service.py`, `tests/rag/test_config_resolution.py`, `tests/rag/ingestion/test_rag_ingester.py`, `tests/mcp_servers/mdq/test_mdq_config.py`, `tests/mcp_servers/mdq/test_mdq_incremental_refresh.py`, `scripts/shared/mcp_dedup_metrics.py`, `tests/shared/test_mcp_dedup_metrics.py`, `scripts/shared/mcp_health_contract.py`, `scripts/mcp_servers/health_response.py`, `scripts/mcp_servers/mdq/health_check.py`, `scripts/agent/services/mcp_health.py`, `tests/shared/test_mcp_health_contract.py`, `tests/mcp_servers/test_health_response.py`, `tests/mcp_servers/mdq/test_mdq_health_posture.py`, `tests/agent/test_mcp_health_posture.py`, `tests/integration/test_capacity_policy_invariant.py`, `registry/manifests/invariant_coverage.yaml`, `docs/40_shared/shared_01_overview.md`, `docs/41_db/db_08_active_databases.md`, `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`, `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`, `docs/10_adr/adr_01_index.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue `Proposed Realization Approach` (shared leaf module) and `Adversarial Verification` (vocabulary conflict with EventBus) | `scripts/shared/capacity_metrics.py` | 1 | AC-2, AC-3 | `tests/shared/test_capacity_metrics.py` | Derived from confirmed evidence |
| REQ-002 | Issue `Adversarial Verification` - defect: inconsistent percentage defaults and the EventBus absolute-unit convention | `scripts/shared/capacity_metrics.py` | 1 | AC-2, AC-3 | `tests/shared/test_capacity_metrics.py` | Confirmed by repository evidence |
| REQ-008 | Issue `Required Changes` (revalidation before critical returns to normal) | `scripts/shared/capacity_metrics.py` | 1 | AC-2, AC-3 | `tests/shared/test_capacity_metrics.py` | Explicit in issue |
| REQ-009 | Issue `Required Changes` (integrity failure is critical) | `scripts/shared/capacity_metrics.py` | 1 | AC-2, AC-3 | `tests/shared/test_capacity_metrics.py` | Explicit in issue |
| REQ-001 | Issue `Proposed Realization Approach` (shared leaf module) and `Adversarial Verification` (vocabulary conflict with EventBus) | `tests/shared/test_capacity_metrics.py` | 1 | AC-3 | N/A: this row is the test itself | Derived from confirmed evidence |
| REQ-002 | Issue `Adversarial Verification` - defect: inconsistent percentage defaults and the EventBus absolute-unit convention | `tests/shared/test_capacity_metrics.py` | 1 | AC-3 | N/A: this row is the test itself | Confirmed by repository evidence |
| REQ-008 | Issue `Required Changes` (revalidation before critical returns to normal) | `tests/shared/test_capacity_metrics.py` | 1 | AC-3 | N/A: this row is the test itself | Explicit in issue |
| REQ-002 | Issue `Adversarial Verification` - defect: inconsistent percentage defaults and the EventBus absolute-unit convention | `scripts/db/config.py` | 2 | AC-2 | `tests/db/test_db_config.py` | Confirmed by repository evidence |
| REQ-003 | Issue `Required Changes` (owner configuration, no shared capacity file) and `Constraints` (no numeric thresholds in ADR-008); unconfirmed default values (UNK-01) | `scripts/db/config.py` | 2 | AC-2 | `tests/db/test_db_config.py` | Needs confirmation |
| REQ-002 | Issue `Adversarial Verification` - defect: inconsistent percentage defaults and the EventBus absolute-unit convention | `tests/db/test_db_config.py` | 2 | AC-2 | N/A: this row is the test itself | Confirmed by repository evidence |
| REQ-003 | Issue `Required Changes` (owner configuration, no shared capacity file) and `Constraints` (no numeric thresholds in ADR-008) | `tests/db/test_db_config.py` | 2 | AC-2 | N/A: this row is the test itself | Confirmed by repository evidence |
| REQ-003 | Issue `Required Changes` (owner configuration, no shared capacity file) and `Constraints` (no numeric thresholds in ADR-008) | `scripts/agent/services/config_field_registry.py` | 2 | AC-2 | `tests/agent/services/test_config_reload.py`, `tests/agent/services/test_config_reload_parity.py` | Confirmed by repository evidence |
| REQ-003 | Issue `Required Changes` (owner configuration, no shared capacity file) and `Constraints` (no numeric thresholds in ADR-008) | `scripts/agent/production_config_validator.py` | 2 | AC-2 | `tests/shared/test_config_loader.py` | Confirmed by repository evidence |
| REQ-003 | Issue `Required Changes` (owner configuration, no shared capacity file) and `Constraints` (no numeric thresholds in ADR-008) | `tests/shared/test_config_loader.py` | 2 | AC-2 | N/A: this row is the test itself | Confirmed by repository evidence |
| REQ-003 | Issue `Required Changes` (owner configuration, no shared capacity file) and `Constraints` (no numeric thresholds in ADR-008) | `tests/agent/services/test_config_reload.py` | 2 | AC-2 | N/A: this row is the test itself | Confirmed by repository evidence |
| REQ-003 | Issue `Required Changes` (owner configuration, no shared capacity file) and `Constraints` (no numeric thresholds in ADR-008) | `tests/agent/services/test_config_reload_parity.py` | 2 | AC-2 | N/A: this row is the test itself | Confirmed by repository evidence |
| REQ-003 | Issue `Required Changes` (owner configuration, no shared capacity file) and `Constraints` (no numeric thresholds in ADR-008) | `registry/manifests/config_ownership.yaml` | 2, 8 | AC-2 | `tests/tools/test_generate_reference_table.py` | Confirmed by repository evidence |
| REQ-003 | Issue `Required Changes` (owner configuration, no shared capacity file) and `Constraints` (no numeric thresholds in ADR-008); unconfirmed default values (UNK-01) | `config/agent.toml` | 2 | AC-1, AC-2 | `tests/integration/test_standard_config_integration.py` | Needs confirmation |
| REQ-002 | Issue `Adversarial Verification` - defect: inconsistent percentage defaults and the EventBus absolute-unit convention | `config/ingester.toml` | 2 | AC-1, AC-2 | `tests/rag/test_config_resolution.py` | Confirmed by repository evidence |
| REQ-003 | Issue `Required Changes` (owner configuration, no shared capacity file) and `Constraints` (no numeric thresholds in ADR-008); unconfirmed default values (UNK-01) | `config/ingester.toml` | 2 | AC-1, AC-2 | `tests/rag/test_config_resolution.py` | Needs confirmation |
| REQ-002 | Issue `Adversarial Verification` - defect: inconsistent percentage defaults and the EventBus absolute-unit convention | `config/crawler.toml` | 2 | AC-1, AC-2 | `tests/rag/test_config_resolution.py` | Confirmed by repository evidence |
| REQ-003 | Issue `Required Changes` (owner configuration, no shared capacity file) and `Constraints` (no numeric thresholds in ADR-008); unconfirmed default values (UNK-01) | `config/crawler.toml` | 2 | AC-1, AC-2 | `tests/rag/test_config_resolution.py` | Needs confirmation |
| REQ-002 | Issue `Adversarial Verification` - defect: inconsistent percentage defaults and the EventBus absolute-unit convention | `config/rag_pipeline_mcp_server.toml` | 2 | AC-1, AC-2 | `tests/rag/test_config_resolution.py` | Confirmed by repository evidence |
| REQ-003 | Issue `Required Changes` (owner configuration, no shared capacity file) and `Constraints` (no numeric thresholds in ADR-008); unconfirmed default values (UNK-01) | `config/rag_pipeline_mcp_server.toml` | 2 | AC-1, AC-2 | `tests/rag/test_config_resolution.py` | Needs confirmation |
| REQ-003 | Issue `Required Changes` (owner configuration, no shared capacity file) and `Constraints` (no numeric thresholds in ADR-008); unconfirmed default values (UNK-01) | `config/mdq_mcp_server.toml` | 2 | AC-1, AC-2 | `tests/mcp_servers/mdq/test_mdq_config.py` | Needs confirmation |
| REQ-002 | Issue `Adversarial Verification` - defect: inconsistent percentage defaults and the EventBus absolute-unit convention | `scripts/shared/config_validator.py` | 2 | AC-2 | `tests/shared/test_config_validator.py` | Confirmed by repository evidence |
| REQ-003 | Issue `Required Changes` (owner configuration, no shared capacity file) and `Constraints` (no numeric thresholds in ADR-008) | `scripts/shared/config_validator.py` | 2 | AC-2 | `tests/shared/test_config_validator.py` | Confirmed by repository evidence |
| REQ-002 | Issue `Adversarial Verification` - defect: inconsistent percentage defaults and the EventBus absolute-unit convention | `tests/shared/test_config_validator.py` | 2 | AC-2 | N/A: this row is the test itself | Confirmed by repository evidence |
| REQ-001 | Issue `Proposed Realization Approach` (shared leaf module) and `Adversarial Verification` (vocabulary conflict with EventBus) | `scripts/db/maintenance.py` | 3 | AC-3 | `tests/db/test_db_maintenance.py` | Derived from confirmed evidence |
| REQ-006 | Issue `Adversarial Verification` - defect (blocking): verified backup age has no producer | `scripts/db/maintenance.py` | 3 | AC-3 | `tests/db/test_db_maintenance.py` | Derived from confirmed evidence |
| REQ-008 | Issue `Required Changes` (revalidation before critical returns to normal) | `scripts/db/maintenance.py` | 3 | AC-3 | `tests/db/test_db_maintenance.py` | Explicit in issue |
| REQ-009 | Issue `Required Changes` (integrity failure is critical) | `scripts/db/maintenance.py` | 3 | AC-3 | `tests/db/test_db_maintenance.py` | Explicit in issue |
| REQ-001 | Issue `Proposed Realization Approach` (shared leaf module) and `Adversarial Verification` (vocabulary conflict with EventBus) | `tests/db/test_db_maintenance.py` | 3 | AC-3, AC-4 | N/A: this row is the test itself | Derived from confirmed evidence |
| REQ-009 | Issue `Required Changes` (integrity failure is critical) | `tests/db/test_db_maintenance.py` | 3 | AC-3, AC-4 | N/A: this row is the test itself | Explicit in issue |
| REQ-005 | Issue `Required Changes` (per-store behavior) and `Adversarial Verification` - conflict with the generic-gate prohibition | `scripts/agent/session_persister.py` | 4 | AC-4 | `tests/agent/test_session_persister.py` | Confirmed by repository evidence |
| REQ-008 | Issue `Required Changes` (revalidation before critical returns to normal) | `scripts/agent/session_persister.py` | 4 | AC-4 | `tests/agent/test_session_persister.py` | Explicit in issue |
| REQ-005 | Issue `Required Changes` (per-store behavior) and `Adversarial Verification` - conflict with the generic-gate prohibition | `scripts/agent/memory/write_ops.py` | 4 | AC-4 | `tests/agent/memory/test_memory_layer.py` | Confirmed by repository evidence |
| REQ-008 | Issue `Required Changes` (revalidation before critical returns to normal) | `scripts/agent/memory/write_ops.py` | 4 | AC-4 | `tests/agent/memory/test_memory_layer.py` | Explicit in issue |
| REQ-005 | Issue `Required Changes` (per-store behavior) and `Adversarial Verification` - conflict with the generic-gate prohibition | `scripts/agent/workflow/task_ops.py` | 4 | AC-4 | `tests/agent/workflow/test_workflow_engine.py` | Confirmed by repository evidence |
| REQ-005 | Issue `Required Changes` (per-store behavior) and `Adversarial Verification` - conflict with the generic-gate prohibition | `tests/agent/test_session_persister.py` | 4 | AC-4 | N/A: this row is the test itself | Confirmed by repository evidence |
| REQ-005 | Issue `Required Changes` (per-store behavior) and `Adversarial Verification` - conflict with the generic-gate prohibition | `tests/agent/memory/test_memory_layer.py` | 4 | AC-4 | N/A: this row is the test itself | Confirmed by repository evidence |
| REQ-005 | Issue `Required Changes` (per-store behavior) and `Adversarial Verification` - conflict with the generic-gate prohibition | `tests/agent/workflow/test_workflow_engine.py` | 4 | AC-4 | N/A: this row is the test itself | Confirmed by repository evidence |
| REQ-002 | Issue `Adversarial Verification` - defect: inconsistent percentage defaults and the EventBus absolute-unit convention | `scripts/rag/config_resolution.py` | 5 | AC-2 | `tests/rag/test_config_resolution.py` | Confirmed by repository evidence |
| REQ-003 | Issue `Required Changes` (owner configuration, no shared capacity file) and `Constraints` (no numeric thresholds in ADR-008) | `scripts/rag/config_resolution.py` | 5 | AC-2 | `tests/rag/test_config_resolution.py` | Confirmed by repository evidence |
| REQ-005 | Issue `Required Changes` (per-store behavior) and `Adversarial Verification` - conflict with the generic-gate prohibition | `scripts/rag/ingestion/ingester.py` | 5 | AC-4 | `tests/rag/ingestion/test_rag_ingester.py` | Confirmed by repository evidence |
| REQ-002 | Issue `Adversarial Verification` - defect: inconsistent percentage defaults and the EventBus absolute-unit convention | `scripts/mcp_servers/mdq/mdq_models.py` | 5 | AC-2 | `tests/mcp_servers/mdq/test_mdq_config.py` | Confirmed by repository evidence |
| REQ-003 | Issue `Required Changes` (owner configuration, no shared capacity file) and `Constraints` (no numeric thresholds in ADR-008) | `scripts/mcp_servers/mdq/mdq_models.py` | 5 | AC-2 | `tests/mcp_servers/mdq/test_mdq_config.py` | Confirmed by repository evidence |
| REQ-005 | Issue `Required Changes` (per-store behavior) and `Adversarial Verification` - conflict with the generic-gate prohibition | `scripts/mcp_servers/mdq/mdq_service.py` | 5 | AC-4 | `tests/mcp_servers/mdq/test_mdq_incremental_refresh.py` | Confirmed by repository evidence |
| REQ-002 | Issue `Adversarial Verification` - defect: inconsistent percentage defaults and the EventBus absolute-unit convention | `tests/rag/test_config_resolution.py` | 5 | AC-2 | N/A: this row is the test itself | Confirmed by repository evidence |
| REQ-003 | Issue `Required Changes` (owner configuration, no shared capacity file) and `Constraints` (no numeric thresholds in ADR-008) | `tests/rag/test_config_resolution.py` | 5 | AC-2 | N/A: this row is the test itself | Confirmed by repository evidence |
| REQ-005 | Issue `Required Changes` (per-store behavior) and `Adversarial Verification` - conflict with the generic-gate prohibition | `tests/rag/ingestion/test_rag_ingester.py` | 5 | AC-4 | N/A: this row is the test itself | Confirmed by repository evidence |
| REQ-002 | Issue `Adversarial Verification` - defect: inconsistent percentage defaults and the EventBus absolute-unit convention | `tests/mcp_servers/mdq/test_mdq_config.py` | 5 | AC-2 | N/A: this row is the test itself | Confirmed by repository evidence |
| REQ-003 | Issue `Required Changes` (owner configuration, no shared capacity file) and `Constraints` (no numeric thresholds in ADR-008) | `tests/mcp_servers/mdq/test_mdq_config.py` | 5 | AC-2 | N/A: this row is the test itself | Confirmed by repository evidence |
| REQ-005 | Issue `Required Changes` (per-store behavior) and `Adversarial Verification` - conflict with the generic-gate prohibition | `tests/mcp_servers/mdq/test_mdq_incremental_refresh.py` | 5 | AC-4 | N/A: this row is the test itself | Confirmed by repository evidence |
| REQ-001 | Issue `Proposed Realization Approach` (shared leaf module) and `Adversarial Verification` (vocabulary conflict with EventBus) | `scripts/shared/mcp_dedup_metrics.py` | 6 | AC-4 | `tests/shared/test_mcp_dedup_metrics.py` | Derived from confirmed evidence |
| REQ-004 | Issue `Adversarial Verification` - partly refuted (dedup): recorded decisions D-5, D-6, U-1 | `scripts/shared/mcp_dedup_metrics.py` | 6 | AC-4 | `tests/shared/test_mcp_dedup_metrics.py` | Confirmed by repository evidence |
| REQ-004 | Issue `Adversarial Verification` - partly refuted (dedup): recorded decisions D-5, D-6, U-1 | `tests/shared/test_mcp_dedup_metrics.py` | 6 | AC-4 | `tests/mcp_servers/test_mcp_dispatch.py` | Confirmed by repository evidence |
| REQ-007 | Issue `Required Changes` (readiness) and `Acceptance Criteria` (no capacity-critical store reported as normal) | `scripts/shared/mcp_health_contract.py` | 6 | AC-3 | `tests/shared/test_mcp_health_contract.py` | Confirmed by repository evidence |
| REQ-007 | Issue `Required Changes` (readiness) and `Acceptance Criteria` (no capacity-critical store reported as normal) | `scripts/mcp_servers/health_response.py` | 6 | AC-3 | `tests/mcp_servers/test_mcp_dispatch.py` | Confirmed by repository evidence |
| REQ-007 | Issue `Required Changes` (readiness) and `Acceptance Criteria` (no capacity-critical store reported as normal) | `scripts/mcp_servers/mdq/health_check.py` | 6 | AC-3 | `tests/mcp_servers/mdq/test_mdq_health_posture.py` | Confirmed by repository evidence |
| REQ-007 | Issue `Required Changes` (readiness) and `Acceptance Criteria` (no capacity-critical store reported as normal) | `scripts/agent/services/mcp_health.py` | 6 | AC-3 | `tests/agent/test_mcp_health_posture.py` | Confirmed by repository evidence |
| REQ-007 | Issue `Required Changes` (readiness) and `Acceptance Criteria` (no capacity-critical store reported as normal) | `tests/shared/test_mcp_health_contract.py` | 6 | AC-3 | N/A: this row is the test itself | Confirmed by repository evidence |
| REQ-007 | Issue `Required Changes` (readiness) and `Acceptance Criteria` (no capacity-critical store reported as normal) | `tests/mcp_servers/test_health_response.py` | 6 | AC-3 | N/A: this row is the test itself | Confirmed by repository evidence |
| REQ-007 | Issue `Required Changes` (readiness) and `Acceptance Criteria` (no capacity-critical store reported as normal) | `tests/mcp_servers/mdq/test_mdq_health_posture.py` | 6 | AC-3 | N/A: this row is the test itself | Confirmed by repository evidence |
| REQ-007 | Issue `Required Changes` (readiness) and `Acceptance Criteria` (no capacity-critical store reported as normal) | `tests/agent/test_mcp_health_posture.py` | 6 | AC-3 | N/A: this row is the test itself | Confirmed by repository evidence |
| REQ-010 | Issue `Acceptance Criteria` and `Background` (ADR-008 INV-23 recorded as Not verified) | `tests/integration/test_capacity_policy_invariant.py` | 7 | AC-3 | N/A: this row is the test itself | Confirmed by repository evidence |
| REQ-010 | Issue `Acceptance Criteria` and `Background` (ADR-008 INV-23 recorded as Not verified) | `registry/manifests/invariant_coverage.yaml` | 7, 8 | AC-5 | `tests/tools/test_generate_reference_table.py` | Confirmed by repository evidence |
| REQ-001 | Issue `Proposed Realization Approach` (shared leaf module) and `Adversarial Verification` (vocabulary conflict with EventBus) | `docs/40_shared/shared_01_overview.md` | 8 | AC-3 | N/A: documentation row; validation item is the docs guard (`tools/run_validation_gates.py`) | Derived from confirmed evidence |
| REQ-006 | Issue `Adversarial Verification` - defect (blocking): verified backup age has no producer | `docs/41_db/db_08_active_databases.md` | 8 | AC-1, AC-5 | N/A: documentation row; validation item is the docs guard (`tools/run_validation_gates.py`) | Derived from confirmed evidence |
| REQ-011 | Issue `Documentation Impact` (no concrete threshold values in prose) | `docs/41_db/db_08_active_databases.md` | 8 | AC-1, AC-5 | N/A: documentation row; validation item is the docs guard (`tools/run_validation_gates.py`) | Explicit in issue |
| REQ-007 | Issue `Required Changes` (readiness) and `Acceptance Criteria` (no capacity-critical store reported as normal) | `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` | 8 | AC-3 | N/A: documentation row; validation item is the docs guard (`tools/run_validation_gates.py`) | Confirmed by repository evidence |
| REQ-007 | Issue `Required Changes` (readiness) and `Acceptance Criteria` (no capacity-critical store reported as normal) | `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md` | 8 | AC-1, AC-5 | N/A: documentation row; validation item is the docs guard (`tools/run_validation_gates.py`) | Confirmed by repository evidence |
| REQ-008 | Issue `Required Changes` (revalidation before critical returns to normal) | `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md` | 8 | AC-1, AC-5 | N/A: documentation row; validation item is the docs guard (`tools/run_validation_gates.py`) | Explicit in issue |
| REQ-011 | Issue `Documentation Impact` (no concrete threshold values in prose) | `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md` | 8 | AC-1, AC-5 | N/A: documentation row; validation item is the docs guard (`tools/run_validation_gates.py`) | Explicit in issue |
| REQ-003 | Issue `Required Changes` (owner configuration, no shared capacity file) and `Constraints` (no numeric thresholds in ADR-008) | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | 8 | AC-5 | N/A: documentation row; validation item is the docs guard (`tools/run_validation_gates.py`) | Confirmed by repository evidence |
| REQ-011 | Issue `Documentation Impact` (no concrete threshold values in prose) | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | 8 | AC-5 | N/A: documentation row; validation item is the docs guard (`tools/run_validation_gates.py`) | Explicit in issue |
| REQ-010 | Issue `Acceptance Criteria` and `Background` (ADR-008 INV-23 recorded as Not verified) | `docs/10_adr/adr_01_index.md` | 7 | AC-5 | N/A: documentation row; validation item is the docs guard (`tools/run_validation_gates.py`) | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261203-171742 -->
