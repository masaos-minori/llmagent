---
title: "ADR Index"
area: governance
tags:
  - governance
  - adr
related:
  - governance_01_documentation-policy.md
  - governance_04_documentation-checks.md
  - adr_02_02_001_agent-workflow-engine-mandatory.md
  - adr_02_01_002_platform-config-isolation.md
  - adr_02_02_003_agent-runtime-tool-registry-routing-authority.md
  - adr_02_01_004_platform-environment-failure-handling-policy.md
  - adr_02_06_005_rag-source-derived-index-relationships.md
  - adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md
  - adr_02_03_007_mcp-http-adoption-and-stdio-non-support.md
  - adr_02_05_008_db-sqlite-store-separation.md
  - adr_02_06_009_rag-fts5-text-separation.md
  - adr_02_06_010_rag-fallback.md
  - adr_02_03_012_mcp-git-server-side-write-enforcement.md
  - adr_02_04_013_eventbus-authentication-authorization.md
  - adr_02_02_014_agent-control-plane-responsibility-boundaries.md
  - adr_02_07_015_docs-reference-document-class-disposition.md
  - adr_02_07_016_adr-authority-model.md
  - adr_02_03_017_mcp-authentication.md
  - adr_02_01_018_platform-audit-writer-process-boundary.md
  - adr_02_01_019_platform-small-file-merge-policy.md
  - governance_03_issue-and-uncertainty-management.md
  - governance_05_change-impact-and-dependency-graphs.md
---

# ADR Index

## Purpose

Canonical list of all Architecture Decision Records (ADRs): current status,
dependency relationships, and invariant verification status. ADR status
definitions, ID format rules, and section header conventions are defined once in
`governance_01_documentation-policy.md` — not repeated here.

## Known Deviations

This index records no deviations of its own. Open deviations are recorded in the `## Known Deviations` section of the individual ADR that owns them.

## ADR List

| ID | Title | Status | Group | File |
|----|-------|--------|-------|------|
| ADR-001 | Mandatory Workflow Engine | Accepted | 02 agent | `10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md` |
| ADR-002 | Per-Process Configuration Ownership and Config Isolation | Accepted | 01 platform | `10_adr/adr_02_01_002_platform-config-isolation.md` |
| ADR-003 | RuntimeToolRegistry as the Sole Routing Authority | Accepted | 02 agent | `10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md` |
| ADR-004 | Failure Handling Policy Across Environments | Accepted | 01 platform | `10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md` |
| ADR-005 | Relationship Between RAG Canonical Data and Derived Indexes | Accepted | 06 rag | `10_adr/adr_02_06_005_rag-source-derived-index-relationships.md` |
| ADR-006 | EventBus SQLite Persistence and SSE Delivery | Accepted | 04 eventbus | `10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` |
| ADR-007 | Adoption of HTTP MCP and Non-Support of stdio | Accepted | 03 mcp | `10_adr/adr_02_03_007_mcp-http-adoption-and-stdio-non-support.md` |
| ADR-008 | Separation and Lifecycle Policy for the SQLite Stores | Accepted | 05 db | `10_adr/adr_02_05_008_db-sqlite-store-separation.md` |
| ADR-009 | Separating RAG FTS5 Search Text from LLM Presentation Text | Accepted | 06 rag | `10_adr/adr_02_06_009_rag-fts5-text-separation.md` |
| ADR-010 | In-Process Fallback When External RAG Execution Fails | Withdrawn | 06 rag | `10_adr/adr_02_06_010_rag-fallback.md` |
| ADR-012 | Git MCP Server-Side Write Enforcement | Accepted | 03 mcp | `10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md` |
| ADR-013 | EventBus Authentication and Authorization | Accepted | 04 eventbus | `10_adr/adr_02_04_013_eventbus-authentication-authorization.md` |
| ADR-014 | Responsibility Boundaries of the Agent Control Plane | Accepted | 02 agent | `10_adr/adr_02_02_014_agent-control-plane-responsibility-boundaries.md` |
| ADR-015 | Reference Document Class Disposition | Accepted | 07 docs | `10_adr/adr_02_07_015_docs-reference-document-class-disposition.md` |
| ADR-016 | ADR Authority Model | Accepted | 07 docs | `10_adr/adr_02_07_016_adr-authority-model.md` |
| ADR-017 | MCP Bearer Authentication | Accepted | 03 mcp | `10_adr/adr_02_03_017_mcp-authentication.md` |
| ADR-018 | Audit Writer Process Boundary | Accepted | 01 platform | `10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` |
| ADR-019 | Small-File Merge Policy for scripts/agent and scripts/mcp_servers | Accepted | 01 platform | `10_adr/adr_02_01_019_platform-small-file-merge-policy.md` |
| ADR-020 | Recovery and Schema-Mismatch Policy for the SQLite Stores | Accepted | 05 db | `10_adr/adr_02_05_020_db-sqlite-store-recovery.md` |

The number ADR-011 is unassigned: no ADR file carries it, and it is not referenced as a dependency by any ADR in this list.

## ADR Dependency Graph

`A → B` names a model edge from ADR-A to ADR-B. Normative edges point from the dependent ADR to the decision-owner ADR; `Reference` is informational and carries no direction claim. Normative references must appear as a model edge and in the citing ADR's front matter `related` list; model-only `Reference` edges are permitted (ADR-016 Decision 7).

This graph is generated from `config/adr_authority.toml`; normative and informational edges both appear here.

ADR-015 has no outgoing model edge; it cites ADR-016 only as an informational reference, because ADR-016 owns the generated index sections. ADR-018 is registered in the model (maintainer approval of 2026-12-04; see ADR-018 Approval Record) and appears in the graphs below.

<!-- AUTO-GENERATED: generate_adr_authority.py adr-reference-graph -->
Generated from `config/adr_authority.toml` by `tools/generate_adr_authority.py`. Do not hand-edit between the guard comments; run `python tools/generate_adr_authority.py` to refresh.

```text
ADR-001 → ADR-004, ADR-014, ADR-018
ADR-002 → ADR-001, ADR-004
ADR-003 → ADR-001, ADR-002, ADR-004
ADR-004 → ADR-001, ADR-002, ADR-003, ADR-006, ADR-008
ADR-005 → ADR-002, ADR-004, ADR-009
ADR-006 → ADR-002, ADR-004, ADR-008, ADR-013
ADR-007 → ADR-002, ADR-004, ADR-017
ADR-008 → ADR-002, ADR-004, ADR-005, ADR-006, ADR-013, ADR-018, ADR-020
ADR-009 → ADR-002, ADR-004, ADR-005
ADR-012 → ADR-007, ADR-018
ADR-013 → ADR-002, ADR-006
ADR-014 → ADR-001, ADR-002, ADR-003, ADR-004
ADR-016 → ADR-015
ADR-017 → ADR-007
ADR-018 → ADR-004, ADR-008, ADR-016, ADR-020
ADR-020 → ADR-006, ADR-008, ADR-018
```
<!-- END AUTO-GENERATED -->

### Authority Graph

`ADR-A --Type--> ADR-B` names a normative edge (one of `Requires`, `Governs`,
`Specializes`, `Extends`, `Exception-to`) from ADR-A's decision to ADR-B's; the
table lists the primary authority and supplemental limits per governed decision
target (ADR-016). This graph is acyclic and CI-enforced by
`tools/check_adr_authority.py`.

