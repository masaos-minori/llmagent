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
  - adr_02_05_008_db-six-sqlite-store-separation.md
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

#### MCP-001

- **ID:** MCP-001
- **Title:** ADR-004 overlay-only fail-open exception has no maintainer approval reference
- **Status**: open
- **Severity:** Medium
- **Area:** MCP
- **Type:** missing-documentation
- **Source:** `docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md` `## Exceptions`, retryable fail-open bullet
- **Owner:** Repository owner
- **First Found:** adrchk011 ADR approval governance re-verification
- **Target:** `docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md`
- **Related:** None
- **Summary:** For a retryable tool whose dedup store is unavailable, lost, or recreated, the shared MCP dispatcher proceeds overlay-only with a `store_error` marker instead of failing closed, and the ADR records no maintainer approval for this exception.
- **Current Description:** ADR-004 `## Exceptions` states a rationale and leaves the approval to a maintainer; the exception was added after the task-level approvals in `### Approval Record`, so none covers it.
- **Observed Implementation:** `scripts/mcp_servers/dispatch.py` degrades to the overlay when the durable store is unavailable, as the ADR describes.
- **Impact:** A relaxation of fail-closed handling stands without an approval record.
- **Recommended Action:** The maintainer states the approval and the ADR records it, or the exception is removed; no approval is written here.
- **Resolution Target:** maintainer approval in the ADR-004 `### Approval Record`, or removal of the exception

#### MCP-002

