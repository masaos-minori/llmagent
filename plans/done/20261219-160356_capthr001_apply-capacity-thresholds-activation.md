# Plan: Apply the approved capacity thresholds and activate the store capacity guards

## Goal
- Write the four owner-approved interim capacity threshold pairs into the five capacity configuration files and wire a real capacity collector and revalidation tracker into the Agent, RAG ingester, and MDQ server processes, so the ADR-008 write-admission and readiness guards operate for `session.sqlite`, `workflow.sqlite`, `rag.sqlite`, and `mdq.sqlite`, then remove the SHARED-006 and NC-006 to NC-010 register entries.

## Priority
High

## Scope
- **In-Scope**: write the interim pairs (db size 200/500 MB, WAL 50/150 MB, free disk 20000/5000 MB, growth rate 100/300 MB per hour) into all five capacity config files and remove their inline Needs-confirmation markers; per-process capacity assembly (collector + tracker) for the Agent (`session`, `workflow`), the RAG ingester (`rag`), and the MDQ server (`mdq`); wiring the tracker to each store's existing write gates; startup freshness-gated sampling and a capacity level report in the Agent startup report and the MDQ `/health` body; inversion of the ingestrev006 dormant-contract test; per-store wiring tests and an entry-point case in `tests/integration/test_capacity_policy_invariant.py`; replacement of the dormancy statements in the two affected docs; removal of SHARED-006 and NC-006 to NC-010 from the governance register and update of the ADR-008 Known Issue line that names SHARED-006.
- **Out-of-Scope**: EventBus and audit-store thresholds, samplers, and trackers (configured and live today); the `[dedup]` threshold keys in the MCP server configurations; any change to `scripts/shared/capacity_metrics.py` vocabulary, `CapacityLevel`, or classification semantics; the `embed_workers` value (separate embedw001 issue); `backup_age` and `retention_lag` keys (they stay unconfigured); ingestrev006 Plan step 4 (its own session closes that row).
- **Dependencies**: the ingestrev006 plan's dormant-contract statements and pinned test are the revision target of this Plan (its pending step 4 hand-off row belongs to its own session and this Plan must not close it). The embedw001 issue edits `config/ingester.toml` too (its `[embedding]` keys); the two edits are sequential and semantically independent, and this Plan writes only the capacity block.
  - **Depends on**: plans/done/20261217-180311_ingestrev006_capacity-guard-inactive-production.md | phase 4 | the pinned dormant-contract test and docstring statements this Plan revises (REQ-009, REQ-010) were pinned there; its Pending step 4 is a verification hand-off that does not gate this Plan (UNK-04).

## Background
- ADR-008 (`docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`) requires per-store configured thresholds with warning and critical levels, write admission, and readiness reporting. The vocabulary, config resolution, write gates, and health reporting exist since the amem006 plan (`plans/done/20261203-155954_amem006_sqlite-capacity-policies.md`).
- Verified at HEAD `23e9375d5` (Step 2): the five config files carry the capacity keys only as comments with inline "No value is written ... SHARED-006" markers; `scripts/db/config.py` `CapacityThresholds` defaults every field to `None`; `db.maintenance.CapacityCollector` is constructed only in tests in production code paths; `scripts/rag/ingestion/ingester.py` `main()` passes no tracker and `tests/rag/ingestion/test_ingester_entry_capacity.py` pins that shape; `scripts/mcp_servers/mdq/health_check.py` `check_health` states "nothing in the plan wires one"; the Agent builds `AgentConfig.capacity` (`scripts/agent/config_builders.py`, `scripts/agent/config_section_builders.py` `_build_capacity_config`) but no production consumer reads it. The only production tracker today is the audit writer's (`scripts/audit_store/writer_server.py`), which is out of scope.
- Production measurement 2026-12-19 (Operationally observed, from the Issue): `mdq.sqlite` 11.2 MB (2403 chunks, 172 documents); `rag`, `session`, `workflow`, `eventbus` stores 53-127 KB each; 331 GB of 464 GB free.

## Problem
ADR-008 and the config comments describe an operational guarantee — a write refused at critical capacity, with reported levels — that no deployed run can reach for the four production stores: no threshold is configured and no process measures or records a level. An operator who assumes the protection is active can run a full-corpus ingest on the shared host with no capacity guard. Step 2 additionally disconfirmed one docs claim: `docs/41_db/db_08_active_databases.md` states that the Agent readiness path (`scripts/agent/http_lifecycle_health_checker.py`) reports capacity levels for `session.sqlite`; that module is the launched-MCP-server startup poll and contains no capacity code, so the docs overstate the current behavior.

## Reason for Change
The owner confirmed the direction and the interim numeric pairs on 2026-12-19; SHARED-006 and NC-006 to NC-010 stay open until the values are written. A corpus ingest far larger than the current 2403 chunks is the next expected workload and the first event that could drive a store toward a capacity condition.

## Implementation Intent
Two coupled phases, values first, then activation. Values: write the approved pairs into the capacity blocks of the five files and drop the inline markers; owner-copy equality is validated by `scripts/shared/config_validator.py` and the RAG config test. Activation: at each owning process's startup, construct the DB-layer capacity measurement from that process's typed configuration and pass its tracker to the store's existing optional-`capacity` write gates; sampling is startup plus freshness-gated re-measurement (Decision D1), not a per-write measurement. Revise every dormant-contract statement together with the wiring and invert the pinned test rather than delete it. The capacity vocabulary stays unchanged.

## Requirements
- `REQ-001`: Write the four interim pairs as eight top-level capacity keys into `config/agent.toml` (owner of `session` and `workflow`) and remove the inline Needs-confirmation marker from its capacity block.
- `REQ-002`: Write the same eight keys into `config/ingester.toml` (RAG owner) and remove its inline marker.
- `REQ-003`: Set the copies in `config/crawler.toml` and `config/rag_pipeline_mcp_server.toml` to the same values as the RAG owner and remove their inline markers.
- `REQ-004`: Write the same eight keys into `config/mdq_mcp_server.toml` (mdq owner) above the `[dedup]` and `[control]` tables and remove its inline marker.
- `REQ-005`: Update the config tests to the shipped values: the capacity class in `tests/rag/test_config_resolution.py` exercises owner-copy equality through the shipped files; `tests/mcp_servers/mdq/test_mdq_config.py` and `tests/agent/test_config_effective_snapshot.py` expect the configured values instead of the unconfigured state.
- `REQ-006`: The Agent process constructs one capacity collector and tracker for exactly the stores it owns (`session`, `workflow`) from `AgentConfig.capacity` and `DbConfig`, measuring only those two stores.
- `REQ-007`: The Agent passes that tracker to its existing write gates: `SessionPersister` (session persist path), `write_ops.save_event` (memory path), and `task_ops.create_task` (workflow path); sampling runs at startup and re-measures only when the last sample is older than a bounded freshness window.
- `REQ-008`: The Agent startup report names the recorded capacity level for `session` and `workflow` after startup sampling.
- `REQ-009`: The ingester `main()` constructs the collector and tracker from `config/ingester.toml` (`rag_db_path` plus the resolved capacity block) and passes the tracker to `ingest_all`, which forwards it to `ingest_url_group`; the dormancy docstrings are updated with the wiring.
- `REQ-010`: `tests/rag/ingestion/test_ingester_entry_capacity.py` is inverted to pin the activated shape (a tracker is supplied and forwarded), not deleted.
- `REQ-011`: The MDQ server constructs a sampler and tracker for `mdq.sqlite` from `StartupConfig` at startup and passes the tracker to `index_paths`, `refresh_index`, and `check_health`; sampling runs at startup and freshness-gated before a guarded write entry and a health read; the dormancy statements in `check_health` and `_corpus_capability` docstrings are updated.
- `REQ-012`: For each of the four stores, a test shows the owning process passes its tracker to the write gates: a configured critical level refuses the write and an ok level admits it; `tests/integration/test_capacity_policy_invariant.py` gains the entry-point case.
- `REQ-013`: `docs/41_db/db_08_active_databases.md` and `docs/21_rag/rag_05_01-configuration-reference.md` replace the dormancy statements with the activated behavior, the interim status of the values, and the revision trigger (measured corpus growth); the db_08 Agent-readiness capacity claim is corrected to what the code actually does after this Plan.
- `REQ-014`: Remove the SHARED-006 entry and the NC-006 to NC-010 entries from the governance register outright (resolved entries are removed, not closed out), and update the ADR-008 Known Issue line that names SHARED-006 so no dangling reference remains.