<!-- AUTO-GENERATED: generate_adr_authority.py adr-authority-graph -->
Generated from `config/adr_authority.toml` by `tools/generate_adr_authority.py`. Do not hand-edit between the guard comments; run `python tools/generate_adr_authority.py` to refresh.

```text
ADR-004 --Requires--> ADR-001
ADR-004 --Requires--> ADR-002
ADR-004 --Extends--> ADR-003
ADR-008 --Governs--> ADR-006
ADR-008 --Requires--> ADR-018
ADR-013 --Specializes--> ADR-006
ADR-014 --Extends--> ADR-001
ADR-017 --Specializes--> ADR-007
```

| Decision target | Primary ADR | Supplemental ADRs (authority limit) |
|---|---|---|
| `agent.component-responsibility` | ADR-014 | ADR-003 — RuntimeToolRegistry, Tool ownership, and Routing authority within the control plane |
| `agent.dynamic-tool-health` | ADR-003 | ADR-004 — failure classification only |
| `agent.llm-tool-visibility` | ADR-003 | ADR-004 — failure classification only |
| `agent.tool-approval` | ADR-003 | ADR-001 — workflow-level approval gate mandatoriness only; tool-level approval semantics stay under ADR-003; ADR-012 — Git MCP server-side write enforcement only; client-side approval stays under ADR-003 |
| `agent.tool-routing` | ADR-003 | ADR-004 — failure classification only |
| `agent.workflow-control` | ADR-001 | ADR-004 — failure classification of missing or invalid workflows only |
| `audit.writer-process-boundary` | ADR-018 | ADR-004 — fail-closed boundary and component-mandatoriness criteria only; ADR-008 — separation and lifecycle of audit.sqlite as one of the separated SQLite stores; ADR-020 — recovery classification of audit.sqlite |
| `db.recovery` | ADR-020 | ADR-006 — EventBus retention, replay-floor, and DLQ state semantics within eventbus.sqlite |
| `db.store-separation` | ADR-008 | — |
| `docs.reference-generation` | ADR-015 | — |
| `eventbus.authorization` | ADR-013 | ADR-006 — persistence and SSE delivery contract |
| `eventbus.network-binding` | ADR-006 | ADR-013 — authentication layered on top of the loopback binding |
| `eventbus.persistence` | ADR-006 | ADR-013 — authentication and authorization semantics only; ADR-008 — separation and lifecycle policy of eventbus.sqlite as one of the separated SQLite stores |
| `mcp.authentication` | ADR-017 | — |
| `mcp.technical-safety` | ADR-012 | ADR-007 — transport and health-check responsibilities |
| `mcp.transport` | ADR-007 | — |
| `platform.config-isolation` | ADR-002 | ADR-004 — failure classification of Config Isolation violations only |
| `rag.canonical-data` | ADR-005 | — |
| `rag.fts-text-selection` | ADR-009 | ADR-005 — FTS synchronization and rebuild operations only |
| `security.posture-contract` | ADR-004 | — |
<!-- END AUTO-GENERATED -->

### Intentional Circular References

The following bidirectional references are intentional, not defects:

<!-- AUTO-GENERATED: generate_adr_authority.py adr-intentional-cycles -->
Generated from `config/adr_authority.toml` by `tools/generate_adr_authority.py`. Do not hand-edit between the guard comments; run `python tools/generate_adr_authority.py` to refresh.

- ADR-001 ↔ ADR-004: ADR-001 owns the mandatory workflow decision and cites ADR-004's failure classification for missing or invalid workflows; ADR-004 owns the failure classification.
- ADR-001 ↔ ADR-014: ADR-014 extends the responsibility boundaries to the components other than the Workflow Engine; ADR-001 owns the Workflow Engine's mandatoriness.
- ADR-002 ↔ ADR-004: ADR-004 classifies a Config Isolation violation as a Fail-Fast failure; ADR-002 owns the isolation decision.
- ADR-003 ↔ ADR-004: ADR-004 defines the failure-classification contract; ADR-003 remains the authority for RuntimeToolRegistry, Tool ownership, and Routing.
- ADR-004 ↔ ADR-006: ADR-004 classifies EventBus readiness and shape failures as Fail-Fast failures; ADR-006 owns the EventBus mechanisms. | ADR-006 relies on ADR-004's failure classification for EventBus startup and persistence failures; ADR-004 owns the failure classification.
- ADR-004 ↔ ADR-008: ADR-004 classifies dedup-store availability failures; ADR-008 owns the database separation and durability decisions. | ADR-008 relies on ADR-004's failure classification for platform-environment failures; ADR-004 owns the failure classification.
- ADR-005 ↔ ADR-009: ADR-005 FTS synchronization and rebuilds follow the text-selection rule owned by ADR-009; ADR-009 owns the text-selection decision. | ADR-009 text selection applies inside ADR-005's canonical data and synchronization pipeline; ADR-005 owns the canonical-data decision.
- ADR-006 ↔ ADR-008: ADR-008 owns the database separation; ADR-006 owns the event store use of it.
- ADR-006 ↔ ADR-013: ADR-013 owns EventBus authentication and authorization; ADR-006 owns persistence and SSE delivery.
- ADR-007 ↔ ADR-017: ADR-007 Decision 9 requires Bearer authentication on every MCP server and defers the implementation detail; ADR-017 owns those rules.
- ADR-008 ↔ ADR-018: ADR-008 requires ADR-018's Audit Writer process boundary for audit.sqlite; ADR-018 owns that boundary and the audit evidence contract, and ADR-008 owns the separation and lifecycle of audit.sqlite as one of the seven stores.
- ADR-008 ↔ ADR-020: ADR-008 names ADR-020 as the owner of recovery and schema-mismatch handling. | ADR-020 applies to the stores that ADR-008 separates.
- ADR-018 ↔ ADR-020: ADR-018 names ADR-020 as the owner of the audit.sqlite recovery classification. | ADR-020 relies on ADR-018 for the audit store's write boundary.
<!-- END AUTO-GENERATED -->

Each pair splits ownership by topic, so neither ADR's decision depends on the other's
being changed first. The prohibition on circular dependencies in
`governance_05_change-impact-and-dependency-graphs.md` applies to the area nodes of that
graph (Agent, MCP, RAG, EventBus, Shared/DB), not to this ADR reference graph. The
authority graph in the Authority Graph section above is a separate graph: its normative
edges are acyclic by rule (ADR-016 INV-02) and CI-enforced by `tools/check_adr_authority.py`.

## ADR Invariant Verification Matrix

This matrix lists the invariants that need automated verification at CI or startup, plus selected others, and records how each is verified, where it runs and what happens if it fails. It is not exhaustive: every ADR's own `## Verification` section covers all of that ADR's invariants. Rows are identified by the ADR-local invariant ID (`ADR-NNN INV-NN`); there is no global numbering.

A row whose Verification Status is "Not verified" is Non-Blocking, because a gate cannot be enforced without a verification.

Verification Status values: `Confirmed` — cited automated tests or an explicit code reference cover every part of the invariant, and the Gate applies as stated. `Partial` — automated verification covers part of the invariant; the Gate is unchanged, and the row names the unverified scope, the manual review that covers it, and an Owner. `Manual` — no automated verification by design; the Gate is unchanged, and the row names the manual procedure and an Owner. `Not verified` — Non-Blocking, as stated above.

