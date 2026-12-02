# Implement capacity policies for the five non-EventBus SQLite stores

## Priority
High

## Summary
Define configuration-managed capacity defaults and implement store-specific metrics, warning and critical behavior, write admission, readiness, diagnostics, and recovery for `session.sqlite`, `workflow.sqlite`, `rag.sqlite`, `mcp_dedup.sqlite`, and `mdq.sqlite`.

## Background
Source: bundle item H-06. Verified against master on 2026-11-27:
- `Explicit in code`: all five store names appear in `scripts/` and `config/`; the listed files `scripts/db/config.py`, `scripts/db/helper.py`, `scripts/db/maintenance.py`, `scripts/db/rotation.py`, `scripts/shared/mcp_dedup_config.py`, `scripts/mcp_servers/mdq/`, `config/mdq_mcp_server.toml`, and `registry/manifests/config_ownership.yaml` exist.
- `Documentation only`: Known Issue `SHARED-006` and ADR-008 require a capacity policy for every store; ADR-008 keeps thresholds out of the ADR.
- `Needs confirmation`: the source states `mcp_dedup.sqlite` already has retry-class-specific fail-open and fail-closed behavior; verify in `scripts/shared/mcp_dedup_config.py` and the dedup server code before changing anything.
- Related archived issue: `issues/done/20261120-115844_mcpdl005_retention-capacity-monitoring.md` (check what it already delivered before planning).

## Problem
Capacity support is incomplete and inconsistent across the five stores, and one universal critical action would be unsafe because the stores have different ownership and failure contracts.

## Reason for Change
ADR-008 requires a policy for every store and `SHARED-006` is open. The work is independent of EventBus retention and the Episodic schema, so it can proceed in parallel.

## Implementation Intent
Keep numeric thresholds outside ADR-008. Put defaults in each owner process's typed configuration, expose one shared metric vocabulary, and enforce behavior suited to each store.

## Target Files or Areas
- `config/agent.toml`, `config/mdq_mcp_server.toml`, RAG owner-process configuration (`Unknown`), MCP dedup configurations (`Unknown`)
- `scripts/db/config.py`, `scripts/db/helper.py`, `scripts/db/maintenance.py`, `scripts/db/rotation.py`
- `scripts/shared/mcp_dedup_config.py`, `scripts/mcp_servers/mdq/`, Agent health and stats code (`Unknown`)
- `registry/manifests/config_ownership.yaml`, `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md`

## Required Changes
- Contract and configuration: define metrics for database size, WAL size, free disk, filesystem usage, growth rate, verified backup age, retention lag, and integrity state; add defaults outside ADR-008 (filesystem usage warning 70% and critical 85%; free disk warning below 20% and critical below 10%; WAL-to-DB ratio warning above 25% and critical above 50%; verified backup age warning above 24 hours and critical above 72 hours; retention lag warning above 2 cycles and critical above 5; integrity failure critical); assign each store to its existing owner configuration without a shared `capacity.toml`; define warning, critical, write-admission, readiness, and operator-recovery behavior per store; preserve the established retry-class behavior of `mcp_dedup.sqlite`; update `SHARED-006` with owners, specifications, and evidence.
- Per-store behavior: collect all metrics and read thresholds from the owning process; `session.sqlite` rejects new Session, Message, and Episodic writes at critical while keeping safe diagnostics; `workflow.sqlite` stops accepting new tasks and never reports success when state cannot be persisted; `rag.sqlite` stops ingestion and rebuild but allows safe reads from a consistent index; `mcp_dedup.sqlite` reports capacity state without overriding retryability; `mdq.sqlite` stops index refresh but allows safe reads; expose state in health, stats, logs, and metrics; require revalidation before critical returns to normal; document operator recovery for every store.

## Constraints
- Do not put numeric thresholds in ADR-008 or in design documents.
- Do not apply one universal critical action to all stores; do not bypass ADR-004 or dedup retryability contracts.
- Do not close `SHARED-006` through documentation alone.

## Acceptance Criteria
- Every store has an owning configuration and an operations specification.
- Thresholds can change without editing ADRs or source code.
- No capacity-critical store is reported as normal.
- Store-specific safety behavior is enforced and tested.
- `SHARED-006` can be removed with complete evidence.

