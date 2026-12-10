---
title: "Issue and Uncertainty Management"
area: governance
tags:
  - governance
related:
  - 00_index.md
  - overview_00_document-guide.md
  - governance_01_documentation-policy.md
  - rag_05_01-configuration-reference.md
  - adr_02_06_010_rag-fallback.md
  - adr_02_06_005_rag-source-derived-index-relationships.md
  - adr_02_01_004_platform-environment-failure-handling-policy.md
  - adr_02_02_003_agent-runtime-tool-registry-routing-authority.md
  - mcp_03_01_dispatch-and-routing.md
  - agent_10_01_operations-and-observability-startup-and-health.md
  - agent_09_01_data-layer-session-db.md
  - agent_04_02_state-and-persistence-history-compression.md
  - agent_07_10_cli-and-commands-slash-commands-memory-other.md
  - adr_02_02_001_agent-workflow-engine-mandatory.md
  - adr_02_01_002_platform-config-isolation.md
  - agent_10_04_operations-and-observability-validation-and-troubleshooting.md
  - adr_02_03_007_mcp-http-adoption-and-stdio-non-support.md
  - security_01_architecture-and-trust-boundaries.md
  - mcp_02_02_startup-modes-and-health.md
  - deployment_01_deployment.md
  - adr_02_04_013_eventbus-authentication-authorization.md
  - adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md
  - db_03_architecture_and_schema-migration-and-scaling.md
  - adr_02_05_008_db-seven-sqlite-store-separation.md
  - overview_02_files.md
  - eventbus_07_configuration-and-operations.md
  - governance_05_change-impact-and-dependency-graphs.md
  - mcp_03_02_tool-registry.md
  - shared_03_04_runtime_and_execution-caching-and-reference.md
  - agent_05_llm-and-streaming.md
  - db_05_api_and_operations-protocol-and-backend.md
  - governance_04_documentation-checks.md
---

# Issue and Uncertainty Management

## Purpose

This document defines how to track currently active discrepancies between documentation and implementation (Known Issues) and currently active unverified claims, tracked as Needs Confirmation items. It ensures unconfirmed statements are trackable and actionable, preventing them from being silently accepted as facts.

## Part 1: Known Issues

### Entry Template

Each active Known Issue entry must contain these 17 fields: ID, Title, Status, Severity, Area, Type, Source, Owner, First Found, Target, Related, Summary, Current Description, Observed Implementation, Impact, Recommended Action, Resolution Target.

### Status Values

- **open** — Issue acknowledged but not yet investigated
- **investigating** — Investigation underway
- **deferred** — Resolution postponed to future work

An item is removed from this active inventory once it is resolved or no longer
applies to the current system; it is not retained here with a closed-out status.

### Type Values

document-code-mismatch, document-document-mismatch, obsolete-description, missing-documentation, ambiguous-behavior, implementation-bug (code does not match documented intent), design-gap, operational-gap.

### Unused Features

A symbol, configuration key, or statistic that production code under `scripts/` defines, validates, or exposes but never reads or calls (only tests or documents reference it) is registered as a `design-gap` when a document describes it as current behavior; closely related items share one entry.

### Severity Values

High (safety or critical functionality; immediate attention), Medium (correctness or clarity; address soon), Low (minor inconsistency; can be deferred).

### Owner Values

Unassigned, a person (`[Name]`), Team, or Repository owner.

### First Found and Related Values

`First Found` names the activity that surfaced the issue (for example, a documentation review); it is not a date. `Related` is `None` or a comma-separated list of Known Issue IDs and repository-relative document paths.

### Area Values

Overview, Deployment, RAG, MCP, Agent, EventBus, Shared/DB, Governance

### Review Cadence

Part 1 entries, Part 2 items, and "Proposed" ADRs are reviewed quarterly (`governance_01_documentation-policy.md`, Maintenance Rules).

### Active Items

Active Items follow an ordering convention: entries are grouped by ID-prefix (RAG-*, DESIGN-*, AGENT-*, MCP-*, DEPLOY-*, EVENTBUS-*, SHARED-*, CI-*), each group's entries in ascending numeric order.

#### AGENT-001

- **ID:** AGENT-001
- **Title:** the startup document states that embedding dimension mismatches abort startup while no check records that outcome and no Memory-side dimension key exists
- **Status**: investigating
- **Severity:** Medium
- **Area:** Agent
- **Type:** document-code-mismatch
- **Source:** `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` Key Constraints and `tests/agent/test_startup_memory_failures.py`
- **Owner:** Repository owner
- **First Found:** test002 adversarial validation of the embedding-dimension pins
- **Target:** `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md`
- **Related:** `docs/23_agent/agent_08_03_configuration-tools-memory.md`, `docs/21_rag/rag_05_01-configuration-reference.md`, `tests/agent/test_startup_memory_failures.py`
- **Summary:** The startup document states that embedding dimension mismatches are treated as startup failures, and two pins assert that behavior, but no startup check reads an embedding dimension and `config/agent.toml` carries no Memory-side dimension key.
- **Current Description:** The documented constraint describes a check the validation pipeline does not record. The only dimension record in the repository is the DB-side store constant `scripts/db/store_protocols.py::get_embedding_dims()`, which no configuration file can express.
- **Observed Implementation:** `scripts/agent/startup_validation.py` records `readiness`, `mcp_tool_discovery`, `rag_consistency`, `mcp_auth`, `component_mandatoriness` and `routing_drift` outcomes and no `embedding_dimensions` outcome; the two pins carry `@pytest.mark.skip(reason="Feature not implemented: memory_embed_dim validation")`.
- **Impact:** a deployment configured for a dimension the stores do not use is not stopped at startup, and the two pins report as skipped while the documented protection does not exist.
- **Recommended Action:** implement the Memory-side key, the `DbConfig` dimension populated from the store constant, and the `embedding_dimensions` startup check, then un-skip the two pins and record the runtime-stage exception in `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md`; the decision is recorded in `plans/20261209-201423_test002_embedding-dimension-pins.md`.
- **Resolution Target:** the check, the key, and the un-skipped pins are deployed under `/opt/llm/`, after which this entry is removed from the active inventory at the quarterly review