## Implementation Target Files
**Freeze status**: Frozen
Amended 2026-12-19 (fallout): added docs/10_adr/adr_01_index.md — The INV-23 line states the numeric thresholds are unconfirmed and names SHARED-006; after the REQ-014 register removal this docs/ citation has no canonical entry and check_known_deviation_sync failure mode 4 reports it as an ERROR

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `config/agent.toml` | Modify: write the eight capacity keys with the interim pairs under the capacity comment block; delete the three marker lines | Capacity block exists as comments only with the SHARED-006 marker (`# No value is written: the numeric defaults are unapproved`, `config/agent.toml:37-38`; key list at lines 45-62, checked in Step 2) | REQ-001 / AC-1 | `config/agent.toml`, `scripts/agent/config_section_builders.py` (`_build_capacity_config`, line 443) | `tests/agent/test_config_effective_snapshot.py` | Verified |
| `config/ingester.toml` | Modify: write the eight capacity keys with the interim pairs; delete the marker comment | RAG owner file carries comments only (`config/ingester.toml:18`, checked in Step 2) | REQ-002 / AC-1 | `config/ingester.toml`, `scripts/rag/config_resolution.py` (`resolve_capacity_values`, line 155) | `tests/rag/test_config_resolution.py` | Verified |
| `config/crawler.toml` | Modify: set the copy values equal to the owner; delete the marker comment | Copy must equal the owner (`config/crawler.toml:15`, checked in Step 2) | REQ-003 / AC-1 | `config/crawler.toml`, `scripts/shared/config_validator.py` (`_check_capacity_keys`, owner-value rule at line 266) | `tests/rag/test_config_resolution.py` | Verified |
| `config/rag_pipeline_mcp_server.toml` | Modify: set the copy values equal to the owner; delete the marker comment | Copy must equal the owner (`config/rag_pipeline_mcp_server.toml:21`, checked in Step 2) | REQ-003 / AC-1 | `config/rag_pipeline_mcp_server.toml`, `scripts/shared/config_validator.py` | `tests/rag/test_config_resolution.py` | Verified |
| `config/mdq_mcp_server.toml` | Modify: write the eight capacity keys above the `[dedup]` and `[control]` tables; delete the marker comment | mdq owner file carries comments only (`config/mdq_mcp_server.toml:24-27`, top-level-before-tables note at line 29, checked in Step 2) | REQ-004 / AC-1 | `config/mdq_mcp_server.toml`, `scripts/mcp_servers/mdq/mdq_models.py` (capacity fields at lines 196-203) | `tests/mcp_servers/mdq/test_mdq_config.py` | Verified |
| `tests/rag/test_config_resolution.py` | Modify: capacity class reads shipped values and proves owner-copy equality through the shipped files | Class docstring states the numeric half is exercised through synthetic mappings while UNK-01 is open (lines 10-13, 459, 487, checked in Step 2) | REQ-005 / AC-1 | `tests/rag/test_config_resolution.py` (`TestCapacityKeysAcrossTheRagConfigurationFiles`, line 438) | itself | Verified |
| `tests/mcp_servers/mdq/test_mdq_config.py` | Modify: expect the shipped capacity values in the startup config | Optional-key tests assume the unconfigured shipped state today (lines 162-181, checked in Step 2) | REQ-005 / AC-1 | `tests/mcp_servers/mdq/test_mdq_config.py`, `scripts/mcp_servers/mdq/startup_config.py` (`StartupConfig.values`, line 59) | itself | Verified |
| `tests/agent/test_config_effective_snapshot.py` | Modify: expect the twelve capacity fields with the configured values | Snapshot docstring states the twelve capacity fields are absent because no threshold is approved (lines 7-26, checked in Step 2) | REQ-005 / AC-1 | `tests/agent/test_config_effective_snapshot.py` | itself | Verified |
| `scripts/agent/capacity_monitor.py` | Create: Agent-side capacity monitor owning the collector, tracker, ownership filter (`session`, `workflow` only), freshness-gated `refresh`, and level report text | No production consumer reads `AgentConfig.capacity` (Step 2: no read sites of `cfg.capacity` under `scripts/agent/`); `CapacityCollector` is constructed only in tests (checked in Step 2) | REQ-006, REQ-007, REQ-008 / AC-2 | `scripts/db/maintenance.py` (`CapacityCollector` line 692, `measure_store` line 718), `scripts/db/config.py` (`CAPACITY_STORE_PATH_KEYS` line 170) | `tests/agent/test_capacity_monitor.py` | Verified |
| `scripts/agent/context.py` | Modify: construct the monitor once from `AgentConfig.capacity` and `DbConfig` and expose the tracker on the context | `AgentContext` owns `cfg` and `db`; the gates receive `capacity` per call and need one shared tracker (checked in Step 2) | REQ-006, REQ-007 | `scripts/agent/context.py`, `scripts/agent/config_builders.py` (`capacity=capacity`, line 220) | `tests/agent/test_capacity_monitor.py` | Verified |
| `scripts/agent/repl.py` | Modify: pass the context tracker to `SessionPersister` and refresh freshness at the persist entry | `SessionPersister.__init__` takes `capacity` (line 155); `repl.py:97` constructs it without one (checked in Step 2) | REQ-007 / AC-2 | `scripts/agent/repl.py`, `scripts/agent/session_persister.py` (`_capacity_refuses_write`, line 168) | `tests/agent/test_capacity_monitor.py` | Verified |
| `scripts/agent/services/session_transition.py` | Modify: pass the context tracker to the `SessionPersister` it constructs | `session_transition.py:93` constructs `SessionPersister` with no capacity (checked in Step 2) | REQ-007 / AC-2 | `scripts/agent/services/session_transition.py`, `scripts/agent/session_persister.py` | `tests/agent/services/test_session_transition.py` | Verified |
| `scripts/agent/memory/ingestion.py` | Modify: accept an optional tracker and pass it to `save_event` | `save_event` takes `capacity` (line 118); `ingestion.py:139` calls it without one (checked in Step 2) | REQ-007 / AC-2 | `scripts/agent/memory/ingestion.py`, `scripts/agent/memory/write_ops.py` (`_refuse_if_critical`, `MEMORY_STORE_KEY = "session"`, line 26) | `tests/agent/memory/test_memory_layer.py` | Verified |
| `scripts/agent/factory.py` | Modify: pass the context tracker when constructing `MemoryIngestionService` | `factory.py:248` constructs the service; it must receive the tracker to reach `save_event` (checked in Step 2) | REQ-007 / AC-2 | `scripts/agent/factory.py`, `scripts/agent/memory/ingestion.py` (`__init__`, line 55) | `tests/agent/test_capacity_monitor.py` | Verified |
| `scripts/agent/workflow/state_store.py` | Modify: accept an optional tracker on `StateStore` and forward it to `task_ops.create_task` | `task_ops.create_task` takes `capacity` (line 51); `StateStore.create_task` (line 90) forwards none (checked in Step 2) | REQ-007 / AC-2 | `scripts/agent/workflow/state_store.py`, `scripts/agent/workflow/task_ops.py` (`_refuse_if_critical`, line 23) | `tests/agent/workflow/test_workflow_engine.py` | Verified |
| `scripts/agent/workflow_engine_adapter.py` | Modify: pass the context tracker when constructing `StateStore` | Adapter constructs `StateStore(db_config=self._ctx.cfg.db)` (line 270) and calls `store.create_task` (line 276) (checked in Step 2) | REQ-007 / AC-2 | `scripts/agent/workflow_engine_adapter.py`, `scripts/agent/workflow/state_store.py` | `tests/agent/workflow/test_workflow_engine.py` | Verified |
| `scripts/agent/startup_reporter.py` | Modify: add the recorded `session`/`workflow` capacity levels to the startup readiness display | Startup report composes readiness lines (`_count_by_status`, line 30); no capacity report path exists in the Agent today (checked in Step 2) | REQ-008 / AC-3 | `scripts/agent/startup_reporter.py`, `scripts/agent/startup.py` | `tests/agent/test_capacity_monitor.py` | Verified |
| `tests/agent/test_capacity_monitor.py` | Create: monitor unit tests plus wiring tests proving the tracker reaches the session, memory, and workflow gates (critical refuses, ok admits) | AC-2 requires a per-store test that the owning process passes its tracker to the write gates (checked in Step 2) | REQ-012 / AC-2 | `scripts/agent/capacity_monitor.py`, `tests/integration/test_capacity_policy_invariant.py` | itself | Verified |
| `scripts/rag/ingestion/ingester.py` | Modify: `main()` builds the collector and tracker from the resolved config and passes it to `ingest_all`; update the dormancy docstrings (`_capacity_refuses_write`, `ingest_all`) | Docstrings state the deployed entry point supplies no tracker (lines 212-224, 253-259, checked in Step 2); `main()` (line 640) constructs no collector | REQ-009 / AC-2 | `scripts/rag/ingestion/ingester.py`, `scripts/rag/config_resolution.py` (`resolve_capacity_values`, line 155) | `tests/rag/ingestion/test_ingester_entry_capacity.py`, `tests/rag/ingestion/test_ingestion_summary.py` | Verified |
| `tests/rag/ingestion/test_ingester_entry_capacity.py` | Modify: invert both tests to pin the activated shape (a tracker is supplied to `ingest_all` and forwarded to `ingest_url_group`) | Test pins `main()` passing no tracker (lines 30-46) and `_process_url_groups` forwarding none (lines 49-80); the Issue requires inversion, not deletion (checked in Step 2) | REQ-010 / AC-2 | `tests/rag/ingestion/test_ingester_entry_capacity.py` | itself | Verified |
| `tests/rag/ingestion/test_ingestion_summary.py` | Modify: update the `main()` stand-in pattern for the new collector construction | `_main_exit_code` stand-in runs `main()` which gains the collector construction (docstring lines 8-11, checked in Step 2) | REQ-009 / AC-2 | `tests/rag/ingestion/test_ingestion_summary.py`, `scripts/rag/ingestion/ingester.py` (`main`, line 640) | itself | Verified |
| `scripts/mcp_servers/mdq/mdq_capacity.py` | Create: mdq-side sampler owning the tracker, `mdq.sqlite` measurement through the shared DB-layer vocabulary, and freshness-gated `refresh` | CapacityCollector skips `mdq` in `collect()` (`CAPACITY_STORE_PATH_KEYS` maps it only to a `db_path` field, `scripts/db/config.py:175`); nothing in the mdq process measures the store today (`scripts/mcp_servers/mdq/health_check.py:410`, checked in Step 2) | REQ-011 / AC-2 | `scripts/db/maintenance.py` (`StoreMeasurement` line 641, `measure_store` line 718), `scripts/mcp_servers/mdq/startup_config.py` (`StartupConfig`, line 48) | `tests/mcp_servers/mdq/test_mdq_capacity_wiring.py` | Verified |
| `scripts/mcp_servers/mdq/mdq_server.py` | Modify: construct the sampler at startup and pass the tracker to `_service.index_paths`, `_service.refresh_index`, and `check_health` | Tool handlers call `index_paths(req)` (line 282) and `refresh_index(req)` (line 290) and `check_health(_cfg, ...)` (line 532) with no capacity (checked in Step 2) | REQ-011 / AC-2, AC-3 | `scripts/mcp_servers/mdq/mdq_server.py`, `scripts/mcp_servers/mdq/mdq_service.py` (`_capacity_refuses_write`, line 158) | `tests/mcp_servers/mdq/test_mdq_capacity_wiring.py` | Verified |
| `scripts/mcp_servers/mdq/health_check.py` | Modify: update the `_corpus_capability` and `check_health` docstrings that state no tracker is wired | Docstrings state "no plan row constructs one" / "nothing in the plan wires one" (lines 108-111, 410, checked in Step 2); the mapping itself already exists | REQ-011 / AC-3 | `scripts/mcp_servers/mdq/health_check.py` | `tests/mcp_servers/mdq/test_mdq_health_posture.py` | Verified |
| `tests/mcp_servers/mdq/test_mdq_capacity_wiring.py` | Create: server wiring tests (tracker reaches `index_paths`/`refresh_index`, critical refuses a write and admits a `dry_run`, health body reports the level) | AC-2 requires the per-store proof for `mdq`; existing tests supply synthetic trackers only (checked in Step 2) | REQ-012 / AC-2 | `scripts/mcp_servers/mdq/mdq_server.py`, `scripts/mcp_servers/mdq/health_check.py` (`_corpus_capability`, line 95) | itself | Verified |
| `tests/integration/test_capacity_policy_invariant.py` | Modify: add the entry-point case for the wired owning processes | File already builds a synthetic `CapacityCollector` (line 117, 280) but no process entry-point case (checked in Step 2) | REQ-012 / AC-2 | `tests/integration/test_capacity_policy_invariant.py` | itself | Verified |
| `docs/41_db/db_08_active_databases.md` | Modify: replace the RAG dormancy statement with activated behavior plus interim status and revision trigger; correct the session `Capacity behavior` readiness claim | Capacity behavior bullets for `rag.sqlite` (line 47) and `session.sqlite` readiness claim (lines 57-58) as verified in Step 2 | REQ-013 / AC-3 | `docs/41_db/db_08_active_databases.md` | N/A: docs gate via `tools/check_docs_consistency.py` | Verified |
| `docs/21_rag/rag_05_01-configuration-reference.md` | Modify: replace the ingester capacity dormancy paragraph with activated behavior, interim status, and revision trigger | "The capacity keys this file declares are read by no code path ... today" (line 56, checked in Step 2) | REQ-013 / AC-3 | `docs/21_rag/rag_05_01-configuration-reference.md` | N/A: docs gate via `tools/check_docs_consistency.py` | Verified |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify: remove the SHARED-006 entry (lines 214-231) and the NC-006 to NC-010 entries (lines 290-370 range) outright | Register entries exist as verified in Step 2; resolved entries are removed per that file's policy | REQ-014 / AC-4 | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | N/A: `tools/check_workitem_structure.py` (kind governance) | Verified |
| `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | Modify: update the Known Issue line that names SHARED-006 to record its resolution | ADR line "Known Issue: SHARED-006 — the capacity policy is implemented for the five non-EventBus stores" (line 379, checked in Step 2) would dangle after the register removal | REQ-014 / AC-4 | `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | N/A: docs gate via `tools/check_docs_consistency.py` | Verified |
| `docs/10_adr/adr_01_index.md` | Modify: update the ADR-008 INV-23 verification status line that cites SHARED-006 so no dangling register citation remains after the entry removal | The INV-23 line states the numeric thresholds are unconfirmed and names SHARED-006; after the REQ-014 register removal this docs/ citation has no canonical entry and check_known_deviation_sync failure mode 4 reports it as an ERROR | REQ-014 / AC-4 | docs/10_adr/adr_01_index.md:232 (INV-23 row: the numeric thresholds are unconfirmed, SHARED-006), checked in this cycle | N/A: docs gate via tools/check_known_deviation_sync.py | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/capacity_metrics.py` | Vocabulary, `RevalidationTracker.record`/`level` semantics (levels persist until re-measured; unrecorded store reports `None`); MUST NOT be modified | REQ-006, REQ-009, REQ-011 |
| `scripts/db/maintenance.py` | `CapacityCollector.measure_store` and `StoreMeasurement.worst_level` are the measurement vocabulary reused by all three processes; used, not edited | REQ-006, REQ-009, REQ-011 |
| `scripts/db/config.py` | `CapacityThresholds` field names and `build_capacity_thresholds()`; `CAPACITY_STORE_PATH_KEYS` shows why a process must filter measured stores | REQ-001 to REQ-004, REQ-006 |
| `scripts/shared/config_validator.py` | `RagConfigValidator._check_capacity_keys` owner-copy equality rule that AC-1 relies on | REQ-003, AC-1 |
| `scripts/agent/services/config_field_registry.py` | The `/reload` contract: twelve capacity keys already registered in the `capacity` section (lines 404-473); unchanged | REQ-001, Constraints |
| `scripts/agent/production_config_validator.py` | States the capacity keys are one key per threshold for reload (lines 206-208); unchanged | REQ-001 |
| `scripts/mcp_servers/mdq/mdq_models.py` | MdqConfig capacity fields and pair-direction check already exist (lines 159-212); unchanged | REQ-004, REQ-011 |
| `scripts/rag/config_resolution.py` | `resolve_capacity_values()` returns the capacity block the ingester main wiring feeds to `build_capacity_thresholds()`; unchanged | REQ-009 |
| `scripts/audit_store/writer_server.py` | Sampling-cadence precedent (periodic `_sampling_task` at `sampling_interval_seconds`), evaluated and rejected for the Agent (Decision D1) | REQ-007 |
| `tests/agent/services/test_config_reload_parity.py` | Contains capacity-key reload assertions; must be re-run after the values land and stays unchanged unless the run fails | REQ-005 |
| `tools/check_config_comment_length.py` | Bounds the capacity comment blocks that the config rows rewrite | REQ-001 to REQ-004 |
| `tests/rag/ingestion/test_ingester.py` | Provides `_make_db`/`_make_ingester` helpers imported by the inverted contract test | REQ-010 |
| `scripts/agent/session_persister.py` | Gate owner for the session store; takes `capacity` at construction (line 155); unchanged | REQ-007 |
| `scripts/agent/memory/write_ops.py` | Gate owner for the memory path (`save_event`, line 111); unchanged | REQ-007 |
| `scripts/agent/workflow/task_ops.py` | Gate owner for the workflow store (`create_task`, line 44); unchanged | REQ-007 |
| `scripts/mcp_servers/mdq/startup_config.py` | `StartupConfig.values`/`db_path` supply the mdq sampler's threshold mapping and store path; unchanged | REQ-011 |

## Acceptance Criteria
- AC-1: All four pairs are configured in each of the five files (`REQ-001` to `REQ-004`), and the config validation plus `tests/rag/test_config_resolution.py` prove the RAG owner-copy equality (`REQ-005`).
- AC-2: For each of the four stores, a test shows the owning process passes its tracker to the write gates: a configured critical level refuses the write and an ok level admits it (`REQ-006`, `REQ-007`, `REQ-009`, `REQ-010`, `REQ-011`, `REQ-012`).
- AC-3: At least one owning process's health or readiness body reports a capacity level for its store after the wiring, verified on the live service (MDQ `/health`, `REQ-011`, and the Agent startup report `REQ-008`).
- AC-4: The SHARED-006 entry and NC-006 to NC-010 no longer exist in `docs/00_governance/governance_03_issue-and-uncertainty-management.md`, and no Needs-confirmation marker remains in the five config files (`REQ-014`).
- AC-5: The validation gates and the full test suite pass (all Requirements; see Validation plan).

## Tests
- Config value tests updated to the shipped values and shipped-file owner-copy equality: `tests/rag/test_config_resolution.py`, `tests/mcp_servers/mdq/test_mdq_config.py`, `tests/agent/test_config_effective_snapshot.py` (REQ-005, AC-1).
- Agent monitor and wiring tests proving the tracker reaches the session persist, memory save, and workflow create gates, critical refuses and ok admits: `tests/agent/test_capacity_monitor.py` (REQ-006, REQ-007, REQ-012, AC-2).
- Inverted entry-point contract test for the ingester: `tests/rag/ingestion/test_ingester_entry_capacity.py`; `main()` stand-in update in `tests/rag/ingestion/test_ingestion_summary.py` (REQ-009, REQ-010, AC-2).
- MDQ wiring tests: tracker reaches `index_paths`/`refresh_index`, critical refuses a write while a `dry_run` stays available (AC-4 of the mdq contract), health body reports the level: `tests/mcp_servers/mdq/test_mdq_capacity_wiring.py` (REQ-011, REQ-012, AC-2, AC-3).
- Entry-point integration case extending `tests/integration/test_capacity_policy_invariant.py` (REQ-012).
- Targeted pytest runs per phase, then the full suite, then lint and type gates (AC-5).

## Documentation Impact
- Required. Driven by REQ-013 and REQ-014. Named via `docs/00_index.md` task mapping: `docs/41_db/db_08_active_databases.md` (store capacity behavior, including the corrected Agent-readiness claim), `docs/21_rag/rag_05_01-configuration-reference.md` (ingester capacity paragraph), `docs/00_governance/governance_03_issue-and-uncertainty-management.md` (register entry removal only), and `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` (Known Issue line naming SHARED-006). Intent and operational notes only; no key tables or implementation-location mapping in the two operational docs.

## Assumptions
- The numeric pairs (db 200/500 MB, WAL 50/150 MB, free disk 20000/5000 MB, growth 100/300 MB per hour) are the interim values approved by the owner on 2026-12-19 and are applied as written; if the owner revises them at plan freeze, the revised values replace them with no structural change (issue Constraint).
- Free-disk thresholds stay absolute MB because the vocabulary carries no filesystem-usage percentage (`config/mdq_mcp_server.toml` comment "No filesystem-usage percentage exists in this vocabulary", checked in Step 2); 20000/5000 MB is a host-level guard on a 464 GB host, not a store-relative value.
- Existing Agent write-path tests construct the gates with the optional `capacity` kwarg default and will not break when the tracker is newly supplied with non-critical levels; any breakage revalidates that test file as a new row (verified at each phase gate).
- The MDQ subprocess restarts with the Agent that launches it (Agent `http_lifecycle` auto-start); live `/health` verification in Phase 8 reflects the deployed code (confirmed at Phase 8).
- `/reload` application of capacity keys already works through the registered fields (`scripts/agent/services/config_field_registry.py`); no reload plumbing is added (checked in Step 2).
- Overlap with the embedw001 plan is compatible: both touch `config/ingester.toml` in disjoint sections (capacity block vs `embed_workers`), processed sequentially.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? |
|---|---|---|---|---|
| UNK-01 | Sampling cadence and lifecycle per owning process (Issue Unresolved Question 1) | None left for scope: cadence is a design decision resolved at plan time | Resolved by Design Decision D1 (startup plus freshness-gated re-measurement); the window constant may be tuned during implementation against measured corpus growth | False |
| UNK-02 | Whether the interim free-disk pair 20000/5000 MB is appropriate for a 464 GB host rather than store-relative (Issue Unresolved Question 2) | Measured corpus-growth history large enough to bind a store-relative value | Applied as absolute host-level guards (Assumptions); revise against measured corpus growth when the ingest completes, recorded in the docs revision trigger (REQ-013) | False |
| UNK-03 | The numeric pairs are interim until the owner confirms them at plan freeze (Issue Unresolved Question 3) | Owner confirmation of the exact numbers at freeze | Owner instruction of 2026-12-19 directs proceeding with the recommended option; freeze carries the interim label into the docs (REQ-013) | False |
| UNK-04 | `plans/done/20261217-180311_ingestrev006_capacity-guard-inactive-production.md` still has its step 4 row Pending | That plan's step 4 hand-off completion | Dependency found by `rg -l -F` and its Execution Status read (Step 6): the row belongs to that plan's own session and does not gate this Plan; this Plan revises its pinned test (REQ-010) but MUST NOT close the row | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `config/agent.toml` | Modify | High (Agent config, live reload source) | 21 | High | `cp` line already in `deploy/deploy.sh` (line 155); no deploy.sh edit |
| `config/ingester.toml` | Modify | Medium (RAG owner values apply on next ingest run) | 2 | High | `cp` line already in `deploy/deploy.sh` (line 175); no deploy.sh edit |
| `config/crawler.toml` | Modify | Low (copy, validation only) | 0 | N/A | `cp` line already in `deploy/deploy.sh` (line 173); no deploy.sh edit |
| `config/rag_pipeline_mcp_server.toml` | Modify | Low (copy) | 0 | N/A | `cp` line already in `deploy/deploy.sh` (line 166); no deploy.sh edit |
| `config/mdq_mcp_server.toml` | Modify | Medium (mdq owner values apply on server restart) | 0 | N/A | `cp` line already in `deploy/deploy.sh` (line 168); no deploy.sh edit |
| `scripts/agent/context.py` | Modify | High (shared process context) | 15 | High | rsynced by `deploy/deploy.sh`; no deploy.sh edit |
| `scripts/agent/capacity_monitor.py` | Create | Medium (new, Agent-only) | N/A (new) | N/A (new) | rsynced; no deploy.sh edit |
| `scripts/agent/repl.py` | Modify | High (interactive entry point) | 10 | Medium | rsynced; no deploy.sh edit |
| `scripts/agent/services/session_transition.py` | Modify | Medium | 0 | N/A | rsynced; no deploy.sh edit |
| `scripts/agent/memory/ingestion.py` | Modify | Medium (memory persist path) | 0 | N/A | rsynced; no deploy.sh edit |
| `scripts/agent/factory.py` | Modify | High (component assembly) | 12 | Medium | rsynced; no deploy.sh edit |
| `scripts/agent/workflow/state_store.py` | Modify | Medium | 0 | N/A | rsynced; no deploy.sh edit |
| `scripts/agent/workflow_engine_adapter.py` | Modify | Medium | 5 | Medium | rsynced; no deploy.sh edit |
| `scripts/agent/startup_reporter.py` | Modify | Low (display) | 0 | N/A | rsynced; no deploy.sh edit |
| `scripts/rag/ingestion/ingester.py` | Modify | High (production ingest entry point) | 13 | High | rsynced; no deploy.sh edit |
| `scripts/mcp_servers/mdq/mdq_capacity.py` | Create | Medium (new, mdq-only) | N/A (new) | N/A (new) | rsynced; no deploy.sh edit |
| `scripts/mcp_servers/mdq/mdq_server.py` | Modify | High (deployed MCP server assembly) | 10 | Medium | rsynced; no deploy.sh edit |
| `scripts/mcp_servers/mdq/health_check.py` | Modify | Medium (docstring only) | 4 | High | rsynced; no deploy.sh edit |
| `tests/rag/ingestion/test_ingester_entry_capacity.py` | Modify | Low (inverted contract) | 0 | N/A | N/A: not deployed |
| `docs/41_db/db_08_active_databases.md` | Modify | Medium (operator-facing claim) | N/A (fill in tool) | N/A | N/A: not deployed |
| `docs/10_adr/adr_01_index.md` | Modify | Not assessed (amendment 2026-12-19) | N/A | N/A | Not assessed (amendment 2026-12-19) |

## Design
Architecture (Path B, Step 5; import contracts from `.importlinter` verified in Step 3: `agent → db`, `rag → db`, `mcp_servers → db` are allowed, so all three processes may reuse the DB-layer vocabulary):

- Decision D1 (sampling cadence, REQ-007/REQ-009/REQ-011): each owning process samples at startup and re-measures only when the last sample is older than a bounded freshness window (module constant, default 300 s). The gate semantics make this safe: `RevalidationTracker.level` persists the last recorded level (`scripts/shared/capacity_metrics.py:240`), so a write gate never waits on I/O. Alternatives considered: a periodic timer task (the audit-writer precedent, `scripts/audit_store/writer_server.py:279-283` `_sampling_task`) rejected for the Agent because the REPL/CLI process has no long-lived event loop for it and per-write sampling rejected because `CapacityCollector.measure_store` runs `run_integrity_check` (`scripts/db/maintenance.py:718-759`) on every sample, which is too costly per message or per chunk at corpus scale. The MDQ server refreshes freshness before a guarded write entry and before a health read (asyncio server, store currently 11 MB).
- Decision D2 (measured-store filter, REQ-006/REQ-011): each process measures only the stores it owns. `CapacityCollector.collect()` iterates `CAPACITY_STORE_PATH_KEYS` over `DbConfig` fields, and the Agent's `DbConfig` also carries `rag_db_path` (`scripts/db/config.py:48-50,170-176`), so `collect()` in the Agent would classify `rag` with Agent thresholds and break the owner model documented in `docs/41_db/db_08_active_databases.md`. All three processes therefore call `measure_store` + `tracker.record(measurement.worst_level(thresholds), integrity_ok)` for exactly their own stores; `collect()` remains test-side only.
- Decision D3 (mdq sampler, REQ-011): `mdq` has no `DbConfig`-shaped typed config (`StartupConfig` carries `values` and `db_path`, `scripts/mcp_servers/mdq/startup_config.py:59-61`), so `scripts/mcp_servers/mdq/mdq_capacity.py` builds `CapacityThresholds` from `StartupConfig.values` via `db.config.build_capacity_thresholds()` and reuses `db.maintenance.CapacityCollector.measure_store` / `StoreMeasurement` directly instead of forcing a synthetic `DbConfig`.
- Decision D4 (readiness reporting, REQ-008): the Agent is a CLI process with no HTTP readiness endpoint; the verified capacity level is reported in the startup readiness display (`scripts/agent/startup_reporter.py`). Step 2 disconfirmed the db_08 claim that `scripts/agent/http_lifecycle_health_checker.py` reports capacity (that module polls launched MCP servers' `/health` and holds no capacity code), so REQ-013 corrects the docs to this actual behavior. AC-3's live-service verification target is the MDQ `/health` body, whose critical-to-degraded mapping already exists (`_corpus_capability`, `scripts/mcp_servers/mdq/health_check.py:95-115`) and only needs a wired tracker.
- Decision D5 (reload contract): thresholds stay expressible as one key per value; all twelve Agent capacity keys are already registered in the field registry (`scripts/agent/services/config_field_registry.py:404-473`), so no registry change is made (issue Constraint).

Consumer scan (Step 3, `tools/scan_change_consumers.py`): seeds `SessionPersister`, `MdqService`, `CapacityCollector`, `RevalidationTracker`. Candidates recorded: Agent assembly files (`repl.py`, `session_transition.py`, testmon-linked `test_session_transition.py`, `test_repl*.py`, `test_session_persister.py`) as target or reference rows above; mdq service test files are not affected because the `capacity` kwargs are optional and default unchanged (`mdq_service.py:158-179`); `capacity_metrics.py` consumers are all test-side (`shared-is-leaf` contract keeps `shared` free of the new wiring). No symbol is removed or renamed; no persisted schema change (issue Constraint), so `rules/persisted-schema-change.md` does not apply.

Predictable fallout (Step 3): module size — largest Python target `scripts/rag/ingestion/ingester.py` is 28343 B against the 32768 B gate (`tools/check_module_size.py`); the wiring adds a few dozen lines and stays under the gate (no split row; re-measured at phase gates). Skill size: N/A (no covered instruction file gains text). Pinned counts: `tests/agent/test_config_effective_snapshot.py` pins the 57-entry field snapshot with the twelve capacity fields absent — recorded as a target row; `tests/agent/services/test_config_reload_parity.py` is a reference row to re-run. Tool inventory: N/A (no tool added or removed). Generated blocks: N/A (no generated-reference domain touched). The docs rows must keep the capacity comment blocks within `tools/check_config_comment_length.py` bounds.

Validation quality baseline (Step 5): radon on all Python targets reports A-rated complexity (worst observed 4); bandit over the target scope reports no findings; vulture and the full-suite `--cov` run plus `diff-cover --compare-branch` baseline recorded during this cycle (`/tmp/opencode/capthr001_baseline_full.log`); the Plan requires the diff-cover gate at `--fail-under=90` (`rules/toolchain.md` section 7) with the coverage run reused by `tools/run_validation_gates.py --full`.

## Implementation steps
1. **Phase 1: Write the interim capacity values**
   - [ ] Write the eight capacity keys with the interim pairs and delete the marker comments in `config/agent.toml`, `config/ingester.toml`, `config/crawler.toml`, `config/rag_pipeline_mcp_server.toml`, `config/mdq_mcp_server.toml`, keeping each capacity comment block short (REQ-001 to REQ-004; `tools/check_config_comment_length.py` bound).
2. **Phase 2: Update the config tests to the shipped values**
   - [ ] Update `tests/rag/test_config_resolution.py` to prove owner-copy equality through the shipped files, `tests/mcp_servers/mdq/test_mdq_config.py` to expect the shipped capacity values, and `tests/agent/test_config_effective_snapshot.py` to expect the twelve configured fields (REQ-005; re-run `tests/agent/services/test_config_reload_parity.py` unchanged).
3. **Phase 3: Agent capacity monitor and wiring**
   - [ ] Create `scripts/agent/capacity_monitor.py` (collector + tracker for `session` and `workflow` only, freshness-gated `refresh`, level-report text), construct it in `scripts/agent/context.py`, and pass the tracker through `scripts/agent/repl.py`, `scripts/agent/services/session_transition.py`, `scripts/agent/memory/ingestion.py`, `scripts/agent/factory.py`, `scripts/agent/workflow/state_store.py`, and `scripts/agent/workflow_engine_adapter.py` to the existing gates; report the levels in `scripts/agent/startup_reporter.py` (REQ-006, REQ-007, REQ-008).
   - [ ] Add `tests/agent/test_capacity_monitor.py` proving critical refuses and ok admits at each Agent gate (REQ-012).
4. **Phase 4: RAG ingester activation**
   - [ ] Wire `main()` in `scripts/rag/ingestion/ingester.py` to build the collector and tracker from the resolved `config/ingester.toml` values and pass the tracker to `ingest_all`; update the dormancy docstrings (REQ-009).
   - [ ] Invert `tests/rag/ingestion/test_ingester_entry_capacity.py` to pin the activated shape and update the `main()` stand-in in `tests/rag/ingestion/test_ingestion_summary.py` (REQ-010).
5. **Phase 5: MDQ server activation**
   - [ ] Create `scripts/mcp_servers/mdq/mdq_capacity.py` (Decision D3), construct it at startup in `scripts/mcp_servers/mdq/mdq_server.py`, and pass the tracker to `index_paths`, `refresh_index`, and `check_health`; update the dormancy docstrings in `scripts/mcp_servers/mdq/health_check.py` (REQ-011).
   - [ ] Add `tests/mcp_servers/mdq/test_mdq_capacity_wiring.py` (REQ-012).
6. **Phase 6: Entry-point integration case**
   - [ ] Extend `tests/integration/test_capacity_policy_invariant.py` with the wired entry-point case (REQ-012).
7. **Phase 7: Documentation and governance**
   - [ ] Replace the dormancy statements and correct the Agent-readiness claim in `docs/41_db/db_08_active_databases.md` and `docs/21_rag/rag_05_01-configuration-reference.md`, recording the interim status and the revision trigger (REQ-013).
   - [ ] Remove SHARED-006 and NC-006 to NC-010 outright from `docs/00_governance/governance_03_issue-and-uncertainty-management.md` and update the SHARED-006 Known Issue line in `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`; then `rg` the repo for remaining `SHARED-006`/`NC-006` to `NC-010` citations and clear any dangling one (REQ-014).
   - [ ] Modify: update the ADR-008 INV-23 verification status line that cites SHARED-006 so no dangling register citation remains after the entry removal (REQ-014; `docs/10_adr/adr_01_index.md`) — amendment 2026-12-19
8. **Phase 8: Deployment and live verification**
   - [ ] Run the full validation sequence (`uv run python tools/run_validation_gates.py --full`, diff-cover at `--fail-under=90`), deploy via `deploy/deploy.sh` (config `cp` lines already exist; no deploy.sh edit), restart the MDQ subprocess with the Agent, and read `GET /health` to confirm the body carries the mdq capacity level (AC-3; REQ-011).

### Release units
**Unit**: capacity-values-and-config-tests | **Phases**: 1, 2 | **Reason**: writing real values breaks the config tests that currently pin the unconfigured shipped state (`tests/rag/test_config_resolution.py` asserts the parsed mapping holds no capacity key; `tests/agent/test_config_effective_snapshot.py` asserts the twelve fields are absent), so neither phase passes the test gate alone.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `config/agent.toml`, `config/ingester.toml`, `config/crawler.toml`, `config/rag_pipeline_mcp_server.toml`, `config/mdq_mcp_server.toml` | Config validation + shipped-file tests | `uv run pytest tests/rag/test_config_resolution.py tests/mcp_servers/mdq/test_mdq_config.py tests/agent/test_config_effective_snapshot.py`; `uv run python tools/check_config_comment_length.py` | All pairs parsed, copies equal the owner, no marker comments, comment blocks within bounds |
| `scripts/agent/` wiring rows | Unit + wiring tests (freshness, ownership filter, gate refusal/admission) | `uv run pytest tests/agent/test_capacity_monitor.py tests/agent/test_session_persister.py tests/agent/memory/test_memory_layer.py tests/agent/workflow/test_workflow_engine.py` | Tracker reaches each gate; critical refuses with the module's refusal exception, ok admits |
| `scripts/rag/ingestion/ingester.py` | Inverted entry-point contract test | `uv run pytest tests/rag/ingestion/test_ingester_entry_capacity.py tests/rag/ingestion/test_ingestion_summary.py tests/rag/ingestion/test_rag_ingester.py` | `main()` supplies a tracker and forwarding holds; refusal semantics unchanged |
| `scripts/mcp_servers/mdq/` wiring rows | Unit + server wiring tests | `uv run pytest tests/mcp_servers/mdq/test_mdq_capacity_wiring.py tests/mcp_servers/mdq/test_mdq_health_posture.py tests/mcp_servers/mdq/test_mdq_config.py` | Write refusal at critical, `dry_run` stays available, health body reports the level |
| `tests/integration/test_capacity_policy_invariant.py` | Integration | `uv run pytest tests/integration/test_capacity_policy_invariant.py` | Entry-point case passes with real thresholds |
| Docs rows | Docs gates | `uv run python tools/run_validation_gates.py` (includes `check_docs_consistency.py`, `check_workitem_structure.py --file`) | No consistency finding, no dangling SHARED-006/NC citation |
| Whole Plan | Full suite + coverage gate | `uv run python tools/run_validation_gates.py --full`, then `diff-cover --fail-under=90` per `rules/toolchain.md` section 7 | Suite passes; diff coverage over `scripts/` changes >= 90 |

## Risks
- **Risk**: per-sample `run_integrity_check` cost grows with store size and could slow the ingester or the Agent at corpus scale → **Mitigation**: freshness-gated sampling (Decision D1, one sample per bounded window, never per write), measured stores limited to the owned pair; Phase 8 records the live mdq health-read latency as a proxy.
- **Risk**: owner/copy drift after the values are written → **Mitigation**: `RagConfigValidator` owner-copy rule plus shipped-file equality tests (AC-1) run in the same phase.
- **Risk**: constructing the mdq sampler at module import could break existing server import-path tests (`test_posture_gate_start_path.py` and neighbours) → **Mitigation**: the sampler never raises on measurement failure (report-only, level stays unrecorded); the phase gate runs the whole `tests/mcp_servers/` tree, and any broken import test is revalidated as an added row before freeze consumption.
- **Risk**: supplying a non-None tracker with an unrecorded level changes nothing (gates act only on `critical`), so a silent failure to sample would look like activation → **Mitigation**: the Agent startup report and mdq health body must display a recorded level after Phase 8 live verification (AC-3), and the wiring tests assert the tracker was actually constructed from configured thresholds (REQ-012).
- **Risk**: removing six governance entries could dangle cross-references → **Mitigation**: REQ-014 includes a repo-wide `rg` sweep for the six ids after removal, with the ADR-008 Known Issue line as a named target row.
- **Risk**: the interim pairs are wrong for the first corpus ingest scale (false critical stops a legitimate ingest) → **Mitigation**: values are labeled interim in the docs with the revision trigger (REQ-013); critical levels refuse only writes, reads and dry-runs stay available (mdq AC-4 contract).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: Write the interim capacity values | Completed | 2026-12-19 | 2026-12-19 |  |
| 2 | Phase 2: Update the config tests to the shipped values | Completed | 2026-12-19 | 2026-12-19 |  |
| 3 | Phase 3: Agent capacity monitor and wiring | Completed | 2026-12-19 | 2026-12-19 | Final full-suite verification exposed `tests/agent/test_orchestrator.py::_ProbeStateStore`, which bypasses `StateStore.__init__` while `create_task` now reads `self._capacity` (row 15 wiring): the probe now sets `self._capacity = None` (task writes ungated); 147 passed isolated, whole suite green |
| 4 | Phase 4: RAG ingester activation | Completed | 2026-12-19 | 2026-12-19 |  |
| 5 | Phase 5: MDQ server activation | Completed | 2026-12-19 | 2026-12-19 |  |
| 6 | Phase 6: Entry-point integration case | Completed | 2026-12-19 | 2026-12-19 |  |
| 7 | Phase 7: Documentation and governance | Completed | 2026-12-19 | 2026-12-19 |  |
| 8 | Phase 8: Deployment and live verification | Completed | — | — | deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261219-180910_01_config_agent.toml.md | 1 | Procedure | Completed | — | — |
| implementations/20261219-180910_02_config_ingester.toml.md | 1,4 | Procedure | Completed | — | — |
| implementations/20261219-180910_03_config_crawler.toml.md | 1 | Procedure | Completed | — | — |
| implementations/20261219-180910_04_config_rag_pipeline_mcp_server.toml.md | 1 | Procedure | Completed | — | — |
| implementations/20261219-180910_05_config_mdq_mcp_server.toml.md | 1 | Procedure | Completed | — | — |
| implementations/20261219-180910_06_tests_rag_test_config_resolution.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261219-180910_09_scripts_agent_capacity_monitor.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261219-180910_10_scripts_agent_context.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261219-180910_11_scripts_agent_repl.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261219-180910_12_scripts_agent_services_session_transition.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261219-180910_13_scripts_agent_memory_ingestion.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261219-180910_14_scripts_agent_factory.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261219-180910_15_scripts_agent_workflow_state_store.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261219-180910_16_scripts_agent_workflow_engine_adapter.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261219-180910_17_scripts_agent_startup_reporter.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261219-180910_18_tests_agent_test_capacity_monitor.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261219-180910_19_scripts_rag_ingestion_ingester.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261219-180910_22_scripts_mcp_servers_mdq_mdq_capacity.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261219-180910_23_scripts_mcp_servers_mdq_mdq_server.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261219-180910_24_scripts_mcp_servers_mdq_health_check.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261219-180910_25_tests_mcp_servers_mdq_test_mdq_capacity_wiring.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261219-180910_26_tests_integration_test_capacity_policy_invariant.py.md | 6 | Procedure | Completed | — | — |
| implementations/20261219-180910_27_docs_41_db_db_08_active_databases.md.md | 7 | Procedure | Completed | — | — |
| implementations/20261219-180910_28_docs_21_rag_rag_05_01-configuration-reference.md.md | 7 | Procedure | Completed | — | — |
| implementations/20261219-180910_29_docs_00_governance_governance_03_issue-and-uncertainty-management.md.md | 7 | Procedure | Completed | — | — |
| implementations/20261219-180910_30_docs_10_adr_adr_02_05_008_db-seven-sqlite-store-separation.md.md | 7 | Procedure | Completed | — | — |
| implementations/20261219-180910_31_docs_10_adr_adr_01_index.md.md | 7 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261219-110220_capthr001_apply-capacity-thresholds-activation.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261219-160356
- **Evidence revision**: 23e9375d569b1e6e7556eb7ab9b0b45b260e54e9
- **Related target files**: `config/agent.toml`, `config/ingester.toml`, `config/crawler.toml`, `config/rag_pipeline_mcp_server.toml`, `config/mdq_mcp_server.toml`, `tests/rag/test_config_resolution.py`, `tests/mcp_servers/mdq/test_mdq_config.py`, `tests/agent/test_config_effective_snapshot.py`, `scripts/agent/capacity_monitor.py`, `scripts/agent/context.py`, `scripts/agent/repl.py`, `scripts/agent/services/session_transition.py`, `scripts/agent/memory/ingestion.py`, `scripts/agent/factory.py`, `scripts/agent/workflow/state_store.py`, `scripts/agent/workflow_engine_adapter.py`, `scripts/agent/startup_reporter.py`, `tests/agent/test_capacity_monitor.py`, `scripts/rag/ingestion/ingester.py`, `tests/rag/ingestion/test_ingester_entry_capacity.py`, `tests/rag/ingestion/test_ingestion_summary.py`, `scripts/mcp_servers/mdq/mdq_capacity.py`, `scripts/mcp_servers/mdq/mdq_server.py`, `scripts/mcp_servers/mdq/health_check.py`, `tests/mcp_servers/mdq/test_mdq_capacity_wiring.py`, `tests/integration/test_capacity_policy_invariant.py`, `docs/41_db/db_08_active_databases.md`, `docs/21_rag/rag_05_01-configuration-reference.md`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`, `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`, `docs/10_adr/adr_01_index.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes item 1 | `config/agent.toml` | Phase 1 | AC-1 | `tests/agent/test_config_effective_snapshot.py` | Explicit in issue |
| REQ-002 | Required Changes item 1 | `config/ingester.toml` | Phase 1 | AC-1 | `tests/rag/test_config_resolution.py` | Explicit in issue |
| REQ-003 | Required Changes item 1 | `config/crawler.toml` | Phase 1 | AC-1 | `tests/rag/test_config_resolution.py` | Explicit in issue |
| REQ-003 | Required Changes item 1 | `config/rag_pipeline_mcp_server.toml` | Phase 1 | AC-1 | `tests/rag/test_config_resolution.py` | Explicit in issue |
| REQ-004 | Required Changes item 1 | `config/mdq_mcp_server.toml` | Phase 1 | AC-1 | `tests/mcp_servers/mdq/test_mdq_config.py` | Explicit in issue |
| REQ-005 | Required Changes item 2 | `tests/rag/test_config_resolution.py` | Phase 2 | AC-1 | itself | Confirmed by repository evidence |
| REQ-005 | Required Changes item 2 | `tests/mcp_servers/mdq/test_mdq_config.py` | Phase 2 | AC-1 | itself | Confirmed by repository evidence |
| REQ-005 | Required Changes item 2 | `tests/agent/test_config_effective_snapshot.py` | Phase 2 | AC-1 | itself | Confirmed by repository evidence |
| REQ-006 | Required Changes item 3; Step 2: no production consumer of `AgentConfig.capacity` | `scripts/agent/capacity_monitor.py` | Phase 3 | AC-2 | `tests/agent/test_capacity_monitor.py` | Derived from confirmed evidence |
| REQ-006 | Required Changes item 3 | `scripts/agent/context.py` | Phase 3 | AC-2 | `tests/agent/test_capacity_monitor.py` | Derived from confirmed evidence |
| REQ-007 | Required Changes item 3 (session persist and memory save gates) | `scripts/agent/repl.py` | Phase 3 | AC-2 | `tests/agent/test_capacity_monitor.py` | Explicit in issue |
| REQ-007 | Required Changes item 3 | `scripts/agent/services/session_transition.py` | Phase 3 | AC-2 | `tests/agent/services/test_session_transition.py` | Confirmed by repository evidence |
| REQ-007 | Required Changes item 3 (memory save gate) | `scripts/agent/memory/ingestion.py` | Phase 3 | AC-2 | `tests/agent/memory/test_memory_layer.py` | Explicit in issue |
| REQ-007 | Required Changes item 3 | `scripts/agent/factory.py` | Phase 3 | AC-2 | `tests/agent/test_capacity_monitor.py` | Confirmed by repository evidence |
| REQ-007 | Required Changes item 3 (workflow create gate) | `scripts/agent/workflow/state_store.py` | Phase 3 | AC-2 | `tests/agent/workflow/test_workflow_engine.py` | Confirmed by repository evidence |
| REQ-007 | Required Changes item 3 | `scripts/agent/workflow_engine_adapter.py` | Phase 3 | AC-2 | `tests/agent/workflow/test_workflow_engine.py` | Confirmed by repository evidence |
| REQ-008 | Acceptance Criteria (readiness reports the capacity level) | `scripts/agent/startup_reporter.py` | Phase 3 | AC-3 | `tests/agent/test_capacity_monitor.py` | Derived from confirmed evidence |
| REQ-009 | Required Changes item 3 (ingester write gate) | `scripts/rag/ingestion/ingester.py` | Phase 4 | AC-2 | `tests/rag/ingestion/test_ingester_entry_capacity.py` | Explicit in issue |
| REQ-009 | Required Changes item 3 | `tests/rag/ingestion/test_ingestion_summary.py` | Phase 4 | AC-2 | itself | Confirmed by repository evidence |
| REQ-010 | Required Changes item 4 | `tests/rag/ingestion/test_ingester_entry_capacity.py` | Phase 4 | AC-2 | itself | Explicit in issue |
| REQ-011 | Required Changes item 3 (mdq index/refresh gates) | `scripts/mcp_servers/mdq/mdq_capacity.py` | Phase 5 | AC-2 | `tests/mcp_servers/mdq/test_mdq_capacity_wiring.py` | Derived from confirmed evidence |
| REQ-011 | Required Changes item 3 | `scripts/mcp_servers/mdq/mdq_server.py` | Phase 5 | AC-2, AC-3 | `tests/mcp_servers/mdq/test_mdq_capacity_wiring.py` | Explicit in issue |
| REQ-011 | Step 2: `health_check.py:410` dormancy statement | `scripts/mcp_servers/mdq/health_check.py` | Phase 5 | AC-3 | `tests/mcp_servers/mdq/test_mdq_health_posture.py` | Confirmed by repository evidence |
| REQ-012 | Testing Expectations (per-store tracker test) | `tests/agent/test_capacity_monitor.py` | Phase 3 | AC-2 | itself | Explicit in issue |
| REQ-012 | Testing Expectations | `tests/mcp_servers/mdq/test_mdq_capacity_wiring.py` | Phase 5 | AC-2 | itself | Explicit in issue |
| REQ-012 | Testing Expectations | `tests/integration/test_capacity_policy_invariant.py` | Phase 6 | AC-2 | itself | Explicit in issue |
| REQ-013 | Documentation Impact | `docs/41_db/db_08_active_databases.md` | Phase 7 | AC-3 | `tools/check_docs_consistency.py` via gates | Confirmed by repository evidence |
| REQ-013 | Documentation Impact | `docs/21_rag/rag_05_01-configuration-reference.md` | Phase 7 | AC-3 | `tools/check_docs_consistency.py` via gates | Confirmed by repository evidence |
| REQ-014 | Required Changes item 7 | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Phase 7 | AC-4 | `tools/check_workitem_structure.py --file` | Explicit in issue |
| REQ-014 | Step 2: ADR-008 Known Issue line names SHARED-006 | `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | Phase 7 | AC-4 | `tools/check_docs_consistency.py` via gates | Confirmed by repository evidence |
| REQ-014 | Amendment 2026-12-19: The INV-23 line states the numeric thresholds are unconfirmed and names SHARED-006; after the REQ-014 register removal this docs/ citation has no canonical entry and check_known_deviation_sync failure mode 4 reports it as an ERROR | docs/10_adr/adr_01_index.md | Phase 7 | AC-4 | N/A: docs gate via tools/check_known_deviation_sync.py | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261219-180910 -->