## Testing Expectations
Configuration ownership and defaults; warning and critical thresholds for each metric; store-specific write admission; readiness and health classification; dedup retry-class non-regression; recovery and revalidation; integrity-failure and backup-age cases. Run `rules/toolchain.md`.

## Documentation Impact
Per-store capacity policy, readiness classification, and operator recovery in the operations documents and the configuration-ownership manifest; no concrete threshold values in prose. Handled in issues/20261127-085937_amem009_docs-manifests-sync.md.

## Out of Scope
- EventBus capacity and retention (issues/20261127-085932_amem004_eventbus-retention-registry.md) and Episodic retention (issues/20261127-085933_amem005_episodic-retention-policy.md).

## Dependencies
- N/A: none blocking. Blocks issues/20261127-085937_amem009_docs-manifests-sync.md.
- Check issues/done/20261120-115844_mcpdl005_retention-capacity-monitoring.md for overlap before planning.

## Unresolved Questions
- `不明`: the RAG owner-process configuration file and the Agent health and stats modules (not located in this verification).
- `不明`: maintainer confirmation of the default thresholds.
- `不明`: whether the dedup retry-class behavior described by the source matches current code.

## AI Implementation Instruction
Keep each store's behavior within its own contract; do not add a generic capacity gate. Stop and report if a store's owner configuration cannot be identified; never create a shared capacity file.

## Adversarial Verification (2026-12-02)
- Confirmed: the listed files exist; `SHARED-006` is open in `governance_03` (Medium) with "only WAL checkpoint counts exist".
- Partly refuted (dedup): the ledger statement is stale for `mcp_dedup.sqlite`. `issues/done/20261120-115844_mcpdl005_retention-capacity-monitoring.md` delivered `scripts/shared/mcp_dedup_metrics.py` (read-only capacity metrics: rows, growth per hour, WAL size) and the optional `[dedup]` keys `max_dedup_rows`, `max_dedup_growth_per_hour`, `max_dedup_wal_mb` (`mcp_dedup_config.py` 54-58, 78-80). Those keys intentionally have no default (U-1: operator-supplied values), and the module states that its computed status is "reported only and never gates store or dispatcher behaviour (owner decision D-6)", with `WARNING_FRACTION = 0.8`. The issue's proposed dedup defaults (percentages) and "write admission" for dedup collide with two recorded owner decisions (D-6, U-1); they cannot be applied without a new owner decision. The "retry-class fail-open/fail-closed" claim is accurate in spirit: `scripts/mcp_servers/dedup_gate.py` fails closed for non-retryable tools with `dedup_store_error` and the dispatcher passes an already-resolved `retryable` flag.
- Resolved (was 不明): owner configurations. `session.sqlite` and `workflow.sqlite`: `config/agent.toml` (`session_db_path`, `workflow_db_path` read by `scripts/db/config.py`). `rag.sqlite`: there is no single owner file: `rag_db_path` appears in `config/agent.toml`, `rag_pipeline_mcp_server.toml`, `ingester.toml`, and `crawler.toml`, which `db_08_active_databases.md` says must refer to the same database. `mcp_dedup.sqlite`: the `[dedup]` table in each of ten `config/*_mcp_server.toml`, which must be identical (the store identity fingerprint refuses a drifted reopen). `mdq.sqlite`: `config/mdq_mcp_server.toml`. Agent health and stats code: `scripts/agent/services/mcp_health.py`, `db_maintenance_service.py`, `wal_checkpoint_manager.py`, `commands/cmd_session.py`, `services/models.py`.
- Defect: "assign each store to its existing owner configuration without a shared `capacity.toml`" is unsatisfiable for `rag.sqlite` (four processes share it) and heavy for dedup (ten identical copies). The plan must pick one capacity owner per store by decision: for RAG, the process that performs writes (ingester and crawler) versus the one that reads (the MCP server) differ in what admission can stop.
- Defect: the proposed defaults are internally inconsistent. Filesystem usage critical at 85% means free space of 15%, which is already worse than "free disk warning below 20%" (usage above 80%) and better than "free disk critical below 10%": the two metrics describe one quantity with interleaved severities. Pick one of usage percentage or free percentage (or free bytes) per store.
- Defect (blocking): "verified backup age critical above 72 hours" would make every store permanently critical, because `db_08_active_databases.md` states that no backup schedule is defined by the code in this repository, and no verified-backup record exists. With the acceptance rule "no capacity-critical store is reported as normal" and critical write admission (Session writes rejected, workflow stops accepting tasks), this default would stop the Agent on the first run. Backup age must be report-only until a verified-backup producer exists, or excluded from write admission.
- Defect: vocabulary conflict with EventBus. `config/eventbus.toml` and `eventbus/config.py` already use absolute units (`retention_db_size_*_mb`, `retention_wal_size_*_mb`, `retention_free_disk_*_mb`, `retention_purge_lag_*_seconds`), while this issue uses ratios and percentages. The "one shared metric vocabulary" must name the metrics once (`db_size`, `wal_size`, `free_disk`, `fs_usage`, ...) and allow both units, or the EventBus signals diverge.
- Conflict with the generic-gate prohibition: `scripts/db/write_gate.py` is a process-wide write gate (`open`, `closing`, `closed`) consulted by `SQLiteHelper`; it is the only place covering every write, but the issue forbids a generic capacity gate. Use per-store admission at the owning write path instead (Session: `session_persister.py` and the memory write paths; workflow: task creation in the workflow engine and state store; RAG: ingester and rebuild entry points; mdq: indexer refresh), and do not reuse the shutdown gate.
- New overlap: the seven-store work (`issues/20261201-182226_auditsql001...` to `182231`) adds `audit.sqlite`, whose issue `auditsql005` builds its own capacity monitor. ADR-008 DD-26 says all stores need a policy. Reuse one metric-vocabulary module for both; this issue's title ("five non-EventBus stores") will undercount.
- Not confirmed: whether `rotation.py` or `maintenance.py` already compute DB size (only WAL checkpoint counts were found: `wal_checkpoint_manager.py`).

