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
  - adr_02_05_008_db-sqlite-store-separation.md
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

`First Found` names the activity that surfaced the issue (for example, a documentation review); it is not a date. `Related` is `None` or a comma-separated list of Known Issue IDs, Needs Confirmation IDs, and repository-relative file paths, with no explanatory text.

### Area Values

Overview, Deployment, RAG, MCP, Agent, EventBus, Shared/DB, Governance

### Review Cadence

Part 1 entries, Part 2 items, and "Proposed" ADRs are reviewed quarterly ([Maintenance Rules](governance_01_documentation-policy.md#maintenance-rules)).

### Active Items

Active Items follow an ordering convention: entries are grouped by ID-prefix (RAG-*, DESIGN-*, AGENT-*, MCP-*, DEPLOY-*, EVENTBUS-*, SHARED-*, CI-*), each group's entries in ascending numeric order.

#### MCP-001

- **ID:** MCP-001
- **Title:** The sandbox contract requires a read-only root but no mechanism enforces it
- **Status**: open
- **Severity:** Medium
- **Area:** MCP
- **Type:** document-code-mismatch
- **Source:** `docs/22_mcp/mcp_05_02_auth-profiles-and-sandboxing.md`
- **Owner:** Repository owner
- **First Found:** shellexec001 production-host isolation probe
- **Target:** `docs/10_adr/adr_02_03_022_mcp-shell-execution-permission-design.md`
- **Related:** NC-024, issues/20261226-233104_shellisolation001_sandbox-enforcement-mechanisms.md
- **Summary:** The contract names `read_only_root` as a required isolation element; the 2026-12-26 production-host probe found no enforcement mechanism behind it.
- **Current Description:** ADR-022 DD-03 relies only on probed elements and explicitly does not rely on the read-only root; ADR-022 DD-11 keeps permission settings outside the writable scope as the compensating guard.
- **Observed Implementation:** The probe (ADR-022 `## Verification`): a user-owned directory visible inside the sandboxed run and the private home were writable; writing the filesystem root failed on ownership inside and outside the sandbox alike; Landlock runtime support is confirmed absent on the production kernel.
- **Impact:** A reader of the contract can assume the root filesystem is read-only inside a sandboxed run when it is not; the ADR design is explicit about not relying on it, other consumers of the contract are not protected.
- **Recommended Action:** `shellisolation001` records the mechanism decision (a Firejail option combination or another enforcement path) with an executed integration case; the entry is removed when the element has enforced coverage or the contract's element list is formally revised.
- **Resolution Target:** the element has an enforced mechanism with executed integration coverage, or the contract's required-element list is revised

#### MCP-002

- **ID:** MCP-002
- **Title:** The sandbox contract requires Unix-socket isolation but a host socket stayed reachable
- **Status**: open
- **Severity:** Medium
- **Area:** MCP
- **Type:** document-code-mismatch
- **Source:** `docs/22_mcp/mcp_05_02_auth-profiles-and-sandboxing.md`
- **Owner:** Repository owner
- **First Found:** shellexec001 production-host isolation probe
- **Target:** `docs/10_adr/adr_02_03_022_mcp-shell-execution-permission-design.md`
- **Related:** NC-025, issues/20261226-233104_shellisolation001_sandbox-enforcement-mechanisms.md
- **Summary:** The contract names Unix-socket isolation as a required isolation element; the 2026-12-26 production-host probe found a host Unix socket reachable from inside the sandbox.
- **Current Description:** ADR-022 DD-03 does not rely on Unix-socket isolation; the element's enforcement is deferred to `shellisolation001`.
- **Observed Implementation:** The probe (ADR-022 `## Verification`): a Unix socket binded on the host under the operator's runtime directory (`$XDG_RUNTIME_DIR`) accepted a connect from inside the sandboxed run; the backend's network-namespace separation does not cover host filesystem-backed sockets.
- **Impact:** A sandboxed run can reach host services speaking over Unix sockets, so premises that a sandboxed run cannot reach local sockets are unenforced today.
- **Recommended Action:** `shellisolation001` records the mechanism decision (for example an unshared runtime directory for the sandboxed run) with an executed integration case; the entry is removed when the element has enforced coverage.
- **Resolution Target:** the element has an enforced mechanism with executed integration coverage

#### MCP-003

- **ID:** MCP-003
- **Title:** The sandbox contract requires an execution identity but no identity switch runs with the shipped settings
- **Status**: open
- **Severity:** Medium
- **Area:** MCP
- **Type:** document-code-mismatch
- **Source:** `docs/22_mcp/mcp_05_02_auth-profiles-and-sandboxing.md`
- **Owner:** Repository owner
- **First Found:** shellexec001 production-host isolation probe
- **Target:** `docs/10_adr/adr_02_03_022_mcp-shell-execution-permission-design.md`
- **Related:** NC-026, issues/20261226-233104_shellisolation001_sandbox-enforcement-mechanisms.md
- **Summary:** The contract names execution identity as a required isolation element; the 2026-12-26 production-host probe showed the sandboxed run keeps the caller's uid and gid.
- **Current Description:** ADR-022 DD-05 makes a dedicated non-root execution identity a precondition of the coding profile and records today's no-switch behavior as unmet; ADR-022 DD-03 does not rely on an identity switch.
- **Observed Implementation:** The probe (ADR-022 `## Verification`): with the shipped settings (`execution_user` empty, `--noroot`), uid, gid, and euid inside the run matched the caller's; `--noroot` drops privileges without switching identity. Identity switching needs operator-granted capabilities (the privilege precondition stated in `docs/22_mcp/mcp_05_02_auth-profiles-and-sandboxing.md`).
- **Impact:** A sandboxed run holds the shell-mcp service user's own filesystem reach as far as the enforced elements do not stop it, and the coding profile's enabling precondition stays unmet.
- **Recommended Action:** `shellisolation001` records the dedicated identity, its configuration, and the capability grants with an executed integration case that observes the switch; the entry is removed when the switch is observable in an executed test.
- **Resolution Target:** a dedicated execution identity is applied and observed in an executed integration test

#### MCP-004

- **ID:** MCP-004
- **Title:** The authorized working directory element has no declared mechanism group of its own
- **Status**: open
- **Severity:** Low
- **Area:** MCP
- **Type:** document-code-mismatch
- **Source:** `docs/22_mcp/mcp_05_02_auth-profiles-and-sandboxing.md`
- **Owner:** Repository owner
- **First Found:** shellexec001 production-host isolation probe
- **Target:** `docs/10_adr/adr_02_03_022_mcp-shell-execution-permission-design.md`
- **Related:** NC-027, issues/20261226-233104_shellisolation001_sandbox-enforcement-mechanisms.md
- **Summary:** The contract requires the authorized working directory to stay readable and writable but declares no mechanism group for it (`CWD_ARGS` is empty); the guarantee rests on argument absence.
- **Current Description:** ADR-022 DD-04 makes the target repository the authorized writable scope; the probe observed the element holds, so the design can use it while the mechanism gap stays recorded.
- **Observed Implementation:** The probe (ADR-022 `## Verification`): the run reported the requested directory as its working directory and a write inside it appeared on the host; `scripts/mcp_servers/shell/shell_sandbox_contract.py` declares the empty working-directory argument group, and no argument or test pins it against future change.
- **Impact:** A future contract change could restrict the working directory silently, breaking the CWD-scoped write rule the authorization model depends on.
- **Recommended Action:** `shellisolation001` records whether the element gains a declared mechanism or a test pinning the empty working-directory argument group; the entry is removed with that decision.
- **Resolution Target:** the element has a declared mechanism or a pinned invariant test guarding the empty working-directory argument group

#### SHARED-003

- **ID:** SHARED-003
- **Title:** The retired memory layers are removed and Episodic retention is implemented; the memory-model scope of INV-21 is not verified
- **Status**: open
- **Severity:** Medium
- **Area:** Shared/DB
- **Type:** document-code-mismatch
- **Source:** `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`
- **Owner:** Repository owner
- **First Found:** adrdoc001 ADR-006 and ADR-008 amendment
- **Target:** `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`
- **Related:** `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`
- **Summary:** ADR-008 does not permit the legacy Semantic Memory model, memory JSONL, pin state, manual memory writes, or `/memory` data (INV-20 to INV-22), and current code does not implement those four coupled layers. The `session` `vec0` enablement switch (Decision Details 9 and 24) is implemented by `DbConfig.session_vector_enabled`. State-aware Episodic Memory retention (Decision Details 23 and 24, INV-21) is implemented and tested. What this item keeps open is the memory-model scope of INV-21.
- **Current Description:** ADR-008 Decision Detail 24 defines Repository Context and Episodic Memory as the only memory model. Decision Detail 23 is the retention rule that state-aware retention replaces: age alone never authorizes deletion. Decision Detail 27 is the gate: destructive implementation does not start until every required decision is recorded in the ADR Approval Record, and the memory cutover commit `34e285b12` implements the decision that record covers.
- **Observed Implementation:** The four layers are historical record. `scripts/db/schema_sql.py` declares no memory table; its session group is the session, message, diagnostics, and Episodic tables. `scripts/agent/memory/` holds none of the JSONL, import, pin, rebuild, or count modules. `config/agent.toml` defines none of the historical memory keys. `/memory` is not in `_COMMANDS`, and `scripts/db/` defines no age-based memory delete, so age alone does not authorize deletion. The `session` `vec0` enablement switch is implemented by `DbConfig.session_vector_enabled` and pinned by `tests/db/test_session_vector_mode.py`. `scripts/db/episodic_retention.py` implements the state-aware selection and the bounded delete, and `tests/db/test_episodic_retention.py` asserts protection precedence, relation protection, fail-closed unmapped types, the batch and per-cycle bounds, and post-run consistency; `docs/10_adr/adr_01_index.md` records INV-21 as Partial for that reason.
- **Impact:** A reader can still treat the removed surface as available where documentation or a retained report field names it. The retention half of INV-21 is verified; the memory-model scope of INV-21 (Episodic Memory tables only in `session.sqlite`, recovery only from a verified SQLite backup) has no verifying test or record.
- **Recommended Action:** Verify the memory-model scope of INV-21 (Episodic Memory tables only in `session.sqlite`, recovery only from a verified SQLite backup). `tests/tools/test_removed_memory_surface_scan.py` is the evidence for the historical memory names: it asserts each name is absent from `scripts`, `config`, `deploy`, and `tools`. `docs/` stays outside the scan roots because documentation names the historical identifiers as historical record; `tools/check_docs_consistency.py` checks it. The memory-model scope of INV-21 is recorded as open in `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md` (`### Manual Review`, the canonical evidence record); this entry is removed once that scope is verified.
- **Resolution Target:** INV-20 to INV-22 are verified

#### SHARED-005

- **ID:** SHARED-005
- **Title:** Episodic retention recurrence step and execution cadence are not decided
- **Status**: open
- **Severity:** Medium
- **Area:** Shared/DB
- **Type:** document-code-mismatch
- **Source:** `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`
- **Owner:** Repository owner
- **First Found:** adrdoc001 ADR-006 and ADR-008 amendment
- **Target:** `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`
- **Related:** `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`, NC-013, NC-014
- **Summary:** The retention periods per Episodic event type and their defaults are approved configuration; the recurrence step value (NC-013) and the retention execution cadence (NC-014) remain undecided.
- **Current Description:** ADR-008 delegates retention periods and defaults to the Agent Memory specification, which owns them; the approved values are read from `config/agent.toml`, which is the canonical source for the numbers. The recurrence step value is not approved and is tracked by NC-013; whether a scheduled retention cadence is required is not decided and is tracked by NC-014.
- **Observed Implementation:** The five keys exist in `config/agent.toml` and the Memory configuration dataclass, with registry entries and validators in `scripts/agent/services/config_field_registry.py` and `scripts/agent/services/config_validators.py`; `tests/agent/_config_test_defaults.py` pins the approved values and `tests/agent/test_config_dataclasses.py` asserts them.
- **Impact:** An operator can set and read an Episodic retention period; only the recurrence step value and the execution cadence are still open as decisions.
- **Recommended Action:** Maintainer decides the items recorded in NC-013 and NC-014; the periods and defaults are already approved, so this entry is removed once those decisions are recorded.
- **Resolution Target:** the values are approved in the Agent Memory specification and the keys exist, and the recurrence step value and the execution cadence are decided

## Part 2: Needs Confirmation Inventory

### Purpose

An inventory of active "Needs confirmation" items, so unconfirmed statements are tracked rather than silently accepted as facts.

### Inventory Entry Fields

Each entry must contain these fifteen fields: ID, Source File, Section, Line Number, Question, Evidence, Impact, Required Action, Status, Assigned To, Last Reviewed, Priority, Related NC, Resolution Target, Blocking.

`Line Number` is the line of the cited statement inside the cited `Section`. Where an inline marker exists, it
is that marker's line; an inline marker is not required.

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

Search `docs/` for "Needs confirmation", populate fields from context, add sequential ID, never modify source documents (this document is read-only relative to them). `Source File` normally names a document under `docs/`; it may name a repository file outside `docs/` (for example under `rules/`) when the unconfirmed claim lives there.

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

#### NC-013

- **ID:** NC-013
- **Source File:** `agent_11_01_memory-overview-and-modes.md`
- **Section:** Known Limitations / Unresolved Issues
- **Line Number:** 119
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
- **Line Number:** 119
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
- **Line Number:** 276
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

#### NC-021

- **ID:** NC-021
- **Source File:** `shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md`
- **Section:** Concurrency admission
- **Line Number:** 34
- **Question:** Is the unlimited mode for a zero or negative `tool_concurrency_limits` value approved by the owner?
- **Evidence:** no ADR states an unlimited mode; the shared-layer code and the canonical agent configuration statement both document the opt-out and tests pin it, but no artifact records the approval of the meaning.
- **Impact:** the operator reads an intentional opt-out of the per-server concurrency protection whose approval is unconfirmed, so the safety rationale of the admission table stays unverified.
- **Required Action:** the owner confirms the unlimited meaning and records it as an ADR statement; until then the documented behavior stays unchanged and no alternative validation rule is introduced.
- **Status:** open
- **Assigned To:** maintainer
- **Last Reviewed:** 2026-12-11
- **Priority:** Medium
- **Related NC:** None
- **Resolution Target:** the confirmed meaning recorded through an approved ADR change referenced from the admission section of this page
- **Blocking:** None

#### NC-022

- **ID:** NC-022
- **Source File:** `rules/toolchain.md`
- **Section:** Standard validation sequence > 2. Type check (the `--no-incremental` rule)
- **Line Number:** 32
- **Question:** Is the cost of keeping `--no-incremental` in the pre-commit mypy hook approved as the price of a verdict independent of cache state, or should the flag be removed so the hook runs mypy the way CI and the gate already do?
- **Evidence:** The flag stays because mypy accepts cached metadata when size and mtime both match and hashes the source only when the mtime differs, so a change that preserves both is invisible to a warm incremental run, while `--no-incremental` detects it. A cold run and a `--no-incremental` run take about the same time (roughly 20 s on the 4-thread development host), and a warm incremental run takes well under a second. The gate path (`tools/_validation_gate_toolchain.py`) and CI (`.github/workflows/ci.yml`) run mypy incrementally. The undetected-change case was produced only by an artificial write that preserved mtime and size; pre-commit's own staged-files-only path reported the change, because it restores files with `git checkout -- .`, which advances the mtime.
- **Impact:** Keeping the flag costs about 20 s on every commit that triggers the mypy hook, against a stale-verdict class measured only through an artificial write and not reproduced by this repository's own tooling; removing it would make the hook, CI and the gate three identical invocations, at the price of a verdict that depends on cache mtime and size state. `types: [python]` makes every staged `.py` change a trigger.
- **Required Action:** The owner chooses one of the two options and records it. Keeping the flag leaves `.pre-commit-config.yaml` unchanged and this entry is taken out of the inventory. Removing it edits only the hook `entry` line, rewrites the `--no-incremental` rule in `rules/toolchain.md` section 2, and updates the parametrized non-tool-hook fixture in `tests/tools/test_run_validation_gates.py`. Until the choice is recorded, the hook entry and the documented command stay as they are.
- **Status:** open
- **Assigned To:** maintainer
- **Last Reviewed:** 2026-12-14
- **Priority:** Medium
- **Related NC:** None
- **Resolution Target:** the owner's decision recorded in `rules/toolchain.md` section 2 and, if the flag is dropped, in the hook entry of `.pre-commit-config.yaml`
- **Blocking:** None

#### NC-023

- **ID:** NC-023
- **Source File:** `docs/test_suite_audit_report.md`
- **Section:** Findings (Finding F-002; its open item in "9. Additional Confirmation Items Needed")
- **Line Number:** 142
- **Question:** (a) Is the measured residual `ResourceWarning` population accepted at its current size, or must it keep shrinking (per-file teardown fixes in later cycles) before the item can be taken out of the inventory? (b) Does `filterwarnings = error::ResourceWarning` scoped to the audited directories become a CI gate, or does resource hygiene stay a review-time concern?
- **Evidence:** The filtered suite recount after the `sqlres001` five-module fix (2026-12-25) measures 600 `ResourceWarning` lines suite-wide, down from the audit's 1036 (Finding F-002, `:71`), with the five audited modules contributing 0 connections of their own (connect-trace audit: none of the connections their tests create stay open; standalone per-module runs report 0 lines). Four residual attribution lines trace to out-of-scope files that create connections through `tests/rag/ingestion/test_ingester.py:151 _make_db` without closing them (3 collected during `tests/agent/test_session_message_repo.py` tests, 1 during `tests/rag/ingestion/test_ingester.py` tests). The audit's open item 1 (`:142`) already poses question (b) and assigns the suppression policy to the frozen `taudit005` allowlist Plan; the audit numbers are historical evidence, the 600-line residual is this cycle's measurement.
- **Impact:** Without a decision the suite keeps surfacing hundreds of unclosed-connection warnings per filtered run, new test files inherit the leaked-handle pattern unchecked, and the scoped-error gate — the only mechanism that would catch a new leak in review — stays unavailable; keeping the gate question open also leaves the `taudit005` suppression policy without a companion enforcement answer.
- **Required Action:** the owner answers (a) and (b) through a separate Plan. Until then the frozen disposition stands: keep reducing the residual per-file in later cycles, and add no `filterwarnings` setting to `pyproject.toml`. No CI gate change and no audit-report edit is made by this entry.
- **Status:** open
- **Assigned To:** maintainer
- **Last Reviewed:** 2026-12-25
- **Priority:** Medium
- **Related NC:** None
- **Resolution Target:** the owner's answer recorded through the separate Plan that follows this entry, and, if question (b) is answered yes, a scoped `filterwarnings` setting in `pyproject.toml` referenced from `rules/toolchain.md`
- **Blocking:** None

#### NC-024

- **ID:** NC-024
- **Source File:** `mcp_05_02_auth-profiles-and-sandboxing.md`
- **Section:** Sandbox Argument Contract (shell-mcp) (Production enforcement record paragraph)
- **Line Number:** 66
- **Question:** Which mechanism enforces the contract's required `read_only_root` element on a kernel without Landlock runtime support — a Firejail option combination, a different enforcement path, or an explicit narrowing of the contract's element list?
- **Evidence:** The 2026-12-26 production-host probe recorded in ADR-022 `## Verification`: a user-owned directory visible inside the sandboxed run and the private home were writable; writing the filesystem root failed on ownership inside and outside the sandbox alike, so no read-only enforcement was observed Landlock runtime support is confirmed absent on the production kernel.
- **Impact:** The contract names the element as required while no mechanism enforces it, so designs that assume a read-only root inside a sandboxed run — including ADR-022's target-repository execution design, which deliberately does not rely on it — rest on an unenforced claim until a mechanism exists.
- **Required Action:** `shellisolation001` (`issues/20261226-233104_shellisolation001_sandbox-enforcement-mechanisms.md`) supplies the mechanism decision and the executed integration case; the entry resolves when the element has enforced coverage or the contract's element list is formally revised.
- **Status:** open
- **Assigned To:** maintainer
- **Last Reviewed:** 2026-12-26
- **Priority:** Medium
- **Related NC:** None
- **Resolution Target:** the mechanism decision and executed test recorded through `shellisolation001`, reflected in ADR-022 Known Deviations
- **Blocking:** None

#### NC-025

- **ID:** NC-025
- **Source File:** `mcp_05_02_auth-profiles-and-sandboxing.md`
- **Section:** Sandbox Argument Contract (shell-mcp) (Production enforcement record paragraph)
- **Line Number:** 66
- **Question:** Which mechanism isolates Unix sockets inside the sandbox, given that the backend's network namespace separation does not cover host sockets binded under the operator's runtime directory?
- **Evidence:** The 2026-12-26 production-host probe recorded in ADR-022 `## Verification`: a Unix socket binded on the host under `$XDG_RUNTIME_DIR` was reachable from inside the sandboxed run.
- **Impact:** A sandboxed run can reach host services that speak over Unix sockets (including, if such a path existed, local service sockets of the platform itself), so any design premise that a sandboxed run cannot reach local sockets is unenforced today.
- **Required Action:** `shellisolation001` (`issues/20261226-233104_shellisolation001_sandbox-enforcement-mechanisms.md`) decides the mechanism (for example an unshared runtime directory for the sandboxed run) and lands the executed integration case; the entry resolves with the outcome.
- **Status:** open
- **Assigned To:** maintainer
- **Last Reviewed:** 2026-12-26
- **Priority:** Medium
- **Related NC:** None
- **Resolution Target:** the mechanism decision and executed test recorded through `shellisolation001`, reflected in ADR-022 Known Deviations
- **Blocking:** None

#### NC-026

- **ID:** NC-026
- **Source File:** `mcp_05_02_auth-profiles-and-sandboxing.md`
- **Section:** Sandbox Argument Contract (shell-mcp) (Production enforcement record paragraph)
- **Line Number:** 66
- **Question:** How is the contract's required execution-identity element actually enforced: which dedicated non-root user runs sandboxed children, and which operator-granted capabilities make the identity switch work on the production host?
- **Evidence:** The 2026-12-26 production-host probe recorded in ADR-022 `## Verification`: with the shipped settings (`execution_user` empty, `--noroot`), the sandboxed run kept the caller's uid and gid; privileges are dropped but no identity switch occurs. ADR-022 DD-05 makes an applied dedicated identity a precondition of the coding profile.
- **Impact:** Without an applied dedicated identity, a sandboxed verification run holds the shell-mcp service user's own filesystem reach as far as the other elements do not stop it, and the coding profile's enabling precondition stays unmet.
- **Required Action:** `shellisolation001` (`issues/20261226-233104_shellisolation001_sandbox-enforcement-mechanisms.md`) records the identity mechanism and the capability grants with an executed integration case; the entry resolves when the switch is observable in an executed test.
- **Status:** open
- **Assigned To:** maintainer
- **Last Reviewed:** 2026-12-26
- **Priority:** Medium
- **Related NC:** None
- **Resolution Target:** the identity mechanism recorded through `shellisolation001` with executed coverage, reflected in ADR-022 Known Deviations
- **Blocking:** None

#### NC-027

- **ID:** NC-027
- **Source File:** `mcp_05_02_auth-profiles-and-sandboxing.md`
- **Section:** Sandbox Argument Contract (shell-mcp) (Production enforcement record paragraph)
- **Line Number:** 66
- **Question:** Is the authorized working directory's readability and writability intended to rest on the absence of any restricting argument (the contract keeps its working-directory argument group empty), or does it need a declared mechanism group of its own so the element has an enforcement point, not only an observed outcome?
- **Evidence:** The 2026-12-26 production-host probe recorded in ADR-022 `## Verification`: the run reported the requested directory as its working directory and a write inside it appeared on the host, but the contract declares no mechanism group for the element (`CWD_ARGS` is empty), so nothing pins the outcome against future contract changes.
- **Impact:** The element's guarantee is currently a side effect of argument absence; a future contract change could restrict the working directory silently, breaking the authorized-write rule the CWD-scoped write rule depends on.
- **Required Action:** `shellisolation001` (`issues/20261226-233104_shellisolation001_sandbox-enforcement-mechanisms.md`) records whether the element gains a declared mechanism or an explicit invariant test pinning the empty working-directory argument group; the entry resolves with that decision.
- **Status:** open
- **Assigned To:** maintainer
- **Last Reviewed:** 2026-12-26
- **Priority:** Medium
- **Related NC:** None
- **Resolution Target:** the mechanism-or-invariant decision recorded through `shellisolation001`
- **Blocking:** None

## Part 3: Canonical Source Conflict

### Purpose

An inventory of active canonical source conflicts, so conflicting claims are tracked rather than silently accepted.

### Entry Template

Each active Canonical Source Conflict entry must contain these 13 fields: ID, Decision target, Claim type, Canonical source, Conflicting source or evidence, Conflict category, Impact, Severity (`High`/`Medium`/`Low`), Blocking status (`Blocking`/`Non-blocking`), Required action, Owner, Validation evidence, Status. Severity and Blocking status follow [Canonical Source Conflict Severity and Blocking Status](governance_01_documentation-policy.md#canonical-source-conflict-severity-and-blocking-status).

### Status Values

- **open** — Conflict acknowledged but not yet investigated
- **investigating** — Investigation underway

As in Part 1, a resolved (see Resolution Rules) or inapplicable item is removed, not kept closed-out.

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

As in Part 1, a resolved (see Resolution Rules) or inapplicable item is removed, not kept closed-out.

### Active Items

No active Configuration Drift items remain.

## Part 5: ADR Approval Ledger

### Purpose

A register of ADR decision-text changes that are written into an ADR but still await the maintainer's approval, so pending approvals are tracked and cited instead of being treated as approved.

### Entry Fields

Each entry MUST contain these six fields: ID, ADR, Decision, Approver, Date, Scope.

### Rules

- An entry ID is `AAL-NNN` (three digits, ascending).
- Approver and Date stay `Not recorded` until the maintainer states them.
- Citation from the ADR, removal of an entry, and the limits on writing approval text are defined in [ADR Pending Amendment Form](governance_01_documentation-policy.md#adr-pending-amendment-form).

### Active Items

#### AAL-054

- **ID:** AAL-054
- **ADR:** ADR-009
- **Decision:** Decision Detail 5, INV-04, and the ChunkSplitter Implementation Notes sentence limit the NULL normalized_content rule for Markdown heading chunks to non-Japanese sources and state that a Japanese Markdown heading chunk carries the normalized value.
- **Approver:** Not recorded
- **Date:** Not recorded
- **Scope:** Decision Detail 5, INV-04, and the Implementation Notes sentence

#### AAL-059

- **ID:** AAL-059
- **ADR:** ADR-021
- **Decision:** INV-07 states that injected memory and the other ephemeral system rows of a turn are never persisted to the stored messages and are not restored by a session load.
- **Approver:** Not recorded
- **Date:** Not recorded
- **Scope:** INV-07

#### AAL-060

- **ID:** AAL-060
- **ADR:** ADR-021
- **Decision:** INV-08 states that a session restore changes no stored row and writes nothing to the database, that a row synthesized to pair an interrupted tool call exists only in memory, and that the same stored rows always rebuild the same history.
- **Approver:** Not recorded
- **Date:** Not recorded
- **Scope:** INV-08

#### AAL-061

- **ID:** AAL-061
- **ADR:** ADR-021
- **Decision:** INV-09 states that injected memory, repository content, and the conversation summary are treated as data and never as instruction, and are sent framed so that they can be told apart from system instructions.
- **Approver:** Not recorded
- **Date:** Not recorded
- **Scope:** INV-09

#### AAL-062

- **ID:** AAL-062
- **ADR:** ADR-008
- **Decision:** Decision Detail 23 states that deleting or purging a session or its messages does not delete Episodic Memory, and that the Episodic provenance session_id is source metadata with no foreign key to sessions.
- **Approver:** Not recorded
- **Date:** Not recorded
- **Scope:** Decision Detail 23

#### AAL-063

- **ID:** AAL-063
- **ADR:** ADR-021
- **Decision:** INV-10 states that the compensation of a refused or failed turn removes only the rows that the turn appended, including the reduction rows appended during that turn, and restores the stored history and the reduction state to the turn start; that a turn that ran a side-effecting tool is kept as the record of that effect; that this compensation is neither a reduction nor a compression and is outside ADR-021 DD-01 and INV-01; and that the monotonicity of DD-09 does not extend to a reduction made inside a turn that was rolled back.
- **Approver:** Not recorded
- **Date:** Not recorded
- **Scope:** INV-10

#### AAL-064

- **ID:** AAL-064
- **ADR:** ADR-021
- **Decision:** Decision Detail 6 item 5 states that the oldest turns are dropped without a summary when a summary cannot be produced, until the payload is at or below the low watermark, and, after a summary was produced for the call, only as far as the payload needs to fit the input limit; the second case is the one point where assembly stops above the low watermark.
- **Approver:** Not recorded
- **Date:** Not recorded
- **Scope:** Decision Detail 6 item 5

## Resolution Rules

The following resolution criteria apply across the parts of this document:

- Known Issue resolved only when implementation and design agree, or design is formally changed
- Configuration Drift resolved only when deployed and approved values agree, or approved value is formally changed
- Needs Confirmation removed only after evidence establishes intent and the canonical source is updated
- Canonical Source Conflict resolved only when exactly one normative source remains registered and validation evidence confirms the conflict is closed
- Documentation correction complete only when validation shows no stale statement remains
- Evidence is required before any discrepancy is reclassified or removed; a documentation-only edit cannot close a design-vs-code conflict without implementation evidence

## Temporary Exception Process

Applies to any automated check finding classified `Warning` (not `Blocking`) in
the Governance Verification Matrix of [Documentation Checks](governance_04_documentation-checks.md#governance-verification-matrix)
and to `GV-017`'s removed-name reintroduction findings, which block a merge unless an
approved exception covers them. A `Warning`
finding does not block merge by itself, but leaving it neither fixed nor formally
excepted is not a complete review (see [Merge Condition Validation](governance_04_documentation-checks.md#22-merge-condition-validation)).

### Exception Record Fields

A temporary exception records a **Reason** (why the finding is not fixed now), an **Owner** (the person who accepted it; not `Team` or `Unassigned`) and an **Expiration Date** (when it must be re-reviewed or fixed; an exception without one is not valid).

### Recording an Exception

Record the exception inline, next to the flagged line, as:

`<!-- exception: {rule-id} — {reason} — {owner} — expires {YYYY-MM-DD} -->`

An exception past its expiration date is treated as an unexplained finding (same section) — not as still-covered.

## Non-Goals

Excluded topics:

- Resolving individual items — resolution requires separate investigation
- Defining new evidence labels beyond those already established
- Changing the common template itself

## Keywords

- known issues
- needs confirmation
- inconsistencies
- template
- evidence labels
- resolution workflow