#### MCP-003

- **ID:** MCP-003
- **Title:** component-mandatoriness registry `failure_category` is uniformly `safety-integrity` while ADR-004 Decision Group 2 item 7 lists MCP server unavailability among availability failures
- **Status**: open
- **Severity:** Medium
- **Area:** MCP
- **Type:** design-gap
- **Source:** `registry/component_mandatoriness.yaml` `failure_category` lines of the 10 entries and ADR-004 Decision Group 2 item 7
- **Owner:** Repository owner
- **First Found:** adrchk020 mandatoriness registry posture re-verification
- **Target:** `docs/23_agent/agent_08_04_configuration-mcp-approval-obs.md`
- **Related:** Approval Record in `docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md` (RAG derived-index classification, approved 2026-12-04), `registry/component_mandatoriness.yaml`
- **Summary:** All 10 registry entries carry `failure_category: safety-integrity`, while ADR-004 Decision Group 2 item 7 lists unavailability of an MCP server among availability failures; whether the field should follow item 7 has no recorded decision.
- **Current Description:** ADR-004 Decision Group 7 records the repository owner instruction of 2026-11-10 (option B) that every registry component is classified `required`, and the registry rationale cites it; item 10's criteria decide only a non-mandatory classification (item 12 forbids assuming one). The `failure_category` values were not part of that instruction.
- **Observed Implementation:** every server is classified `required` with `startup_consequence: abort_startup` and `failure_category: safety-integrity`; the startup outcome is abort either way (item 8), so the field affects classification wording, not behavior. Item 7's own classification of RAG derived-index results was approved on 2026-12-04 (ADR-004 Approval Record).
- **Impact:** the category of an MCP server's unavailability may be read two ways (safety/integrity versus availability) with no recorded decision; no startup behavior depends on it.
- **Recommended Action:** the maintainer states whether `failure_category` stays uniform `safety-integrity` or follows ADR-004 Group 2 item 7 (`docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md:73`); recorded pending that decision, no value changes here and no approval is written.
- **Resolution Target:** maintainer decision on `failure_category` recorded in the registry via an approved change

#### MCP-004

- **ID:** MCP-004
- **Title:** component-mandatoriness registry authority/placement reconciliation has no ledger entry
- **Status**: open
- **Severity:** Low
- **Area:** MCP
- **Type:** design-gap
- **Source:** the former header note in `registry/component_mandatoriness.yaml` (line 6, "Authority/placement reconciliation pending adrauth001 (U-1)")
- **Owner:** Repository owner
- **First Found:** adrchk020 mandatoriness registry posture re-verification
- **Target:** `docs/00_governance/governance_01_documentation-policy.md`
- **Related:** MCP-003, `config/documentation_canonical_sources.toml`
- **Summary:** The registry is registered under claim type `security-policy` in `config/documentation_canonical_sources.toml`, while the governance_01 `security-policy` row names only Accepted security ADRs as its canonical source kind; the choice of how to reconcile them has no recorded decision.
- **Current Description:** the registry home is fixed by ADR-004 item 13 and `config/documentation_canonical_sources.toml:66-71` registers `registry/component_mandatoriness.yaml` as the source for `mcp.component-mandatoriness`.
- **Observed Implementation:** the governance_01 `### Resolution Matrix` is a table by claim type with no owner column and no per-decision-target rows, so no owner list exists to approve; `tools/check_canonical_source_registry.py` accepts the current registration.
- **Impact:** the registry's authority is described differently by the canonical-source registry and the policy matrix; no checker or runtime behavior depends on the difference.
- **Recommended Action:** the maintainer chooses between naming the registry in the governance_01 `security-policy` canonical source kind and changing the registry's `claim_type` in `config/documentation_canonical_sources.toml`; recorded pending that decision, no approval is written here.
- **Resolution Target:** the chosen reconciliation recorded in `governance_01_documentation-policy.md` or `config/documentation_canonical_sources.toml`

#### SHARED-003