## Proposed Realization Approach
- Shared leaf module `scripts/shared/capacity_metrics.py` (no store imports): `CapacityMetric` enum, `CapacityLevel` (`ok`, `warning`, `critical`), a pure function `classify(value, warning, critical, direction)`, and a collector that reads DB file size, `-wal` file size, `shutil.disk_usage` of the DB directory, and growth from two samples; each store passes its own thresholds, so no file or gate is shared. Dedup keeps its own report-only module and only gains an adapter to the shared enum.
- Configuration: a typed `CapacityThresholds` dataclass with optional fields (no default means metric reported, no level assigned) in each owner config: `[capacity]` table in `agent.toml` for session and workflow, in `rag_pipeline_mcp_server.toml` (writer processes `ingester.toml` and `crawler.toml` read the same keys for RAG; decide the single owner file and add a drift check like the dedup fingerprint), in `mdq_mcp_server.toml`, and the existing `[dedup]` keys. Register every key in `registry/manifests/config_ownership.yaml`. Defaults ship in code only for metrics with an unambiguous meaning (fs usage, WAL ratio, free disk after the consistency decision above), after the maintainer confirms the numbers.
- Admission per store, each a small function near the owning write path that consults the cached level: Session rejects new Session, Message, and Episodic writes at critical but keeps `session_diagnostics` writes (the existing safe diagnostic path); workflow refuses new task creation and returns a failed result instead of success; RAG ingestion and rebuild refuse at critical while read tools stay available; mdq refuses index refresh; dedup reports only. The level is recomputed on a timer, not per write, and a return from critical to normal requires two consecutive normal samples plus an integrity check (revalidation).
- Exposure: add the level and the metrics to the existing health `details` and `/stats`-style output (`mcp_health.py`, `cmd_session.py`), with capacity-critical mapping to not-ready for the owning process only.
- Backup age and retention lag: report-only until a producer exists; record that in the operations specification (`agent_10_05_operations-and-observability-monitoring.md`) as a policy, not a threshold value.
- Tests per Testing Expectations plus: a test that no store reports `ok` at critical; dedup retryability non-regression (existing `dedup_gate` tests); a drift test for the RAG owner key.
- Order: (1) owner decisions on RAG owner, defaults, and backup-age semantics; (2) shared module; (3) session and workflow; (4) RAG and mdq; (5) dedup adapter; (6) documentation and ledger evidence.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261127-085934
- **Related target files**: `config/agent.toml`, `config/mdq_mcp_server.toml`, `scripts/db/config.py`, `scripts/db/helper.py`, `scripts/db/maintenance.py`, `scripts/db/rotation.py`, `scripts/shared/mcp_dedup_config.py`, `scripts/mcp_servers/mdq/`, `registry/manifests/config_ownership.yaml`