- **ID:** MCP-002
- **Title:** ADR-004 post-open warning-only exception has no maintainer approval reference
- **Status**: open
- **Severity:** Medium
- **Area:** MCP
- **Type:** missing-documentation
- **Source:** `docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md` `## Exceptions`, post-open write-failure bullet
- **Owner:** Repository owner
- **First Found:** adrchk011 ADR approval governance re-verification
- **Target:** `docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md`
- **Related:** MCP-001
- **Summary:** For a retryable tool, a failed dedup store write after a successful open is warning-only instead of fail-closed, and the ADR records no maintainer approval for this exception.
- **Current Description:** ADR-004 `## Exceptions` states a rationale and leaves the approval to a maintainer; the exception was added after the task-level approvals in `### Approval Record`, so none covers it.
- **Observed Implementation:** `scripts/shared/mcp_dedup.py` `_write()` and `scripts/mcp_servers/dispatch.py` `_store_op` degrade a failed write to the overlay, as the ADR describes.
- **Impact:** A relaxation of fail-closed handling stands without an approval record.
- **Recommended Action:** The maintainer states the approval and the ADR records it, or the exception is removed; no approval is written here.
- **Resolution Target:** maintainer approval in the ADR-004 `### Approval Record`, or removal of the exception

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
- **Related:** AAL-019, `registry/component_mandatoriness.yaml`
- **Summary:** All 10 registry entries carry `failure_category: safety-integrity`, while ADR-004 Decision Group 2 item 7 lists unavailability of an MCP server among availability failures; whether the field should follow item 7 has no recorded decision.
- **Current Description:** ADR-004 Decision Group 7 records the repository owner instruction of 2026-11-10 (option B) that every registry component is classified `required`, and the registry rationale cites it; item 10's criteria decide only a non-mandatory classification (item 12 forbids assuming one). The `failure_category` values were not part of that instruction.
- **Observed Implementation:** every server is classified `required` with `startup_consequence: abort_startup` and `failure_category: safety-integrity`; the startup outcome is abort either way (item 8), so the field affects classification wording, not behavior. Item 7's own classification of RAG derived-index results awaits approval as AAL-019.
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
- **Title:** Agent memory code still implements the old Semantic/Episodic model and memory JSONL
- **Status**: open
- **Severity:** Medium
- **Area:** Shared/DB
- **Type:** document-code-mismatch
- **Source:** `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`
- **Owner:** Repository owner
- **First Found:** adrdoc001 ADR-006 and ADR-008 amendment
- **Target:** `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`
- **Related:** Approval Record in `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` (approved 2026-11-24; previously AAL-039)
- **Summary:** ADR-008 no longer permits Semantic Memory, memory JSONL, pin state, manual memory writes, or /memory data (INV-20 to INV-22), and the code still implements them across four coupled layers: the session schema and storage services (6 files under `scripts/db/`), the Agent memory modules (25 `.py` modules under `scripts/agent/memory/`, 16 of them referencing `pinned` or the `semantic` type), the configuration keys and builders (4 files), and the `/memory` command path (7 files). The layers are one cutover: removing part of them leaves a half-retired surface, and Decision Detail 27 blocks the destructive removal until the decisions it names are recorded in the ADR Approval Record.
- **Current Description:** ADR-008 Decision Detail 24 defines Repository Context and Episodic Memory as the only memory model (`docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:140`). Decision Detail 23 is the retention rule that state-aware retention replaces: age alone never authorizes deletion (`docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:139`). Decision Detail 27 is the gate: destructive implementation does not start until every required decision is recorded in the ADR Approval Record (`docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:143`, Approval Record `:425`).
- **Observed Implementation:** Session schema and storage services (6 files): `scripts/db/schema_sql.py` declares `memories` (`:100-118`), `memories_fts` (`:119-124`), `memory_links` (`:125-129`), and `memories_vec` (`:142-146`), with the `semantic` alternative of the `memory_type` CHECK (`:102`) and the `pinned` column (`:115`); `scripts/db/store_impl.py`, `scripts/db/store_protocols.py`, `scripts/db/maintenance.py`, `scripts/db/session_consistency.py`, and `scripts/db/__init__.py` maintain that shape. Agent memory modules (25 `.py` modules under `scripts/agent/memory/`, 16 referencing `pinned` or the `semantic` type): `jsonl_store.py`, `import_ops.py`, `pin_ops.py`, `config_path.py`, and `rebuild_ops.py` implement only the retired surface, and `scripts/agent/factory.py:46,202,212,274-278` builds a `JsonlMemoryStore` from `memory_jsonl_dir`. Configuration keys and builders (4 files): `config/agent.toml:90,100,101` (`memory_jsonl_dir`, `memory_retention_days`, `memory_max_pinned`), `scripts/agent/config_dataclasses.py:215,230,232`, `scripts/agent/config_section_builders.py:194,215-216,224,233-234`, and `scripts/agent/commands/cmd_config_display.py`. Command path (7 files): `scripts/agent/commands/command_defs_list.py:163-206` (`name="/memory"` at `:164`, handler `"_cmd_memory"` at `:167`) wired through `scripts/agent/commands/registry.py:17,36,61` to `cmd_memory.py`, `memory_data_ops.py`, `memory_rebuild_ops.py`, `memory_status.py`, and `enums.py`. Age-based purge: `scripts/db/store_impl.py:177-213` (`delete_memories_before`, `pinned = 0` guards at `:188,198`, deletions across `memories`, `memories_fts`, `memories_vec`, and `memory_links` at `:197-210`), `scripts/db/store_protocols.py:144-154,157-170` (`MemoryDeleteResult`, `MemoryDeleteStore`), and `scripts/db/maintenance.py:601-637` (`prune_old_memories`) each delete on elapsed age alone, which Decision Detail 23 (`docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:139`) forbids. `sqlite-vec` is still loaded into `session.sqlite` by default instead of only when Episodic Vector support is enabled (ADR-008 Decision Details 9 and 24).
- **Impact:** Operators can rely on memory JSONL as a recovery source that the ADR no longer recognizes, and the three age-purge sites delete memory rows on elapsed age alone, a retention behaviour Decision Detail 23 forbids; because the four layers are coupled, a partial removal leaves commands, configuration keys, and DDL that report a retired surface as still available.
- **Recommended Action:** amem003 decides the canonical Episodic shape and the `memory_links` disposition, and amem008 carries the cutover that removes the four layers in one commit, including the three age-deletion sites; `tests/tools/test_legacy_memory_surface_inventory.py` enumerates the surface and fails when a legacy memory path appears outside the recorded inventory, so a partial removal cannot pass CI. The cutover waits for Decision Detail 27, and this entry is removed when the layers are gone.
- **Resolution Target:** code matches Decision Detail 24 and INV-20 to INV-22 are verified