Evidence is one of two kinds: `Static` — checks a tool makes without executing the test (cited file exists, each `::` segment names a defined class or function, no skip-family marker); and `Runtime-observed` — the pytest outcome of a cited node actually executed in CI. Cited evidence counts only when the node carries no `skip`/`skipif`/`xfail` marker and is not reported SKIPPED or XFAIL at runtime; otherwise it counts as no evidence for that part, and the affected coverage falls back to `Manual` or `Not verified` unless an approved exception (see below) is recorded in the row. `Manual` and `Partial` rows must record, inside the Verification Status cell, a `Cadence:` field naming the review interval and an `Expected evidence:` field naming what the review must show; `tools/check_adr_invariant_matrix.py` enforces both as an `ERROR`.

### Approved exceptions

An approved exception records a cited node whose execution evidence is environment-gated (for example a test that skips when an optional capability is unavailable in the runner). The citing row's Verification Status cell references it as `Exception: <id>` (id characters `A-Z`, `a-z`, `0-9`, `.`, `_`, `-`) and states why the evidence cannot run unconditionally and the approving Owner. An exception approves the absence of execution evidence only: it never upgrades a row's Verification Status and does not exempt the row from `Static` checks. A cited node with a static skip-family marker, or reporting SKIPPED/XFAIL at runtime, is an `ERROR` in the matrix checker and a failure in the CI runner unless the row records the reference. The repository owner approves exceptions directly in the matrix row; no separate registry exists. This reference grammar (`Exception: <id>`, with no expiry field) is the matrix-specific exception record the owner approved on 2026-11-20; it is separate from the Temporary Exception Process in `docs/00_governance/governance_03_issue-and-uncertainty-management.md`, which governs dated exceptions for `Warning` findings in documentation checks.

The ADR body Verification section is the canonical record of verification evidence for each invariant; this matrix mirrors it, and a mismatch is resolved by correcting the matrix to the ADR body.

Invariants that stay out of this matrix are Non-Blocking and need no gate: ADR-004 INV-11 and INV-12 (recorded as Non-Blocking in the ADR and covered by unit tests).