- **ID:** SHARED-003
- **Title:** The retired memory layers are removed; the `session` `vec0` enablement condition is not implemented
- **Status**: open
- **Severity:** Medium
- **Area:** Shared/DB
- **Type:** document-code-mismatch
- **Source:** `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`
- **Owner:** Repository owner
- **First Found:** adrdoc001 ADR-006 and ADR-008 amendment
- **Target:** `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`
- **Related:** Approval Record in `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` (approved 2026-11-24; previously AAL-039)
- **Summary:** ADR-008 does not permit the legacy Semantic Memory model, memory JSONL, pin state, manual memory writes, or `/memory` data (INV-20 to INV-22), and current code does not implement those four coupled layers. What this item keeps open is the Episodic Vector enablement condition for `session.sqlite` (Decision Details 9 and 24) and the memory-model scope of INV-21 recorded under `SHARED-004`.
- **Current Description:** ADR-008 Decision Detail 24 defines Repository Context and Episodic Memory as the only memory model (`docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md:140`). Decision Detail 23 is the retention rule that state-aware retention replaces: age alone never authorizes deletion (`docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md:139`). Decision Detail 27 is the gate: destructive implementation does not start until every required decision is recorded in the ADR Approval Record (`docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md:143`, Approval Record `:421`), and the memory cutover commit `34e285b12` implements the decision that record covers.
- **Observed Implementation:** The four layers are historical record: `scripts/db/schema_sql.py` declares no memory table, and its session group is `sessions`, `messages`, `session_diagnostics`, `episodic_events`, `episodic_relations`, `episodic_events_fts`, `episodic_events_vec`; `scripts/agent/memory/` holds 19 `.py` modules, and none of `jsonl_store.py`, `import_ops.py`, `pin_ops.py`, `config_path.py`, `rebuild_ops.py`, `count_ops.py` is present there; `config/agent.toml` defines none of the historical keys `memory_jsonl_dir`, `memory_retention_days`, `memory_max_pinned`; `/memory` is not in `_COMMANDS` in `scripts/agent/commands/command_defs_list.py`, and the command modules that served it are not in `scripts/agent/commands/`; `scripts/db/` defines neither `delete_memories_before` nor `prune_old_memories`, so age alone does not authorize deletion. The session consistency report keeps the historical `memories` and `memory_links` counts at their defaults (`scripts/db/models.py:190`, `scripts/db/session_consistency.py:10`). Only the enablement condition is unimplemented: `scripts/db/helper.py:137` sets the default `vec0` load for `rag` and `session` unconditionally, so `session.sqlite` loads `sqlite-vec` even when Episodic Vector support is off (ADR-008 Decision Details 9 and 24).
- **Impact:** A reader can still treat the removed surface as available where documentation or a retained report field names it, and `session.sqlite` carries `sqlite-vec` even when the optional Episodic Vector feature is off, so the store's behavior does not match Decision Detail 24's enablement condition.
- **Recommended Action:** Implement the `session` `vec0` enablement switch Decision Details 9 and 24 require. `tests/tools/test_removed_memory_surface_scan.py` is the surviving evidence for the historical memory names: it asserts each name is absent from its scan roots (`scripts`, `config`, `deploy`, `tools`), while `docs/` stays outside the scan roots because documentation names the historical identifiers as historical record and is checked by `tools/check_docs_consistency.py` (`removedfiles` with the `is_historical_line` exemption). `tests/tools/test_legacy_memory_surface_inventory.py` is historical record and is not present in `tests/tools/`; the scan test replaced it. The memory-model scope of INV-21 is recorded as open in `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` (`### Manual Review`, the canonical evidence record); this entry is removed once the enablement switch and that scope are verified.
- **Resolution Target:** the `session` `vec0` enablement condition is implemented and INV-20 to INV-22 are verified

#### SHARED-004

- **ID:** SHARED-004
- **Title:** Episodic retention is implemented; the memory-model scope of INV-21 is not verified
- **Status**: open
- **Severity:** Medium
- **Area:** Shared/DB
- **Type:** document-code-mismatch
- **Source:** `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`
- **Owner:** Repository owner
- **First Found:** adrdoc001 ADR-006 and ADR-008 amendment
- **Target:** `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`
- **Related:** Approval Record in `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` (approved 2026-11-24; previously AAL-039)
- **Summary:** State-aware Episodic Memory retention (ADR-008 Decision Details 23 and 24, INV-21) is implemented and tested; the memory-model scope of the same invariant stays open.
- **Current Description:** ADR-008 states that Episodic retention is state-aware and that age alone never authorizes deletion. The Title was rewritten to the surviving open sub-claim because the implementation and its contract test exist; only the memory-model scope of INV-21 remains open.
- **Observed Implementation:** `scripts/db/episodic_retention.py` implements the state-aware selection and the bounded delete, and `tests/db/test_episodic_retention.py` asserts protection precedence, relation protection, fail-closed unmapped types, the batch and per-cycle bounds, and post-run consistency. `docs/10_adr/adr_01_index.md` records INV-21 as Partial for that reason.
- **Impact:** The state-aware rule is verified for the retention half of INV-21; the unverified scope is that Episodic Memory tables exist only in `session.sqlite` and that recovery happens only from a verified SQLite backup.
- **Recommended Action:** Verify the memory-model scope of INV-21 under SHARED-003; the retention half is implemented and tested, so this entry is removed once that scope is verified.
- **Resolution Target:** the retention behavior is implemented and INV-21 is verified

#### SHARED-005

- **ID:** SHARED-005
- **Title:** Episodic retention recurrence step and execution cadence are not decided
- **Status**: open
- **Severity:** Medium
- **Area:** Shared/DB
- **Type:** document-code-mismatch
- **Source:** `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`
- **Owner:** Repository owner
- **First Found:** adrdoc001 ADR-006 and ADR-008 amendment
- **Target:** `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`
- **Related:** Approval Record in `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` (approved 2026-11-24; previously AAL-039); NC-013 (the undecided recurrence step value); NC-014 (the undecided retention execution cadence)
- **Summary:** The retention periods per Episodic event type and their defaults are approved configuration; the recurrence step value (NC-013) and the retention execution cadence (NC-014) remain undecided.
- **Current Description:** ADR-008 delegates retention periods and defaults to the Agent Memory specification, which owns them; the approved values are read from `config/agent.toml`, which is the canonical source for the numbers. The recurrence step value is not approved and is tracked by NC-013; whether a scheduled retention cadence is required is not decided and is tracked by NC-014.
- **Observed Implementation:** The five keys exist in `config/agent.toml` and the Memory configuration dataclass, with registry entries and validators in `scripts/agent/services/config_field_registry.py` and `scripts/agent/services/config_validators.py`; `tests/agent/_config_test_defaults.py` pins the approved values and `tests/agent/test_config_dataclasses.py` asserts them.
- **Impact:** An operator can set and read an Episodic retention period; only the recurrence step value and the execution cadence are still open as decisions.
- **Recommended Action:** Maintainer decides the items recorded in NC-013 and NC-014; the periods and defaults are already approved, so this entry is removed once those decisions are recorded.
- **Resolution Target:** the values are approved in the Agent Memory specification and the keys exist, and the recurrence step value and the execution cadence are decided