#### SHARED-004

- **ID:** SHARED-004
- **Title:** Episodic retention is not implemented
- **Status**: open
- **Severity:** Medium
- **Area:** Shared/DB
- **Type:** document-code-mismatch
- **Source:** `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`
- **Owner:** Repository owner
- **First Found:** adrdoc001 ADR-006 and ADR-008 amendment
- **Target:** `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`
- **Related:** Approval Record in `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` (approved 2026-11-24; previously AAL-039)
- **Summary:** State-aware Episodic Memory retention (ADR-008 Decision Details 23 and 24, INV-21) is implemented and tested; the memory-model scope of the same invariant stays open.
- **Current Description:** ADR-008 states that Episodic retention is state-aware and that age alone never authorizes deletion. The Title records the state at First Found; the implementation and its contract test now exist, so only the memory-model scope of INV-21 remains open.
- **Observed Implementation:** `scripts/db/episodic_retention.py` implements the state-aware selection and the bounded delete, and `tests/db/test_episodic_retention.py` asserts protection precedence, relation protection, fail-closed unmapped types, the batch and per-cycle bounds, and post-run consistency. `docs/10_adr/adr_01_index.md` records INV-21 as Partial for that reason.
- **Impact:** The state-aware rule is verified for the retention half of INV-21; the unverified scope is that Episodic Memory tables exist only in `session.sqlite` and that recovery happens only from a verified SQLite backup.
- **Recommended Action:** Verify the memory-model scope of INV-21 under SHARED-003; the retention half is implemented and tested, so this entry is removed once that scope is verified.
- **Resolution Target:** the retention behavior is implemented and INV-21 is verified

#### SHARED-005

- **ID:** SHARED-005
- **Title:** Episodic retention configuration is not defined
- **Status**: open
- **Severity:** Medium
- **Area:** Shared/DB
- **Type:** document-code-mismatch
- **Source:** `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`
- **Owner:** Repository owner
- **First Found:** adrdoc001 ADR-006 and ADR-008 amendment
- **Target:** `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`
- **Related:** Approval Record in `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` (approved 2026-11-24; previously AAL-039); NC-005 (the undecided recurrence step value)
- **Summary:** The retention periods per Episodic event type and their defaults are approved configuration; the recurrence step value remains undecided (NC-005).
- **Current Description:** ADR-008 delegates retention periods and defaults to the Agent Memory specification, which owns them; the approved values are read from `config/agent.toml`, which is the canonical source for the numbers. The recurrence step value is not approved and is tracked by NC-005.
- **Observed Implementation:** The five keys exist in `config/agent.toml` and the Memory configuration dataclass, with registry entries and validators in `scripts/agent/services/config_field_registry.py` and `scripts/agent/services/config_validators.py`; `tests/agent/_config_test_defaults.py` pins the approved values and `tests/agent/test_config_dataclasses.py` asserts them.
- **Impact:** An operator can set and read an Episodic retention period; only the recurrence step value is still open as a decision.
- **Recommended Action:** Maintainer decides the recurrence step value recorded in NC-005; the periods and defaults are already approved, so this entry is removed once that decision is recorded.
- **Resolution Target:** the values are approved in the Agent Memory specification and the keys exist, and the recurrence step value is decided

#### SHARED-006