| Invariant | Statement | Type | Timing | Gate | Verification Status |
|-----------|-----------|------|--------|------|---------------------|
| ADR-001 INV-01 | Workflow definition mandatory; a missing or invalid workflow raises RuntimeError | Unit Test | CI | Blocking | Confirmed (`tests/agent/test_startup_workflow_preflight.py::TestComponentInitializerWorkflowPreflight::test_aborts_on_missing_workflow_definition`; `tests/agent/test_orchestrator.py::TestWorkflowLoadFailureIsFatal`, passing) |
| ADR-001 INV-02 | No external state-change path reaches the tool-execution and LLM-turn chain except through the Workflow Engine | Unit Test | CI | Blocking | Confirmed (`tests/agent/workflow/test_no_workflow_bypass.py::TestNoCallPathOutsideTheEngine`, passing; scope: the tool-execution and LLM-turn chain with slash commands and MCP lifecycle start and stop allowlisted) |
| ADR-001 INV-08 | Stage execution is idempotent via a `{task_id}:{stage_id}:{attempt}` deterministic key; duplicate start within the same attempt is rejected by `begin_stage_if_new()` | Unit Test | CI | Blocking | Confirmed (`tests/agent/workflow/test_workflow_stage_persistence.py::test_begin_stage_if_new_idempotent`, passing) |
| ADR-001 INV-10 | A workflow definition that contains the `require_approval` key is rejected at load time (the workflow has no approval stage) | Unit Test | CI | Blocking | Confirmed (`tests/agent/workflow/test_workflow_loader.py::TestRequireApprovalKeyRejected`, passing) |
| ADR-001 INV-11 | Every tool-level approval decision is recorded as a `tool_approval` audit event with the `workflow_id`, the turn in `turn_id`, and the workflow task in `task_id` | Unit Test | CI | Blocking | Confirmed (`tests/agent/test_tool_audit.py::TestAuditApprovalInv11`, passing) |
| ADR-002 INV-01 | Each process reads only its permitted configuration files, except as listed in Exceptions (EventBus) | Unit Test | CI | Blocking | Confirmed (`tests/mcp_servers/test_mcp_server_base.py::TestConfigIsolationValidation`, `tests/shared/test_config_loader.py::TestRestrictToIsolation`, the `agent-mcp-config-models` import-linter contract covering every Agent module, `tests/mcp_servers/test_config_isolation_fail_closed.py`, `tests/agent/test_security_audit_config_isolation.py::test_audit_dtos_hold_no_secret_fields`) |
| ADR-002 INV-02 | Non-permitted configuration files are rejected for every process that calls `restrict_to()` | Unit Test | CI | Blocking | Confirmed (`tests/shared/test_config_loader.py::TestRestrictToIsolation`, `tests/agent/test_config_permission_cross_server.py::test_cross_server_config_load_raises_config_permission_error`) |
| ADR-002 INV-03 | An MCP server can start standalone without `agent.toml` | Integration Test | CI | Blocking | Confirmed (`tests/mcp_servers/test_config_isolation_import.py::test_a_server_starts_when_only_its_own_config_file_is_present`, passing) |
| ADR-002 INV-04 | The Agent configuration contains no MCP-server-owned settings; each enabled server's connection token reaches the Agent only through the approved environment-variable mechanism, and an enabled server resolving to an empty token aborts startup | Integration Test | CI | Blocking | Partial — the Agent-side boundary tests prove the declared key set is connection-only (`tests/agent/test_security_audit_config_isolation.py::test_agent_config_holds_only_connection_keys`), that an enabled server resolving to an empty token aborts startup (`tests/agent/test_security_audit_config_isolation.py::test_enabled_server_with_empty_auth_token_is_fatal`), and that an empty control token closes the control paths without starting the server (`tests/agent/test_security_audit_config_isolation.py::test_empty_control_auth_token_closes_control_paths_without_abort`), all passing. Unverified scope: no automated test proves that the remaining Agent-side MCP transports carry no server-owned settings. Cadence: each release review. Expected evidence: coverage proving the remaining Agent-side MCP transports carry no server-owned settings. Owner: Repository owner |
| ADR-003 INV-02 | RuntimeToolRegistry is the sole routing authority | Unit Test | CI | Blocking | Confirmed (`tests/shared/test_route_resolver.py::TestRoutingSourceIsolation`) |
| ADR-003 INV-04 | There is no Fallback to the static ToolRegistry in the Routing decision | Unit Test | CI | Blocking | Confirmed (`tests/shared/test_route_resolver.py::TestRoutingSourceIsolation`, passing) |
| ADR-003 INV-04 (Decision Detail #15) | Startup Drift validation uses the static `ToolRegistry` as input and does not change the `RuntimeToolRegistry`-based Routing decision | Startup Validation | CI | Non-Blocking | Confirmed (`tests/agent/shared/test_startup_validation_pipeline.py`, `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py`, `tests/shared/test_tool_registry.py`, `tests/shared/test_tool_safety_tiers.py`, passing) |
| ADR-003 INV-07 | Tools belonging to a Circuit-Open server remain in `llm_tool_definitions()` | Integration Test | CI | Blocking | Confirmed (`tests/shared/test_tool_executor_routing.py::TestCircuitOpenKeepsLlmVisibility`, passing) |
| ADR-003 INV-03 | Safety Tier and Write attributes reference the same `RuntimeTool` in Routing, approval, and auditing | Unit Test | CI | Blocking | Confirmed (`tests/agent/test_safety_tier_single_source.py::TestSafetyTierSingleSource`, `tests/agent/test_tool_policy_comprehensive.py::TestClassifyOperationType`, `tests/agent/services/test_mcp_tool_discovery.py::TestWriteClassificationFinding`, passing) |
| ADR-004 INV-01, INV-02 | The system uses a single common failure-handling policy across all environments; environment names do not weaken safety, validation, authentication, authorization, approval, routing, or data-integrity controls | Manual Review | Startup | Deployment Blocking | Manual — procedure: review `scripts/` for environment-conditional branching of safety controls; none exists (Strongly implied by code — repository search of `scripts/`); no dedicated cross-cutting test. Cadence: each deployment review. Expected evidence: a recorded review confirming no environment-conditional weakening of safety controls was introduced since the last review. Owner: Repository owner |
| ADR-004 INV-07, INV-09, INV-10 (server posture) | Each MCP server publishes its Security Posture on `/health` and refuses to bind HTTP when a check is `FAILED`; the Agent aborts startup on the same posture through `check_service_health()` and startup validation, even when the server is `required = false` | Startup Validation | Startup | Deployment Blocking | Confirmed (`tests/agent/test_mcp_health_posture.py`, `tests/agent/test_failure_handling_policy_cross_cutting.py`, `tests/mcp_servers/`, passing) |
| ADR-004 INV-07, INV-10 | Safety or integrity failures (auth, allowlist, safety-tier, secrets, Config Isolation, approval-control establishment, RuntimeToolRegistry init, duplicate tool ownership) are Fail-Fast at startup (Decision #14) or Fail-Closed at execution (Decision #15), and are never converted into partial availability | Startup Validation | Startup | Deployment Blocking | Partial — Fail-Fast at startup confirmed for Allowlist, Safety Tier, Config Isolation (strict keys), required DB connection and RuntimeToolRegistry init (`ProductionConfigValidator.validate()`, `tests/agent/test_production_config_validator.py`, passing); an allowlist or authentication failure reaches startup as a server posture `FAILED` result through `check_service_health()` and startup validation (`tests/agent/test_failure_handling_policy_cross_cutting.py`, passing); Fail-Closed at runtime confirmed for unknown/disabled Tool, ambiguous ownership, invalid args, missing approval, auth/authz, resource-scope, allowlist. Unverified scope: no single cross-cutting test covers authentication, secrets, Config Isolation, approval-control establishment and duplicate tool ownership; manual review covers them. Cadence: each deployment review. Expected evidence: review notes confirming each unverified area still fails fast or fails closed with no partial-availability path. Owner: Repository owner |
| ADR-004 INV-08 | Required-component unavailability prevents startup | Startup Validation | Startup | Deployment Blocking | Confirmed (`tests/agent/services/test_mcp_tool_discovery.py::TestDiscoverAllUnreachableServers`, passing; the unified `required` field drives startup behavior) |
| ADR-004 INV-09 | A non-required component's availability failure permits startup continuation with partial availability; the component is disabled and its capabilities excluded from executable exposure | Startup Validation | Startup | Deployment Blocking | Confirmed (`tests/agent/services/test_mcp_tool_discovery.py::TestDiscoverAllUnreachableServers`, passing; the subprocess spawn path is covered by ADR-004 Exceptions and `tests/shared/test_mcp_config.py::TestMcpServerConfigValidation::test_subprocess_non_required_rejected`). Applicability: no component is classified non-required in `registry/component_mandatoriness.yaml` as of 2026-11-10; see the ADR-004 Group 7 applicability note. |
| ADR-004 INV-14 | Unknown component criticality must not be assumed non-required; it must be treated as an unresolved design or configuration error (ADR-004 Decision #12) | Startup Validation | Startup | Deployment Blocking | Confirmed (`tests/shared/test_mcp_config.py::TestRequiredDefault::test_required_default_true_on_direct_construction`, `tests/shared/test_mcp_config.py::TestRequiredDefault::test_required_default_true_from_toml_absent_key`, `tests/shared/test_component_mandatoriness.py::test_unknown_component_raises_typed_error`, `tests/agent/test_startup_validation.py::TestComponentMandatorinessAbort`, passing; an unspecified `required` defaults to true and startup aborts for an unknown configured server or a missing or invalid registry) |
| ADR-004 INV-15, INV-16 | Fallback is prohibited without exception; no path in `scripts/` substitutes another Destination for a failed one | Manual Review | Release review | Non-Blocking | Manual — procedure: release-review fallback audit, the controlling gate. Automated fallback-path detection rejected: "fallback" appears as defensive default-value patterns across production sources, giving unmanageable false positives. Cadence: each release review. Expected evidence: a fallback audit record showing no fallback path in `scripts/` substitutes another Destination for a failed one. Owner: Repository owner |
| ADR-005 INV-02 | `chunks_vec` deleted before `documents` | Unit Test | CI | Blocking | Confirmed (`tests/rag/ingestion/test_delete_chain.py::TestDeleteDocumentChain::test_delete_chunks_vec_before_documents`, `tests/agent/services/test_rag_index_integrity.py::test_delete_document_chain_no_orphan_vec`, passing) |
| ADR-006 INV-02 | No success response before event persistence | Integration Test | CI | Blocking | Confirmed (`tests/eventbus/test_eventbus_publish.py::test_publish_sqlite_write_failure_reports_failure_without_side_effects`, passing; SQLite insert and commit failures are injected into `POST /publish`, and the HTTP response, committed SQLite state, and broker notification are verified together) |
| ADR-006 INV-05, INV-09 | EventBus offsets are non-decreasing (an equal or lower ACK offset leaves it unchanged) | Unit Test | CI | Blocking | Confirmed (`tests/eventbus/test_eventbus_offsets.py::TestConsumerOffsetsTable::test_offset_does_not_regress_on_older_seq`, `tests/eventbus/test_eventbus_offsets.py::TestSqliteOffsetMonotonicity::test_older_seq_cannot_move_offset_backward`) |
| ADR-006 INV-09 | A lower-`seq` ACK leaves the offset unchanged | Unit Test | CI | Blocking | Confirmed (`tests/eventbus/test_eventbus_ack_nack.py::TestAckHttpBehavior::test_ack_lower_seq_keeps_offset`) |
| ADR-006 INV-16 | `ack_event_for_consumer()`'s per-consumer delivery-state UPSERT and offset-progression commit atomically in one SQLite transaction; a failure in either rolls back both | Unit Test | CI | Blocking | Confirmed (`tests/eventbus/test_eventbus_crash_ack.py::TestCrashBeforeAck::test_offset_write_failure_after_delivery_state`, passing) |
| ADR-006 INV-17 | `eventbus.sqlite` is the sole system of record; a publish succeeds only when its SQLite transaction commits, and broker notification cannot roll back a committed Event | Integration Test | CI | Non-Blocking | Not verified (`tests/eventbus/test_eventbus_publish.py::test_publish_sqlite_write_failure_reports_failure_without_side_effects` covers only the failure side; expected evidence: a test that a broker notification failure leaves the committed Event intact) |
| ADR-006 INV-18 | The EventBus creates no `events.jsonl`; audit records are not an EventBus replica, backup, replay source, or recovery source | Integration Test | CI | Non-Blocking | Confirmed (`tests/eventbus/test_eventbus_publish.py::test_publish_creates_no_events_jsonl`, `tests/eventbus/test_eventbus_publish_contract.py::TestPublishContract::test_publish_creates_no_events_jsonl`, `tests/tools/test_no_eventbus_jsonl_paths.py::test_no_eventbus_jsonl_write_or_read_path`, passing) |
| ADR-006 INV-19 | No Event is deleted by age alone; purge needs every active retention participant to acknowledge or be decommissioned, no purge blocker, and one purge unit | Integration Test | CI | Non-Blocking | Confirmed (`tests/eventbus/test_eventbus_retention.py::TestRetentionEligibility`, `tests/eventbus/test_eventbus_retention.py::TestNoAgeCriterion`, `tests/eventbus/test_eventbus_retention.py::TestPurgeUnit`, `tests/eventbus/test_eventbus_retention.py::TestParticipantRegistry`, `tests/eventbus/test_eventbus_retention.py::TestRetainedHistoryBounds`, `tests/eventbus/test_eventbus_retention.py::TestParticipantStabilityAcrossLifecycleEvents`, `tests/eventbus/test_authz_generation_ttl.py::TestTTLExpiryIsNotDecommission`, passing) |
| ADR-006 INV-20 | A `/replay` request or `/subscribe` resume before `earliest_available_seq` fails with HTTP 410 `replay_position_expired` and advances no Consumer offset | Integration Test | CI | Non-Blocking | Confirmed (`tests/eventbus/test_eventbus_replay_floor.py::TestReplayFloor`, `tests/eventbus/test_eventbus_replay_floor.py::TestSubscribeFloor`, `tests/eventbus/test_eventbus_replay_floor.py::TestFloorMovesOnlyByPurge`, passing) |
| ADR-006 INV-21 | A `dlq_outbox` row in `pending` or `failed` status is never deleted automatically | Integration Test | CI | Non-Blocking | Confirmed (`tests/eventbus/test_eventbus_retention.py::TestRetentionEligibility::test_blocker_blocks_purge`, `tests/eventbus/test_eventbus_retention.py::TestRetentionEligibility::test_cleared_blocker_allows_purge`, `tests/eventbus/test_eventbus_retention.py::TestPurgeUnit::test_terminal_dlq_state_leaves_with_the_purge_unit`, `tests/eventbus/test_eventbus_retention.py::TestPurgeUnit::test_rollback_keeps_every_row_of_the_unit`, passing) |
| ADR-006 INV-22 | Retention runs in a dedicated maintenance task separate from the DLQ repair loop, and a critical disk shortage or retention-invariant failure makes readiness false | Integration Test | CI | Non-Blocking | Confirmed (`tests/eventbus/test_eventbus_retention.py::TestRetentionTask`, `tests/eventbus/test_eventbus_health.py::TestCapacityRetentionSignals`, passing) |
| ADR-007 INV-06 | No stdio transport usage | Unit Test | CI | Blocking | Confirmed (`tests/shared/test_mcp_config.py::TestMcpServerConfigValidation::test_stdio_transport_rejected`, passing) |
| ADR-007 INV-09 | MCP servers bind only to a loopback address and every MCP server, including mdq-mcp, rejects requests without a matching Bearer token | Unit Test | CI | Blocking | Confirmed (`tests/mcp_servers/test_mcp_server_base.py::TestBindAddressValidation::test_private_lan_rejected`, `tests/agent/test_startup_severity_classification.py::TestCheckServicesSeverityClassification`, `tests/mcp_servers/shell/test_shell_server_auth.py`, `tests/mcp_servers/github/test_github_server_auth.py`, `tests/mcp_servers/file/test_file_server_auth.py`, `tests/mcp_servers/mdq/test_mdq_authentication.py::TestAuthentication`, `tests/mcp_servers/mdq/test_mdq_authentication.py::TestStartupRequiresToken`, `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py::TestInboundAuth`, passing) |
| ADR-007 INV-11 | `McpServerHealthState`'s state names (`HEALTHY`/`DEGRADED`/`UNAVAILABLE`/`HALF_OPEN`) are not silently renamed, since callers outside `scripts/shared/mcp_health.py` compare against them by exact value | Unit Test | CI | Blocking | Confirmed (`tests/shared/test_mcp_health.py`, passing) |
| ADR-007 INV-12 | mdq-mcp applies fail-closed `allowed_dirs` authorization only after successful Bearer authentication; neither replaces the other | Unit Test | CI | Blocking | Confirmed (`tests/mcp_servers/mdq/test_mdq_authentication.py::TestAuthenticationBeforeAuthorization`, `tests/mcp_servers/mdq/test_mdq_path_jail.py`, passing) |
| ADR-008 INV-01 to INV-05 | Platform-domain SQLite database separation maintained | Static Check | CI, Pre-deploy | Blocking | Confirmed (`tools/check_db_separation.py` runs in the CI `lint` job and the deploy pre-deploy check; `tests/tools/test_check_db_separation.py::test_live_repository_has_no_violations`, passing; it verifies table ownership per database, absence of cross-database foreign keys, distinct database paths, and absence of `ATTACH` and schema-qualified `FROM`/`JOIN`; the `DbTarget` enum constrains the four targets) |
| ADR-008 INV-01 | Each DB has its own schema creation and recovery target path; supports the ownership checked by the static row above | Unit Test | CI | Blocking | Confirmed (`tests/db/test_create_schema.py::TestCreateSchemaWrapper`, `tests/db/test_db_recovery.py::test_recover_workflow_uses_correct_db_path`, `tests/tools/test_check_db_separation.py::test_live_repository_has_no_violations`) |
| ADR-008 INV-19 | No two stores of the Store Lifecycle Matrix share a physical path; cross-store `ATTACH`, cross-store foreign keys, and schema-qualified cross-store access are prohibited | Static Check | CI | Non-Blocking | Partial — the registered stores are verified for table ownership, store-path naming and distinctness, cross-store foreign keys, `ATTACH`, and schema-qualified access by `tools/check_db_separation.py` and `tests/tools/test_check_db_separation.py::test_live_repository_has_no_violations`, `tests/tools/test_check_db_separation.py::test_detects_mdq_shared_physical_path`, `tests/tools/test_check_db_separation.py::test_detects_qualified_mdq_table_access`, `tests/tools/test_check_db_separation.py::test_detects_attach_of_mdq_store`, `tests/tools/test_check_db_separation.py::test_detects_cross_store_foreign_key_into_mdq`, `tests/tools/test_check_db_separation.py::test_table_name_overlap_outside_allowlist_reported`, `tests/tools/test_check_db_separation.py::test_detects_qualified_dedup_and_audit_table_access`, and `tests/tools/test_check_db_separation.py::test_qualified_check_ignores_similar_names`. Unverified scope: stores opened at paths outside the registered store-path values. Cadence: CI. Expected evidence: maintainer decision on covering store paths beyond the registered values. Owner: Repository owner |
| ADR-008 INV-20 | Repository Context is loaded from configured repository files and is not stored in SQLite or JSONL, is isolated reference data, and a snapshot with detected secret material is rejected | Integration Test | CI | Non-Blocking | Partial — the no-persistence and secret-rejection scope is verified and recorded by this ADR's Manual Review record in `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`, which names the Repository Context loader cases that prove them; the table-ownership clause is covered by the static check `tools/check_db_separation.py`, whose own coverage is recorded on the INV-19 row. Unverified scope: that a loaded snapshot is isolated reference data. Cadence: CI. Expected evidence: an `Automated Tests` row in this ADR body naming the no-persistence and secret-rejection cases, and a test that a loaded snapshot is isolated reference data rather than data shared with or copied into another store. SHARED-003 stays open pending the repository owner's verification of INV-20 to INV-22. |
| ADR-008 INV-21 | Episodic Memory is the only persistent Agent long-term memory, is stored only in `session.sqlite`, and is recovered only from a verified SQLite backup, with state-aware retention and required FTS | Integration Test | CI | Non-Blocking | Partial — the state-aware retention half is verified by `tests/db/test_episodic_retention.py::TestProtectionPrecedence::test_unresolved_state_is_protected_before_age`, `tests/db/test_episodic_retention.py::TestProtectionPrecedence::test_importance_at_the_threshold_is_protected`, `tests/db/test_episodic_retention.py::TestFailClosedUnmappedTypes::test_type_absent_from_the_mapping_is_never_deletable`, and `tests/db/test_episodic_retention.py::TestPostRunConsistency::test_completed_run_leaves_no_orphan_rows`; table ownership by `tests/db/test_session_vector_mode.py::TestEpisodicTableOwnership::test_session_ddl_declares_the_episodic_tables` and `tests/db/test_session_vector_mode.py::TestEpisodicTableOwnership::test_no_other_store_declares_an_episodic_table`; recovery by `tests/integration/test_session_recovery.py::test_e06_vector_disabled_session_is_restored_from_a_verified_backup` and `tests/integration/test_session_recovery.py::test_e07_invalid_backup_is_rejected_and_the_live_database_is_untouched`; and the vector-disabled FTS-only lifecycle by `tests/db/test_session_vector_mode.py::TestVectorDisabledLifecycle::test_create_open_read_write_without_the_extension` (all passing). Unverified scope: that Episodic Memory is the only persistent Agent long-term memory, and that it has no user-facing CRUD contract. Cadence: CI. Expected evidence: a test that no other persistent Agent long-term memory store exists, and a test that Episodic Memory exposes no user-facing CRUD contract. SHARED-004 stays open for the memory-model scope. |
| ADR-008 INV-22 | No JSONL path exists for Agent memory or EventBus events | Static Check | CI | Non-Blocking | Partial — the Agent memory half is evidenced by the repository scan `tests/tools/test_removed_memory_surface_scan.py`, which asserts the retired memory names are absent from its scan roots `scripts`, `config`, `deploy` and `tools` (`tests/tools/test_removed_memory_surface_scan.py::test_retired_names_are_absent_from_the_scan_roots`) and from every live line of `docs/`, where a line marked as historical record is exempt (`tests/tools/test_removed_memory_surface_scan.py::test_retired_names_are_absent_from_live_docs_lines`); the EventBus half is verified by `tests/tools/test_no_eventbus_jsonl_paths.py::test_no_eventbus_jsonl_write_or_read_path`, `tests/eventbus/test_eventbus_publish.py::test_publish_creates_no_events_jsonl` and `tests/eventbus/test_eventbus_publish_contract.py::TestPublishContract::test_publish_creates_no_events_jsonl` (passing). Unverified scope: no test asserts the absence of a memory JSONL file path itself. Cadence: CI. Expected evidence: a check that no memory JSONL file path is defined in code or configuration. SHARED-003 stays open for the owner's verification of INV-20 to INV-22 |
| ADR-008 INV-23 | A capacity-critical store is never reported as normally available; each store-specific capacity policy defines warning behavior, critical behavior, write admission, readiness impact, and operator recovery | Integration Test | CI | Non-Blocking | Confirmed (`tests/integration/test_capacity_policy_invariant.py::TestInvariantPerOwningPath`, passing; scope: one case per store and its owning reporting path. The numeric thresholds are configured as interim pairs in each store's owner configuration file) |
| ADR-009 INV-07 | FTS5 rebuild rules followed | Integration Test | CI | Blocking | Confirmed (`tests/rag/test_fts_sync.py::TestFtsTriggerSync::test_fts_trigger_and_manual_rebuild_use_same_text_selection_rule`, `tests/rag/test_fts_sync.py::TestFtsTriggerSync::test_rebuild_fts_preserves_normalized_content_semantics`, `tests/agent/services/test_rag_index_integrity.py::test_rebuild_fts_uses_coalesce`) |
| ADR-009 INV-10 | `normalized_content` must not appear in LLM output | Unit Test | CI | Blocking | Confirmed (`tests/rag/test_rag_pipeline_stage.py::TestAugmentStage::test_augment_stage_content_only_invariant`, `tests/rag/test_rag_pipeline.py::TestFormatChunksDesign2::test_real_normalized_content_attribute_excluded`, passing) |
| ADR-009 INV-05 | Normalization failure aborts chunk generation in the splitter | Unit Test | CI | Non-Blocking | Partial — a chunk-splitter test proves that a normalization failure produces no chunk and leaves the existing chunk series unchanged (`tests/rag/ingestion/test_chunk_splitter.py::TestNormalizationFailureIngest::test_normalization_failure_produces_no_chunks`, `tests/rag/ingestion/test_chunk_splitter.py::TestTokenizerIndependence::test_content_unchanged_across_normalization_settings`). Unverified scope: a real Sudachi dictionary failure and a SplitMode or dictionary change. Cadence: CI, and the dictionary drill at any Tokenizer or normalization change. Expected evidence: the recorded real-dictionary failure drill with the chunk-directory listing before and after. Owner: Repository owner |
| ADR-009 INV-06 | Manual FTS rebuild writes no derived text back to the base table | Integration Test | CI | Non-Blocking | Partial — an FTS-maintenance test proves `chunks.content` is byte-identical across a manual rebuild (`tests/rag/test_fts_sync.py::TestDerivedTextNeverRestored::test_rebuild_leaves_content_unchanged`). Cadence: CI. Expected evidence: the recorded rebuild before/after content comparison. Owner: Repository owner |
| ADR-009 INV-08 | Original text invariant across normalization settings | Unit Test | CI | Non-Blocking | Partial — a chunk-splitter test proves the original text is unchanged across normalization settings (`tests/rag/ingestion/test_chunk_splitter.py::TestTokenizerIndependence::test_content_unchanged_across_normalization_settings`). Unverified scope: a SplitMode or Sudachi dictionary change. Cadence: CI, and the drill at any SplitMode or dictionary change. Expected evidence: the recorded SplitMode or dictionary change drill. Owner: Repository owner |
| ADR-009 INV-11 | Empty normalized value stored as NULL with its original content | Unit Test | CI | Non-Blocking | Partial — a storage test proves an empty normalized value is stored as SQL NULL with its original content (`tests/rag/ingestion/test_ingester.py::TestEmptyNormalizedContent::test_empty_normalized_content_stored_as_null`). Cadence: CI. Expected evidence: the recorded storage test result. Owner: Repository owner |
| ADR-012 INV-01, INV-02, INV-03 | Git MCP write operations enforced server-side: safe ref/remote patterns, no forced update through the normal `git_push` path, and protected-branch enforcement on the branch the operation changes — the requested branch for `git_checkout`/`git_push`/`git_pull` and the current HEAD for `git_add`/`git_commit` | Unit/Integration Test | CI | Blocking | Confirmed (`tests/mcp_servers/git/`, passing). INV-01 covered by the write-tool allow-list rejection suite (`test_git_service_dispatch.py`) plus the retained read-tool option-injection tests (`tests/mcp_servers/git/test_git_security_compliance.py`); INV-02 covered by the push refspec rejection tests (`tests/mcp_servers/git/test_git_service_dispatch.py::TestGitPushRefRejectionBeforeGit::test_rejected_before_snapshot`, `tests/mcp_servers/git/test_git_service_dispatch.py::TestWriteRefAllowlist::test_rejected_branch_forms`); INV-03 covered by the destination-based protected-branch tests (`tests/mcp_servers/git/test_repository_state.py::TestStage3DestinationProtection`, `tests/mcp_servers/git/test_git_service_dispatch.py::TestDestinationBasedProtection`) plus the existing protected-branch suite (`tests/mcp_servers/git/test_git_security_compliance.py`), including the HEAD-destination cases for `git_add` and `git_commit` (`tests/mcp_servers/git/test_repository_state.py::TestHeadDestinationProtection`, `tests/mcp_servers/git/test_git_security_compliance.py::TestLiveCallToolAuthorization::test_add_and_commit_denied_against_protected_head`, `tests/mcp_servers/git/test_git_security_compliance.py::TestLiveCallToolAuthorization::test_non_protected_head_allowed_for_add_and_commit`). |
| ADR-012 INV-04 | Git MCP validation does not assume or require Agent-side approval state | Integration Test | CI | Blocking | Confirmed (`tests/mcp_servers/git/test_git_approval_independence.py::TestStageThreeWithoutApprovalState`, `tests/mcp_servers/git/test_git_approval_independence.py::TestGitPackageHasNoApprovalDependency`, passing) |
| ADR-013 INV-02, INV-07 | Every Consumer-route principal is explicitly bound to authorized `consumer_id` and topic values; shared and admin credentials have no Consumer-route bypass, and a rejected Subscribe, ACK, or NACK changes no delivery state | Integration Test | CI | Blocking | Confirmed (`tests/eventbus/test_eventbus_consumer_authorization.py::TestSharedAndAdminTokensHaveNoConsumerBypass`, `tests/eventbus/test_eventbus_consumer_authorization.py::TestConsumerPrincipalBinding`, `tests/eventbus/test_eventbus_auth.py::TestFailClosedConsumerAuthorization::test_shared_and_admin_tokens_have_no_consumer_bypass`, passing) |
| ADR-013 INV-01 | All EventBus routes reject unauthenticated requests with HTTP 401 | Integration Test | CI | Blocking | Confirmed (`tests/eventbus/test_eventbus_auth.py::TestPublishAuth::test_publish_without_token`, `tests/eventbus/test_eventbus_auth.py::TestSubscribeAuth::test_subscribe_without_token`, `tests/eventbus/test_eventbus_auth.py::TestProductionRouteWiring`, `tests/eventbus/test_eventbus_route_registry.py::test_operator_route_rejects_missing_unknown_and_wrong_role`, `tests/eventbus/test_eventbus_route_registry.py::test_consumer_route_rejects_missing_token_and_wrong_role`, passing) |
| ADR-013 INV-03 | DLQ administration and privileged replay require operator authorization | Integration Test | CI | Blocking | Confirmed (`tests/eventbus/test_eventbus_auth.py::TestSubscribeAuth::test_subscribe_as_wrong_role`, `tests/eventbus/test_eventbus_auth.py::TestNackAuth::test_nack_with_publisher_token_is_rejected`, `tests/eventbus/test_eventbus_auth.py::TestDlqListAuth::test_dlq_list_with_publisher_token_is_rejected`, `tests/eventbus/test_eventbus_auth.py::TestDlqRequeueAuth::test_dlq_requeue_with_publisher_token_is_rejected`, `tests/eventbus/test_eventbus_auth.py::TestReplayAuth::test_replay_with_publisher_token_is_rejected`, `tests/eventbus/test_eventbus_route_registry.py::test_operator_route_rejects_missing_unknown_and_wrong_role`, passing) |
| ADR-013 INV-04 | Unknown, missing, or incorrectly-typed configuration keys are rejected by `load_config()` | Unit Test | CI | Blocking | Partial — unknown keys and wrong types are confirmed (`tests/eventbus/test_eventbus_config.py::test_load_config_rejects_unknown_key`, `tests/eventbus/test_eventbus_config.py::test_load_config_rejects_wrong_type`, passing). Unverified scope: no named test rejects a missing required key, although `load_config()` raises `eventbus config missing required key(s)` for the six `_REQUIRED_CONFIG_KEYS`. Cadence: CI once the test exists. Expected evidence: a `tests/eventbus/test_eventbus_config.py` test that removes one required key from an otherwise valid `eventbus.toml` and asserts the `ValueError`. Owner: Repository owner |
| ADR-013 INV-05 | Audit records never include secret or token values | Unit Test | CI | Blocking | Confirmed (`tests/eventbus/test_eventbus_auth.py::TestAuditRecordValidation::test_no_credential_leakage_in_audit_records`, `tests/eventbus/test_admin_topics_authorization.py::TestAdminGating::test_audit_emitted_on_effective_change`, `tests/eventbus/test_admin_topics_authorization.py::TestAdminGating::test_audit_not_emitted_on_noop`, passing) |
| ADR-013 INV-06 | Loopback-only binding enforcement remains unchanged | Unit Test | CI | Blocking | Partial — the config-level rejection is confirmed (`tests/eventbus/test_eventbus_config.py::test_non_loopback_host_raises_value_error`, passing). Unverified scope: the startup-path enforcement is not covered by the cited evidence — the bind-level rejection of a non-loopback host and the post-start bound-socket verification that `main()` performs after uvicorn binds. Cadence: CI once the startup tests are cited. Expected evidence: extend the ADR-013 body evidence to `tests/eventbus/test_eventbus_startup.py` for the unsafe-bind and post-start-verification cases. Owner: Repository owner |
| ADR-014 INV-01 | Non-WorkflowEngine components (Orchestrator, LlmTurnExecutor, ToolExecutor) do not decide persistent Task/Attempt state, stage transitions, or retries | Manual Review | Code Review | Non-Blocking | Manual — procedure: code review. `Orchestrator.handle_turn()` delegates to `WorkflowEngineAdapter.execute_turn()` (Explicit in code — `scripts/agent/orchestrator.py`, `scripts/agent/workflow_engine_adapter.py`); no automated test. Cadence: every change to Orchestrator, LlmTurnExecutor, or ToolExecutor. Expected evidence: the code-review record showing no persistent Task/Attempt state, stage transition, or retry decision outside WorkflowEngine. Owner: Repository owner |
| ADR-014 INV-02 | `LlmTurnExecutor` instance construction is centralized in the `Orchestrator`, which passes the one instance to the Workflow Engine side that owns the LLM/tool-call loop; no other component holds an unused or duplicate instance | Unit Test | CI | Non-Blocking | Confirmed (`tests/agent/test_orchestrator.py::TestSingleLlmTurnExecutorOwnership::test_orchestrator_creates_single_shared_llm_turn_executor`, `tests/agent/test_orchestrator.py::TestSingleLlmTurnExecutorOwnership::test_orchestrator_constructs_llm_executor_exactly_once`, passing) |
| ADR-014 INV-03 | MCP Server-side technical safety checks (allowlist, path validation, sandboxing, resource limits, argument validation) are not duplicated or re-implemented in Orchestrator/ToolExecutor layers | Unit Test | CI | Non-Blocking | Confirmed (`tests/agent/test_orchestrator.py::TestNoServerSideSafetyReimplementation` source-boundary scan, passing; plus the posture-contract gate `tests/agent/test_mcp_health_posture.py`, `tests/shared/test_runtime_tool_registry.py` covering the registry side). Code review stays a secondary trigger in ADR-014's Manual Review section: every change to Orchestrator or ToolExecutor that touches server-side safety decisions is still reviewed. Owner: Repository owner |
| ADR-015 INV-01 | Guarded blocks of generated Reference documents are produced only by their generators and never hand-edited | Static Check | CI | Blocking | Confirmed (`tools/generate_reference_table.py --check` runs in the CI `lint` job; `tests/tools/test_generate_reference_table.py::TestCheckDrift::test_live_docs_have_no_drift`, passing) |
| ADR-016 INV-01, INV-02, INV-05 | Every governed decision target has exactly one `primary_adr`; the authority graph has no cycle; every registered assumption is validated per its `validation_method` | Static Check | CI | Blocking | Confirmed (`tools/check_adr_authority.py` runs in the CI `lint` job; `tests/tools/test_adr_authority.py::test_dup_primary_fails`, `tests/tools/test_adr_authority.py::test_typed_cycle_fails`, `tests/tools/test_adr_authority.py::test_assumption_drift_against_live_config_shape`, passing) |
| ADR-016 INV-03 | The ADR index graph sections between guard comments are produced only by `tools/generate_adr_authority.py` — never hand-edited | Static Check | CI | Blocking | Confirmed (`tools/generate_adr_authority.py --check` runs in the CI `lint` job; `tests/tools/test_generate_adr_authority.py::test_live_docs_and_model_have_no_drift`, passing) |
| ADR-016 INV-04 | ADR front matter `related` ADR edges and model `adr_edge` rows are consistent | Static Check | CI | Blocking | Confirmed (`tools/check_adr_reference.py` runs as the `adr-reference-scoped` pre-commit hook; `tests/tools/test_check_adr_reference.py::TestCollectIssues::test_empty_matrix_does_not_suppress_frontmatter_cross_check`, passing) |
| ADR-017 INV-01 | An enabled MCP server configuration with an empty `auth_token` produces a fatal `mcp_auth` finding at Agent startup | Unit Test | CI | Blocking | Confirmed (`tests/agent/test_startup_validation.py::TestMcpAuthDisabledServers::test_enabled_server_without_token_is_fatal_and_named`, `tests/agent/test_startup_validation.py::TestMcpAuthDisabledServers::test_disabled_server_without_token_passes_mcp_auth`, passing) |
| ADR-017 INV-02 | Every configured server module routes its token through `require_auth_token()` and refuses to start with an empty token | Unit Test | CI | Blocking | Confirmed (`tests/mcp_servers/test_require_auth_token.py::TestRequireAuthToken::test_empty_token_raises`, `tests/mcp_servers/test_require_auth_token.py::TestRequireAuthToken::test_message_names_the_server_and_variable`, `tests/mcp_servers/test_require_auth_token.py::TestRequireAuthToken::test_non_empty_token_is_returned_unchanged`, `tests/mcp_servers/test_require_auth_token.py::test_empty_token_prevents_every_server_from_importing`, passing) |
| ADR-017 INV-04 | A token value never appears in log output or audit records | Unit Test | CI | Non-Blocking | Partial — registered tokens are redacted from log output by `tests/shared/test_logger.py::TestAttachRedactionFilter::test_attached_filter_redacts_registered_secret`, `tests/shared/test_logger.py::TestExceptionRedaction::test_registered_secret_in_exception_text_is_redacted_plain`, and `tests/integration/test_production_security_regression.py::test_mcp_auth_token_redacted_in_logs`; the tool-auth middleware paths leave no log record with the token (`tests/mcp_servers/test_mcp_server_base.py::TestAttachAuthMiddleware::test_auth_paths_do_not_log_the_token`); and the failure message names only the server and variable (`tests/mcp_servers/test_require_auth_token.py::TestRequireAuthToken::test_message_names_the_server_and_variable`). Unverified scope: the server process does not register its own tool token with the redaction filter, so protection relies on no server-side code logging it. Cadence: CI. Expected evidence: maintainer decision on registering the server-side tool token with the redaction filter. Owner: Repository owner |
| ADR-017 INV-02, INV-05 | Each server's Agent-side `auth_token` and server-side token resolve from the same `MCP_<SERVER_KEY>_AUTH_TOKEN` variable | Unit Test | CI | Blocking | Confirmed (`tests/mcp_servers/test_require_auth_token.py::test_every_server_routes_through_shared_enforcement_point`, `tests/mcp_servers/test_require_auth_token.py::test_attach_middleware_without_enforcement_point_is_flagged`, `tests/mcp_servers/test_require_auth_token.py::test_every_configured_server_resolves_to_a_module_and_token_variable`, passing) |
| ADR-017 INV-03 | `attach_auth_middleware()` with an empty token returns 401 for every request; no accept-all mode is reintroduced | Unit Test | CI | Blocking | Confirmed (`tests/mcp_servers/test_mcp_server_base.py::TestAttachAuthMiddleware::test_empty_token_denies_request_without_credentials`, `tests/mcp_servers/test_mcp_server_base.py::TestAttachAuthMiddleware::test_empty_token_accept_all_is_not_a_supported_mode`, `tests/mcp_servers/test_mcp_server_base.py::TestAttachAuthMiddleware::test_missing_token_returns_401`, `tests/mcp_servers/test_mcp_server_base.py::TestAttachAuthMiddleware::test_wrong_token_returns_401`, passing) |

**Note**: "Type" reflects the intended verification method, not whether a test currently exists; the Verification Status column states what exists.

### Pipeline Mapping Summary

| Pipeline Stage | Invariants Covered |
|----------------|-------------------|
| CI (pull request), confirmed | ADR-001 INV-01, INV-02, INV-08, INV-10 and INV-11; ADR-002 INV-01, INV-02 and INV-03; ADR-003 INV-02, INV-03, INV-04 and INV-07; ADR-004 INV-14; ADR-005 INV-02; ADR-006 INV-02, INV-05, INV-09, INV-16, INV-18, INV-19, INV-20, INV-21 and INV-22; ADR-007 INV-06, INV-09, INV-11 and INV-12; ADR-008 INV-23; ADR-013 INV-01, INV-02, INV-03, INV-05 and INV-07; ADR-015 INV-01; ADR-009 INV-07 and INV-10; ADR-012 INV-01, INV-02, INV-03 and INV-04; ADR-014 INV-02 and INV-03; ADR-016 INV-01 to INV-05; ADR-017 INV-01 to INV-05 |
| CI (pull request), Partial | ADR-002 INV-04; ADR-004 INV-07, INV-10; ADR-008 INV-19, INV-20, INV-21 and INV-22; ADR-013 INV-04 and INV-06; ADR-009 INV-05, INV-06, INV-08 and INV-11 |
| Startup validation | ADR-004 INV-01, INV-02, INV-07 (Partial), INV-08, INV-09, INV-10 (Partial) and INV-14; ADR-002 INV-01 and INV-02 through the Security Posture contract |
| Pre-deployment validation | ADR-008 INV-01 to INV-05 (also enforced in CI) |
| Manual (review) | ADR-004 INV-15 and INV-16 (release-review fallback audit); ADR-014 INV-01 |
| Not verified | ADR-006 INV-17 |

## Keywords

- adr
- architecture decision record
- invariant
- verification matrix
- dependency graph
- security posture
- posture contract
- self-validation