#### SHARED-006

- **ID:** SHARED-006
- **Title:** Capacity policy for the five non-EventBus stores is implemented; the numeric thresholds remain unconfirmed
- **Status**: open
- **Severity:** Medium
- **Area:** Shared/DB
- **Type:** document-code-mismatch
- **Source:** `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`
- **Owner:** Repository owner
- **First Found:** adrdoc001 ADR-006 and ADR-008 amendment
- **Target:** `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`
- **Related:** Approval Record in `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` (approved 2026-11-24; previously AAL-039); NC-006 to NC-010 (the unconfirmed capacity values in the five configuration files)
- **Summary:** The capacity vocabulary and the per-store policy for the five non-EventBus stores are implemented and documented; what remains open is the confirmation of the numeric thresholds, which no configuration file supplies.
- **Current Description:** ADR-008 requires configuration-managed thresholds and, per store, warning, critical, write-admission, readiness, and operator-recovery behavior. The owners are: `config/agent.toml` for `session.sqlite` and `workflow.sqlite`, `config/ingester.toml` for `rag.sqlite` with validated copies in `config/crawler.toml` and `config/rag_pipeline_mcp_server.toml`, `config/mdq_mcp_server.toml` for `mdq.sqlite`, and the `[dedup]` table in each `config/*_mcp_server.toml` for `mcp_dedup.sqlite` (ten identical copies, the one store with no single owner file). Metric names, units, the severity direction, classification, and the revalidation rule are the shared vocabulary recorded in `docs/40_shared/shared_01_overview.md` and the monitoring specification `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md`; `eventbus.sqlite` keeps the vocabulary documented by ADR-006 INV-22.
- **Observed Implementation:** `scripts/shared/capacity_metrics.py` defines the metric names, the canonical units, the severity direction, `classify()`, and the revalidation state; `scripts/db/config.py` carries the typed thresholds and the store-to-path map, and reads no configuration file itself. Write admission sits at the owning write paths (`scripts/agent/session_persister.py`, `scripts/agent/memory/write_ops.py`, `scripts/agent/workflow/task_ops.py`, `scripts/rag/ingestion/ingester.py`, `scripts/mcp_servers/mdq/mdq_service.py`), readiness is reported through `scripts/mcp_servers/health_response.py` and `scripts/mcp_servers/mdq/health_check.py`, and `scripts/shared/mcp_dedup_metrics.py` stays report-only with no defaults. No configuration file carries a value, so every capacity key resolves to `None`, which assigns no level. Evidence: `tests/integration/test_capacity_policy_invariant.py::TestInvariantPerOwningPath`, seven cases, one per store path, passing; the unit tests in `tests/shared/test_capacity_metrics.py` assert `None` resolution and the direction rule only.
- **Impact:** With no configured pair a store reports no level, so the invariant cannot fire in production; the behavior is verified only against thresholds supplied explicitly by a test or an operator.
- **Recommended Action:** The maintainer confirms the numeric values registered as NC-006 to NC-010 and writes them into the owning configuration files; the copies must then equal the owner, and this entry is removed once the values are confirmed.
- **Resolution Target:** the numeric thresholds are confirmed and recorded in the owning configuration file for each store

## Part 2: Needs Confirmation Inventory

### Purpose

An inventory of active "Needs confirmation" items, so unconfirmed statements are tracked rather than silently accepted as facts.

### Inventory Entry Fields

Each entry must contain these fifteen fields: ID, Source File, Section, Line Number, Question, Evidence, Impact, Required Action, Status, Assigned To, Last Reviewed, Priority, Related NC, Resolution Target, Blocking.

### Status Values

- **open** — Acknowledged but not investigated
- **investigating** — Underway
- **deferred** — Postponed

As in Part 1, a resolved or inapplicable item is removed, not kept closed-out.

### Priority Values

- **High** — Must resolve before next release
- **Medium** — Resolve within sprint
- **Low** — Nice-to-have

### Blocking Values

- **An NC id** — The Needs Confirmation item that this entry blocks
- **None** — Assessed; this entry blocks no other item
- **Empty** — Not yet assessed for blocking

The Part 3 `Blocking` / `Non-blocking` vocabulary does not apply to this field.

### Extraction Process

Search `docs/` for "Needs confirmation", populate fields from context, add sequential ID, never modify source documents.

### Active Items

#### NC-003

- **ID:** NC-003
- **Source File:** `adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`
- **Section:** Decision > item 14 (EventBus producers and consumers)
- **Line Number:** 86
- **Question:** Which component defines the EventBus producers and consumers, and when is the integration planned?
- **Evidence:** ADR-006 Decision item 14 and the ADR-013 Caller model status both state that the producer and consumer model is not yet defined and that no producer or consumer is named.
- **Impact:** Until resolved, no producer or consumer is named, and the first publisher or consumer client of any kind activates ADR-013 `Review Triggers` item 1.
- **Required Action:** The maintainer decides the defining component and the integration timing; the implementer does not write either.
- **Status:** open
- **Assigned To:** maintainer
- **Last Reviewed:** 2026-11-20
- **Priority:** Medium
- **Related NC:** None
- **Resolution Target:** the decision recorded in ADR-006 Decision item 14
- **Blocking:** None

#### NC-006