- **ID:** SHARED-006
- **Title:** Capacity policy for the five non-EventBus stores is implemented; the numeric thresholds remain unconfirmed
- **Status**: open
- **Severity:** Medium
- **Area:** Shared/DB
- **Type:** document-code-mismatch
- **Source:** `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`
- **Owner:** Repository owner
- **First Found:** adrdoc001 ADR-006 and ADR-008 amendment
- **Target:** `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`
- **Related:** Approval Record in `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` (approved 2026-11-24; previously AAL-039); NC-006 to NC-010 (the unconfirmed capacity values in the five configuration files)
- **Summary:** The capacity vocabulary and the per-store policy for the five non-EventBus stores are implemented and documented; what remains open is the confirmation of the numeric thresholds, which no configuration file supplies.
- **Current Description:** ADR-008 requires configuration-managed thresholds and, per store, warning, critical, write-admission, readiness, and operator-recovery behavior. The owners are: `config/agent.toml` for `session.sqlite` and `workflow.sqlite`, `config/ingester.toml` for `rag.sqlite` with validated copies in `config/crawler.toml` and `config/rag_pipeline_mcp_server.toml`, `config/mdq_mcp_server.toml` for `mdq.sqlite`, and the `[dedup]` table in each `config/*_mcp_server.toml` for `mcp_dedup.sqlite` (ten identical copies, the one store with no single owner file). Metric names, units, the severity direction, classification, and the revalidation rule are the shared vocabulary recorded in `docs/40_shared/shared_01_overview.md` and the monitoring specification `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md`; `eventbus.sqlite` keeps the vocabulary documented by ADR-006 INV-22.
- **Observed Implementation:** `scripts/shared/capacity_metrics.py` defines the metric names, the canonical units, the severity direction, `classify()`, and the revalidation state; `scripts/db/config.py` carries the typed thresholds and the store-to-path map, and reads no configuration file itself. Write admission sits at the owning write paths (`scripts/agent/session_persister.py`, `scripts/agent/memory/write_ops.py`, `scripts/agent/workflow/task_ops.py`, `scripts/rag/ingestion/ingester.py`, `scripts/mcp_servers/mdq/mdq_service.py`), readiness is reported through `scripts/mcp_servers/health_response.py` and `scripts/mcp_servers/mdq/health_check.py`, and `scripts/shared/mcp_dedup_metrics.py` stays report-only with no defaults. No configuration file carries a value, so every capacity key resolves to `None`, which assigns no level. Evidence: `tests/integration/test_capacity_policy_invariant.py::TestInvariantPerOwningPath`, seven cases, one per store path, passing; the unit tests in `tests/shared/test_capacity_metrics.py` assert `None` resolution and the direction rule only.
- **Impact:** With no configured pair a store reports no level, so the invariant cannot fire in production; the behavior is verified only against thresholds supplied explicitly by a test or an operator.
- **Recommended Action:** The maintainer confirms the numeric values registered as NC-006 to NC-010 and writes them into the owning configuration files; the copies must then equal the owner, and this entry is removed once the values are confirmed.
- **Resolution Target:** the numeric thresholds are confirmed and recorded in the owning configuration file for each store

#### SHARED-007

- **ID:** SHARED-007
- **Title:** The failure contract when mandatory input exceeds the context budget is not defined
- **Status**: open
- **Severity:** Medium
- **Area:** Shared/DB
- **Type:** document-code-mismatch
- **Source:** `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`
- **Owner:** Repository owner
- **First Found:** adrdoc001 ADR-006 and ADR-008 amendment
- **Target:** `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`
- **Related:** Approval Record in `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` (approved 2026-11-24; previously AAL-039)
- **Summary:** The Agent Memory and context-budget specifications leave the failure behavior undefined when mandatory Repository Context and other mandatory input exceed the context limit.
- **Current Description:** The documents state that mandatory canonical Repository Context is never silently removed.
- **Observed Implementation:** No overflow failure behavior is defined or implemented.
- **Impact:** A turn whose mandatory input exceeds the limit has no specified outcome.
- **Recommended Action:** Maintainer decides the failure contract and the specifications are updated; then this entry is removed.
- **Resolution Target:** the failure contract is approved, documented, and tested

#### SHARED-008