- **ID:** NC-006
- **Source File:** `config/agent.toml`
- **Section:** Capacity policy comment block (the stores this process owns)
- **Line Number:** 31
- **Question:** Which warning and critical values are approved for the `session.sqlite` and `workflow.sqlite` capacity metrics in the Agent owner configuration file?
- **Evidence:** The block names the key names only; no value is written. `scripts/db/config.py` resolves an absent capacity key to `None`, which assigns no level, and `tests/db/test_db_config.py` asserts that the DB layer reads no configuration file.
- **Impact:** Without a configured pair the Agent process reports no level for these two stores, so no capacity-critical condition can be reported or admitted against them in production.
- **Required Action:** The maintainer confirms the values, writes them into this file, and removes the inline marker; `tools/check_config_comment_length.py` bounds the comment block that carries the marker, so the block stays short.
- **Status:** open
- **Assigned To:** maintainer
- **Last Reviewed:** 2026-12-04
- **Priority:** Medium
- **Related NC:** None
- **Resolution Target:** approved values recorded in `config/agent.toml` for the two stores this process owns
- **Blocking:** None

#### NC-007

- **ID:** NC-007
- **Source File:** `config/ingester.toml`
- **Section:** Capacity policy comment block (RAG capacity owner file)
- **Line Number:** 15
- **Question:** Which warning and critical values are approved for the `rag.sqlite` capacity metrics in the RAG capacity owner file?
- **Evidence:** The block names the key names only; no value is written. `scripts/rag/config_resolution.py` resolves each capacity key to `None` and reads the block through `resolve_capacity_values()`; the ingester is the RAG write path that can refuse a write at critical.
- **Impact:** This is the RAG owner entry: NC-008 and NC-009 carry copies that must equal it, so an unconfirmed owner value leaves the copies unconfirmed as well.
- **Required Action:** The maintainer confirms the values, writes them into this file, and the copies in `config/crawler.toml` and `config/rag_pipeline_mcp_server.toml` are then set to the same values; equality is checked by `scripts/shared/config_validator.py` and `tests/rag/test_config_resolution.py`.
- **Status:** open
- **Assigned To:** maintainer
- **Last Reviewed:** 2026-12-04
- **Priority:** Medium
- **Related NC:** None
- **Resolution Target:** approved values recorded in `config/ingester.toml` for `rag.sqlite`
- **Blocking:** None

#### NC-008

- **ID:** NC-008
- **Source File:** `config/crawler.toml`
- **Section:** Capacity policy comment block (copy of the RAG owner file)
- **Line Number:** 15
- **Question:** Which values this copy carries, once the owner values in NC-007 are approved?
- **Evidence:** The file states the values must equal `config/ingester.toml`; equality is checked at validation time, not by a cross-file read, because `ConfigLoader.restrict_to` confines a process to its own file. No runtime consumer reads this copy: `resolve_capacity_values()` is used by the validator and its tests.
- **Impact:** The copy cannot be resolved independently of NC-007; while the owner values are unconfirmed this file reports no level.
- **Required Action:** Set this copy to the values approved in NC-007 and remove the inline marker; the test asserting cross-file equality then covers it.
- **Status:** open
- **Assigned To:** maintainer
- **Last Reviewed:** 2026-12-04
- **Priority:** Medium
- **Related NC:** NC-007
- **Resolution Target:** the copy equals the approved owner values in `config/ingester.toml`
- **Blocking:** None

#### NC-009

- **ID:** NC-009
- **Source File:** `config/rag_pipeline_mcp_server.toml`
- **Section:** Capacity policy comment block (copy of the RAG owner file)
- **Line Number:** 21
- **Question:** Which values this copy carries, once the owner values in NC-007 are approved?
- **Evidence:** The file states the values must equal `config/ingester.toml`; equality is checked at validation time, not by a cross-file read. The read-side server's health body reports its dependencies, so no capacity reporting path reads this copy in the code today.
- **Impact:** The copy cannot be resolved independently of NC-007; while the owner values are unconfirmed this process reports no level.
- **Required Action:** Set this copy to the values approved in NC-007 and remove the inline marker.
- **Status:** open
- **Assigned To:** maintainer
- **Last Reviewed:** 2026-12-04
- **Priority:** Medium
- **Related NC:** NC-007
- **Resolution Target:** the copy equals the approved owner values in `config/ingester.toml`
- **Blocking:** None

#### NC-010

- **ID:** NC-010
- **Source File:** `config/mdq_mcp_server.toml`
- **Section:** Capacity policy comment block (`mdq.sqlite` owner file)
- **Line Number:** 24
- **Question:** Which warning and critical values are approved for the `mdq.sqlite` capacity metrics in the MDQ server configuration file?
- **Evidence:** The block names the key names only; no value is written. `scripts/mcp_servers/mdq/mdq_models.py` validates the pair against the shared direction rule, and `tests/mcp_servers/mdq/test_mdq_config.py` asserts the `None` resolution.
- **Impact:** Without a configured pair the MDQ process reports no level for this store, so its write admission and its health capability entry have nothing to act on.
- **Required Action:** The maintainer confirms the values, writes them into this file, and removes the inline marker.
- **Status:** open
- **Assigned To:** maintainer
- **Last Reviewed:** 2026-12-04
- **Priority:** Medium
- **Related NC:** None
- **Resolution Target:** approved values recorded in `config/mdq_mcp_server.toml` for `mdq.sqlite`
- **Blocking:** None

#### NC-011

- **ID:** NC-011
- **Source File:** `db_09_mcp_dedup_and_execution_snapshot.md`
- **Section:** Reconciliation
- **Line Number:** 251
- **Question:** What counts as evidence that a write landed when the Audit Writer is unavailable,
  given that a ledger transition proves ledger state only?
- **Evidence:** `not_reconcilable` and `reconciler_failed` are control codes in
  `scripts/shared/mcp_call_state_contract.py` with no audit-side rule behind them. The only
  implemented evidence rule is the CI/CD reconciler's outcome mapping in
  `scripts/mcp_servers/cicd/cicd_service_github_actions.py`, which answers for one tool. The audit
  read path exists and is the bounded query command stated by `docs/22_mcp/mcp_06_05_reading-audit-logs.md`,
  so a query can show the record a call appended, but no rule states what that record proves when the
  Writer was unavailable during the call.
- **Impact:** A reconciliation result is reported with codes whose conditions are undefined for the
  audit side, so a reader cannot tell what evidence a resolution requires for a Writer outage.
- **Required Action:** The maintainer defines the audit-side evidence rule for a Writer outage and
  records it in `db_10_audit_store.md`, which owns the event contract; the docs then state the rule
  and this entry is removed.
- **Status:** open
- **Assigned To:** maintainer
- **Last Reviewed:** 2026-12-06
- **Priority:** Medium
- **Related NC:** None
- **Resolution Target:** an audit-side evidence rule for a Writer outage recorded in `db_10_audit_store.md`
- **Blocking:** NC-012

#### NC-012

- **ID:** NC-012
- **Source File:** `mcp_02_03_audit-logging-and-errors.md`
- **Section:** Write outcomes
- **Line Number:** 126
- **Question:** What is the per-call operator step that resolves a no-auto-retry outcome, and what
  does it resolve against when the audit record for the call is missing?
- **Evidence:** The outcome table says `applied_audit_failed` is resolved by an operator. The operator
  runbook in `db_10_audit_store.md` resolves a store-shape mismatch by archive-and-recreate and names
  no per-call step; no code path changes a stored outcome, and the store is never rebuilt from a
  source.
- **Impact:** The doc names a resolution path that no document defines, so two operators can resolve
  the same call differently while the record is the only trace of what was decided.
- **Required Action:** The maintainer records the per-call operator resolution step in
  `db_10_audit_store.md`, which owns the runbook; this entry is removed once the step is written. The
  step depends on the evidence rule registered as `NC-011`.
- **Status:** open
- **Assigned To:** maintainer
- **Last Reviewed:** 2026-12-06
- **Priority:** Medium
- **Related NC:** NC-011
- **Resolution Target:** the per-call operator resolution step for a no-auto-retry outcome recorded in `db_10_audit_store.md`
- **Blocking:** None

#### NC-013

- **ID:** NC-013
- **Source File:** `agent_11_01_memory-overview-and-modes.md`
- **Section:** Known Limitations / Unresolved Issues
- **Line Number:** 121
- **Question:** What is the approved value of the Episodic retention recurrence step, and who approves it?
- **Evidence:** `memory_episodic_retention_recurrence_step` is `0` in `config/agent.toml` (no extension), with a comment that
  calls the candidate value unapproved; `scripts/db/episodic_retention.py` applies it. No owner decision is recorded in the
  repository.
- **Impact:** A recurring event is protected for no extra days until a value is approved, so the retention behavior for
  recurring failures stays at its neutral default.
- **Required Action:** The maintainer approves a value and records the approver; after approval, the configuration default and
  its validator are updated by the owner of the Memory contract work, and this entry is removed.
- **Status:** open
- **Assigned To:** maintainer
- **Last Reviewed:** 2026-12-08
- **Priority:** Medium
- **Related NC:** NC-014
- **Resolution Target:** the recurrence step value and its approver are recorded and the configuration default matches
- **Blocking:** None

#### NC-014

- **ID:** NC-014
- **Source File:** `agent_11_01_memory-overview-and-modes.md`
- **Section:** Known Limitations / Unresolved Issues
- **Line Number:** 121
- **Question:** Is a scheduled Episodic retention cadence required, and if so who approves it and at what interval?
- **Evidence:** The only maintenance invocation is the operator command path: `scripts/agent/commands/db_session_ops.py` calls
  `run_retention` of `scripts/agent/services/db_maintenance_service.py`. No scheduler exists, and
  `scripts/agent/services/retention_scheduler.py` and `scripts/agent/services/memory_services.py` are absent.
- **Impact:** Retention runs only when an operator invokes it, so Episodic events beyond their period persist until then;
  whether that is acceptable is undecided.
- **Required Action:** The maintainer decides whether a scheduled cadence is required; if so the decision, its interval and its
  approver are recorded, and the scheduler is planned as its own work item. This entry is removed once the decision is recorded.
- **Status:** open
- **Assigned To:** maintainer
- **Last Reviewed:** 2026-12-08
- **Priority:** Medium
- **Related NC:** NC-013
- **Resolution Target:** the cadence requirement is decided and recorded
- **Blocking:** None

#### NC-015

- **ID:** NC-015
- **Source File:** `governance_01_documentation-policy.md`
- **Section:** ADR Acceptance Evidence Standard
- **Line Number:** 293
- **Question:** Which original instruction approved each of ADR-001, ADR-002, ADR-004, ADR-005, ADR-006, ADR-007, ADR-008, ADR-009, ADR-010, ADR-012, ADR-013, and ADR-014?
- **Evidence:** The base `### Approval Record` of each of these ADRs states a task-level approval decision with the approval date `Not recorded` and cites only the ADR Acceptance Evidence Standard, which is the rule and not an instruction. ADR-003, ADR-015, ADR-016, ADR-017, and ADR-018 carry a dated record; whether those trace to an original instruction beyond their record text cannot be verified from the repository.
- **Impact:** All of these approvals stay valid by grandfathering (ADR Acceptance Evidence Standard), but their instruction and date cannot be audited.
- **Required Action:** The maintainer states or confirms the instruction and date for each ADR; the implementer writes no approval text and creates no evidence. This entry is removed once each ADR records the confirmed approval through an approved change.
- **Status:** open
- **Assigned To:** maintainer
- **Last Reviewed:** 2026-12-09
- **Priority:** Low
- **Related NC:** None
- **Resolution Target:** a dated record or an explicit confirmation in each listed ADR, recorded through an approved change
- **Blocking:** None