- **ID:** SHARED-008
- **Title:** The Agent reads `config/tool_catalog.toml` outside `ConfigLoader`, predating Decision 1
- **Status**: open
- **Severity:** Low
- **Area:** Shared/DB
- **Type:** document-code-mismatch
- **Source:** `docs/10_adr/adr_02_01_002_platform-config-isolation.md` `## Known Deviations` bullet
- **Owner:** Repository owner
- **First Found:** mcpai012 documentation sweep
- **Target:** `docs/10_adr/adr_02_01_002_platform-config-isolation.md`
- **Related:** None
- **Summary:** Decision 1 and Decision 10 state that the Agent reads only `config/agent.toml`, but the Agent process also reads `config/tool_catalog.toml` at runtime through `scripts/shared/tool_catalog.py`, outside `ConfigLoader`.
- **Current Description:** The ADR records the catalog as a static ownership/capability registry read as data rather than a process configuration file, and registers the difference in Known Deviations.
- **Observed Implementation:** `scripts/shared/tool_catalog.py` reads the file with `tomllib` directly, so no `ConfigPermissionError` check runs for it. Call sites: `scripts/agent/startup_mcp_starter.py:248`, `scripts/agent/http_lifecycle.py:355`, `scripts/agent/services/mcp_health.py:259`, `scripts/agent/services/mcp_tool_discovery.py:169`.
- **Impact:** The per-process file-ownership contract has one unapproved exception, and no test pins the single-reader contract.
- **Recommended Action:** Maintainer decides whether Decision 1 and Decision 10 are amended to name the catalog exception or the reader is brought under `ConfigLoader`; then this entry is removed.
- **Resolution Target:** the exception is approved and documented, and the single-reader contract is either tested or this entry is closed

#### SHARED-009

- **ID:** SHARED-009
- **Title:** The Audit Writer and `audit.sqlite` are not implemented
- **Status**: open
- **Severity:** Medium
- **Area:** Shared/DB
- **Type:** document-code-mismatch
- **Source:** `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md`
- **Owner:** Repository owner
- **First Found:** ADR-018 approval
- **Target:** `docs/41_db/db_10_audit_store.md`
- **Related:** None
- **Summary:** ADR-018 requires one Audit Writer as the only writer of `audit.sqlite`.
- **Current Description:** The approved decision set is design only.
- **Observed Implementation:** Audit records are still JSON lines; no Writer or store exists.
- **Impact:** Audit evidence stays in JSON lines.
- **Recommended Action:** Implement it, then remove this entry.
- **Resolution Target:** the Writer and store exist per ADR-018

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

#### NC-001

- **ID:** NC-001
- **Source File:** `adr_02_01_004_platform-environment-failure-handling-policy.md`
- **Section:** Decision > Group 1 (Registered exception, empty `path_denylist`)
- **Line Number:** 67
- **Question:** Why is an empty `path_denylist` on the GitHub server permitted as the only empty-safety-list relaxation when every other boundary control is fail-closed?
- **Evidence:** The ADR-004 Group 1 exception record (PENDING placeholder); `config/github_mcp_server.toml` ships `path_denylist = []`; config build accepts it while `allowed_root` and `protected_branches` are rejected when empty.
- **Impact:** A maintainer-declared exception without a written rationale weakens the ADR's auditability; the exception stands until the rationale is supplied or the exception is removed.
- **Required Action:** The maintainer writes the rationale into the ADR-004 Group 1 exception record; the implementer does not write it. Remove the inline marker only when the rationale text is supplied.
- **Status:** open
- **Assigned To:** maintainer
- **Last Reviewed:** 2026-11-10
- **Priority:** High
- **Related NC:** None
- **Resolution Target:** rationale text in the ADR-004 Group 1 exception record
- **Blocking:** None

#### NC-002

- **ID:** NC-002
- **Source File:** `adr_02_01_004_platform-environment-failure-handling-policy.md`
- **Section:** Decision > Group 2 (item 7, RAG derived-index results)
- **Line Number:** 73
- **Question:** Can every function that the RAG derived-index results affect be safely disabled while the RAG search path stays available, as Decision Group 2 item 8 requires for continuing startup after an availability failure?
- **Evidence:** The startup check reports Degraded findings, a failed check, and a timed-out check as warnings and startup continues; the RAG search path is not disabled on those results.
- **Impact:** The conditions of item 8 are not shown to hold for the classification of these results as availability failures.
- **Required Action:** The maintainer writes the justification into ADR-004 Decision Group 2 item 7 or reverses the classification; the implementer does not write it. Remove the inline marker only when the justification text is supplied.
- **Status:** open
- **Assigned To:** maintainer
- **Last Reviewed:** 2026-11-18
- **Priority:** High
- **Related NC:** None
- **Resolution Target:** justification text in ADR-004 Decision Group 2 item 7
- **Blocking:** None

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

#### NC-004

- **ID:** NC-004
- **Source File:** `mcp_06_10_health-reasons-and-error-kinds.md`
- **Section:** Audit Boundary And Query Delegation
- **Line Number:** 231
- **Question:** Which source becomes the canonical audit query interface once audit data moves from the JSON-lines audit log to `audit.sqlite` (approved 2026-12-03).
- **Evidence:** `scripts/agent/factory.py` (`_build_audit_logger()`) still writes JSON-lines records to the file named by `audit_log_file`; `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md` states the `audit.sqlite` domain is describable only once approved; no `audit.sqlite` code path exists, and the open audit issues `auditsql001`/`auditsql005` are unresolved. The permission convention and fail-closed availability decisions are recorded in ADR-018.
- **Impact:** Until resolved, the health document delegates audit query guidance to `docs/22_mcp/mcp_06_05_reading-audit-logs.md` by reference and documents no SQLite query interface; a reader could otherwise treat a not-yet-implemented store as current behavior.
- **Required Action:** Decide the audit query interface, then re-run `rg -n 'audit\.log' docs/` after the audit issues close and point the delegated reference at the approved schema.
- **Status:** open
- **Assigned To:** maintainer
- **Last Reviewed:** 2026-12-03
- **Priority:** Medium
- **Related NC:** None
- **Resolution Target:** the audit query interface is decided and the delegated reference points at the approved schema
- **Blocking:** None

#### NC-005

- **ID:** NC-005
- **Source File:** `db_10_audit_store.md`
- **Section:** Stream choice
- **Line Number:** 126
- **Question:** Whether the audit hash-chain stream is one stream per `service_instance_id` or a single global stream.
- **Evidence:** No owner decision is recorded in the repository; the issue lists the stream choice as open, and `scripts/audit_store/ddl.py` builds the stream-head shape on the per-instance assumption recorded in `docs/41_db/db_10_audit_store.md`.
- **Impact:** A reader could treat the per-instance assumption as settled; a change of granularity moves the stream-head shape and the chain-continuation rule for a restarted instance.
- **Required Action:** The owner decides the stream granularity, the doc records the decision, and the assumption wording is removed.
- **Status:** open
- **Assigned To:** maintainer
- **Last Reviewed:** 2026-12-03
- **Priority:** Medium
- **Related NC:** None
- **Resolution Target:** the stream granularity is decided and recorded in `docs/41_db/db_10_audit_store.md`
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
- An entry is removed once its approval is recorded in the ADR's `### Approval Record` or the pending change is reverted.

### Active Items

#### AAL-003

- **ID:** AAL-003
- **ADR:** ADR-004
- **Decision:** INV-14 verification text citing the startup-abort and registry tests
- **Approver:** Not recorded
- **Date:** Not recorded
- **Scope:** INV-14 verification text

#### AAL-004

- **ID:** AAL-004
- **ADR:** ADR-005
- **Decision:** Decision 10 remediation, Decision 11 helper sentence, startup-check bullet reword
- **Approver:** Not recorded
- **Date:** Not recorded
- **Scope:** Decisions 10 and 11, Fail-Open or Degraded Conditions

#### AAL-005

- **ID:** AAL-005
- **ADR:** ADR-005
- **Decision:** Decision 8 and the `rebuild_fts()` note reference ADR-009
- **Approver:** Not recorded
- **Date:** Not recorded
- **Scope:** Decision 8, Implementation Notes

#### AAL-006

- **ID:** AAL-006
- **ADR:** ADR-006
- **Decision:** `dlq_outbox` promotion record added to Scope and Data Ownership
- **Approver:** Not recorded
- **Date:** Not recorded
- **Scope:** Scope, Data Ownership

#### AAL-007

- **ID:** AAL-007
- **ADR:** ADR-006
- **Decision:** Replay Contract (`/replay` Operator-only, `/subscribe` start order)
- **Approver:** masaos-minori (repository owner)
- **Date:** 2026-11-29 (backfill; the approval was granted through task `memo-issue.md` with the ADR-006 retention and replay principles and is recorded on this date)
- **Scope:** Replay Contract

#### AAL-008