#### NC-016

- **ID:** NC-016
- **Source File:** `mcp_05_02_auth-profiles-and-sandboxing.md`
- **Section:** Sandbox Argument Contract (shell-mcp)
- **Line Number:** 80
- **Question:** Which Firejail version is the policy for the production host, i.e. what value should the contract's declared minimum supported version carry?
- **Evidence:** `scripts/mcp_servers/shell/shell_sandbox_contract.py` declares the version policy with no value, and no version is recorded anywhere in the repository. The probe host's observed version is a host fact, not a policy, and `AC-10` forbids copying a deployed version into the design documents.
- **Impact:** the startup path can compare an observed version only when a value exists, so the version requirement stays reported as unobserved; the option and support sets are the parts of the contract that are currently decidable.
- **Required Action:** the maintainer states the version value or records that no version policy applies; the implementer writes no value and creates no evidence, and both the document and the contract module change together once the value is confirmed.
- **Status:** open
- **Assigned To:** maintainer
- **Last Reviewed:** 2026-12-10
- **Priority:** Medium
- **Related NC:** None
- **Resolution Target:** the confirmed version recorded in `scripts/mcp_servers/shell/shell_sandbox_contract.py` and in `docs/22_mcp/mcp_05_02_auth-profiles-and-sandboxing.md` through an approved change
- **Blocking:** None

#### NC-017

- **ID:** NC-017
- **Source File:** `mcp_05_02_auth-profiles-and-sandboxing.md`
- **Section:** Sandbox Argument Contract (shell-mcp)
- **Line Number:** 82
- **Question:** Are the Linux capability settings that allow the no-root and identity-switching behavior defined anywhere for the deployed service?
- **Evidence:** no `setcap` call, `CAP_*` setting, or unit-file capability directive exists in the repository; the contract states the behavior as required and the integration module skips with a stated reason when the privilege cannot be observed.
- **Impact:** the privilege requirement is an operator precondition that no repository artifact can prove, so the isolation element it enables cannot be validated as enforced on a host where the operator has not granted it.
- **Required Action:** the maintainer confirms where the capability settings are defined, or records that they are an operator-provided precondition with no repository source; no setting is invented here.
- **Status:** open
- **Assigned To:** maintainer
- **Last Reviewed:** 2026-12-10
- **Priority:** Medium
- **Related NC:** None
- **Resolution Target:** the confirmed setting recorded in the deployment document, or an explicit record that the privilege is operator-provided
- **Blocking:** None

#### NC-018

- **ID:** NC-018
- **Source File:** `mcp_05_02_auth-profiles-and-sandboxing.md`
- **Section:** Sandbox Argument Contract (shell-mcp)
- **Line Number:** 76
- **Question:** Which mechanism implements host-path isolation inside the sandbox?
- **Evidence:** the contract names the isolated host paths as requirements and carries no mechanism argument, because the candidate mechanisms are profile-based blacklist, `--bind`, and Landlock, and the choice depends on the unconfirmed runtime support for the read-only root; the profile-style exclusion argument is rejected on the probe host.
- **Impact:** the requirement is stated without an executable mechanism, so no test can assert that a host path is hidden until the mechanism is chosen; the choice must not be made by which mechanism makes a test pass.
- **Required Action:** the maintainer confirms the mechanism on the production kernel; the contract then carries the argument group for the confirmed mechanism, and the document states it. No mechanism is assumed here.
- **Status:** open
- **Assigned To:** maintainer
- **Last Reviewed:** 2026-12-10
- **Priority:** Medium
- **Related NC:** None
- **Resolution Target:** the confirmed mechanism recorded in `scripts/mcp_servers/shell/shell_sandbox_contract.py` and in `docs/22_mcp/mcp_05_02_auth-profiles-and-sandboxing.md` through an approved change
- **Blocking:** None

#### NC-019

- **ID:** NC-019
- **Source File:** `mcp_06_13_pre-production-fail-open-checklist.md`
- **Section:** Shell Readiness Recovery
- **Line Number:** 51
- **Question:** Which service unit manages the shell service on the production host?
- **Evidence:** no unit file exists in the repository; the checklist states the requirement and the watchdog note names external process monitoring as the liveness mechanism, but no artifact records the unit that manages the service.
- **Impact:** the recovery item for a crashed service cannot name the unit it restarts, so the operator dependency stays unverified and no repository path can be stated for it.
- **Required Action:** the maintainer confirms the service unit or records that the service is managed by an operator-owned mechanism outside the repository; no unit file is invented here.
- **Status:** open
- **Assigned To:** maintainer
- **Last Reviewed:** 2026-12-10
- **Priority:** Medium
- **Related NC:** None
- **Resolution Target:** the confirmed unit recorded in `docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md` or the deployment document through an approved change
- **Blocking:** None

#### NC-020

- **ID:** NC-020
- **Source File:** `mcp_06_13_pre-production-fail-open-checklist.md`
- **Section:** Shell Readiness Recovery
- **Line Number:** 52
- **Question:** Does the production kernel provide the Landlock runtime support that the host-path isolation mechanism depends on?
- **Evidence:** the contract declares no value for Landlock support, no host is recorded in the repository, and the choice of the isolation mechanism (NC-018) depends on whether the kernel provides it.
- **Impact:** while support is unconfirmed the host-path requirement stays stated without an executable mechanism, so no recovery item can name a mechanism as enforced.
- **Required Action:** the maintainer confirms the kernel support on the production host; the mechanism decision (NC-018) then applies, and no host value is copied into the document.
- **Status:** open
- **Assigned To:** maintainer
- **Last Reviewed:** 2026-12-10
- **Priority:** Medium
- **Related NC:** NC-018
- **Resolution Target:** the confirmed support recorded in `docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md` through an approved change
- **Blocking:** None