- **ID:** AAL-008
- **ADR:** ADR-006
- **Decision:** INV-13 wording, INV-04, INV-06, and INV-07 verification re-mapping, requeue error text
- **Approver:** Not recorded
- **Date:** Not recorded
- **Scope:** INV-04, INV-06, INV-07, INV-13

#### AAL-009

- **ID:** AAL-009
- **ADR:** ADR-006
- **Decision:** ADR-008 added to related ADRs; INV-15 states ADR-006 owns loopback binding
- **Approver:** Not recorded
- **Date:** Not recorded
- **Scope:** Front matter `related`, Related ADRs, INV-15

#### AAL-010

- **ID:** AAL-010
- **ADR:** ADR-008
- **Decision:** `dlq_outbox` named among the `eventbus.sqlite` contents
- **Approver:** Not recorded
- **Date:** Not recorded
- **Scope:** Decision Detail 4

#### AAL-011

- **ID:** AAL-011
- **ADR:** ADR-008
- **Decision:** `rag-pipeline-mcp` appended to the Target components
- **Approver:** Not recorded
- **Date:** Not recorded
- **Scope:** Target components

#### AAL-012

- **ID:** AAL-012
- **ADR:** ADR-009
- **Decision:** INV-09 folded into INV-04; Failure Conditions relabel and reword
- **Approver:** Not recorded
- **Date:** Not recorded
- **Scope:** INV-04, INV-09, Failure Conditions

#### AAL-014

- **ID:** AAL-014
- **ADR:** ADR-012
- **Decision:** Safe exception (`dry_run`) and Detached HEAD policy
- **Approver:** Not recorded
- **Date:** Not recorded
- **Scope:** Decision Detail 5

#### AAL-015

- **ID:** AAL-015
- **ADR:** ADR-012
- **Decision:** Stages 1 to 3 (path validation, write guard, authorization)
- **Approver:** Not recorded
- **Date:** Not recorded
- **Scope:** Decision Detail 9

#### AAL-017

- **ID:** AAL-017
- **ADR:** ADR-015
- **Decision:** Manifest status correction; `agent_08_04` added to the generated-document list
- **Approver:** Not recorded
- **Date:** Not recorded
- **Scope:** Manifest status, generated-document list

#### AAL-019

- **ID:** AAL-019
- **ADR:** ADR-004
- **Decision:** RAG derived-index results classified as availability failures
- **Approver:** Not recorded
- **Date:** Not recorded
- **Scope:** Decision Group 2 item 7

#### AAL-020

- **ID:** AAL-020
- **ADR:** ADR-005
- **Decision:** The startup classification of the consistency check results is owned by ADR-004
- **Approver:** Not recorded
- **Date:** Not recorded
- **Scope:** Fail-Open or Degraded Conditions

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

#### AAL-028

- **ID:** AAL-028
- **ADR:** ADR-008
- **Decision:** INV-04 names the dlq_outbox durable promotion record
- **Approver:** Not recorded
- **Date:** Not recorded
- **Scope:** INV-04

#### AAL-029

- **ID:** AAL-029
- **ADR:** ADR-006
- **Decision:** No-loss statements hold under the ADR-008 schema-mismatch rule
- **Approver:** Not recorded
- **Date:** Not recorded
- **Scope:** Decision Detail 9, INV-07

#### AAL-037

- **ID:** AAL-037
- **ADR:** ADR-006
- **Decision:** Stating the start position of the At-Least-Once delivery guarantee as a start position the Consumer itself selected (`since_seq` greater than zero or a `Last-Event-ID` header)
- **Approver:** Not recorded
- **Date:** Not recorded
- **Scope:** Decision Detail 9 and INV-07 delivery-guarantee text

#### AAL-038

- **ID:** AAL-038
- **ADR:** ADR-015
- **Decision:** Attributing the `tools/generate_adr_authority.py` guard blocks cited by ADR-015's Scope to ADR-016 (Decision 6 and INV-03) instead of extending ADR-015 INV-01
- **Approver:** Not recorded
- **Date:** Not recorded
- **Scope:** ADR-015 Decision Scope attribution sentence, Related ADRs entry, and the Approval Record pending bullet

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