## Part 3: Canonical Source Conflict

### Purpose

An inventory of active canonical source conflicts, so conflicting claims are tracked rather than silently accepted.

### Entry Template

Each active Canonical Source Conflict entry must contain these 13 fields: ID, Decision target, Claim type, Canonical source, Conflicting source or evidence, Conflict category, Impact, Severity (`High`/`Medium`/`Low`), Blocking status (`Blocking`/`Non-blocking`), Required action, Owner, Validation evidence, Status.

### Status Values

- **open** — Conflict acknowledged but not yet investigated
- **investigating** — Investigation underway

An item is removed from this active inventory once it is resolved (exactly one normative source remains and validation evidence confirms the conflict is closed) or no longer applies to the current system; it is not retained here with a closed-out status.

### Active Items

No active Canonical Source Conflict items remain.

## Part 4: Configuration Drift

### Purpose

An inventory of discrepancies between deployed and approved operational values.

### Entry Template

Each active Configuration Drift entry must contain these 6 fields: ID, Decision target, Deployed value description, Approved operational value description, Severity, Status.

### Status Values

- **open** — Drift acknowledged but not yet investigated
- **investigating** — Investigation underway

An item is removed from this active inventory once it is resolved (deployed and approved values agree, or the approved value has been formally changed) or no longer applies to the current system; it is not retained here with a closed-out status.

### Active Items

No active Configuration Drift items remain.

## Part 5: ADR Approval Ledger

### Purpose

A register of ADR decision-text changes that are written into an ADR but still await the maintainer's approval, so pending approvals are tracked and cited instead of being treated as approved.

### Entry Fields

Each entry MUST contain these six fields: ID, ADR, Decision, Approver, Date, Scope.

### Rules

- An entry ID is `AAL-NNN` (three digits, ascending). An ADR's `Current Decision Approval (pending)` bullet MUST cite its entry ID, and every cited ID MUST have an entry here (`tools/check_adr_structure.py`).
- Approver and Date stay `Not recorded` until the maintainer states them. An implementer MUST NOT write approval text or an entry for a past approval.
- An entry is removed once its approval is recorded in the ADR's `### Approval Record`, in the minimal form of the ADR Acceptance Evidence Standard of `governance_01`, or the pending change is reverted.

### Active Items

#### AAL-021

- **ID:** AAL-021
- **ADR:** ADR-003
- **Decision:** Drift validation aborts startup (severity wording of Decision Detail #15 corrected)
- **Approver:** Not recorded
- **Date:** Not recorded
- **Scope:** Decision Detail #15

#### AAL-022

- **ID:** AAL-022
- **ADR:** ADR-003
- **Decision:** Security Posture exclusion from RuntimeToolRegistry and its startup consequence
- **Approver:** Not recorded
- **Date:** Not recorded
- **Scope:** Decision Detail #16

#### AAL-023

- **ID:** AAL-023
- **ADR:** ADR-003
- **Decision:** Dynamic health hints are advisory error metadata
- **Approver:** Not recorded
- **Date:** Not recorded
- **Scope:** Decision Detail #17

#### AAL-044

- **ID:** AAL-044
- **ADR:** ADR-008
- **Decision:** The four `audit.sqlite` cells of the Recovery Policy Matrix that this plan makes true: recovery source, manual restore, backup method, and physical integrity verification.
- **Approver:** Not recorded
- **Date:** Not recorded
- **Scope:** `audit.sqlite` column of the Recovery Policy Matrix

## Resolution Rules

The following resolution criteria apply across the parts of this document:

- Known Issue resolved only when implementation and design agree, or design is formally changed
- Configuration Drift resolved only when deployed and approved values agree, or approved value is formally changed
- Needs Confirmation removed only after evidence establishes intent and the canonical source is updated
- Canonical Source Conflict resolved only when exactly one normative source remains registered
- Documentation correction complete only when validation shows no stale statement remains
- Evidence is required before any discrepancy is reclassified or removed; a documentation-only edit cannot close a design-vs-code conflict without implementation evidence

## Temporary Exception Process

Applies to any automated check finding classified `Warning` (not `Blocking`) in
`docs/00_governance/governance_04_documentation-checks.md`'s Governance Verification Matrix
and to `GV-017`'s removed-name reintroduction findings, which block a merge unless an
approved exception covers them. A `Warning`
finding does not block merge by itself, but leaving it neither fixed nor formally
excepted is not a complete review (see `docs/00_governance/governance_04_documentation-checks.md`
`### 20. Merge Condition Validation`).

### Exception Record Fields

A temporary exception records a **Reason** (why the finding is not fixed now), an **Owner** (the person who accepted it; not `Team` or `Unassigned`) and an **Expiration Date** (when it must be re-reviewed or fixed; an exception without one is not valid).

### Recording an Exception

Record the exception inline, next to the flagged line, as:

`<!-- exception: {rule-id} — {reason} — {owner} — expires {YYYY-MM-DD} -->`

An exception past its expiration date is treated as an unexplained finding (see
`docs/00_governance/governance_04_documentation-checks.md`
`### 20. Merge Condition Validation`) — not as still-covered.

## Non-Goals

Excluded topics:

- Resolving individual items — resolution requires separate investigation
- Modifying source documents during extraction — this document is read-only relative to sources
- Defining new evidence labels beyond those already established
- Changing the common template itself

## Keywords

- known issues
- needs confirmation
- inconsistencies
- template
- evidence labels
- resolution workflow
