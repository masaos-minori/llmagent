---
title: "MCP Documentation Guide"
area: mcp
tags:
  - mcp
  - documentation
  - guide
  - routing
  - file-index
related:
  - mcp_01_system_overview.md
  - mcp_02_01_endpoints-and-transport.md
  - mcp_03_01_dispatch-and-routing.md
  - mcp_04_01_web-search-file-read-github.md
  - mcp_05_01_access-control-and-allowlists.md
  - mcp_06_01_configuration-file-inventory.md
  - mcp_07_tool_schema_export_policy.md
  - mcp_08_tool_capability_naming_convention.md
  - governance_03_issue-and-uncertainty-management.md
  - mcp_04_04_mdq.md
  - mcp_05_05_mdq-enforcement-and-lockdown.md
  - governance_01_documentation-policy.md
  - mcp_01_tool_ownership_matrix.md
  - mcp_02_service_boundaries.md
  - mcp_02_02_startup-modes-and-health.md
  - mcp_02_03_audit-logging-and-errors.md
  - mcp_03_02_tool-registry.md
  - mcp_03_03_transport-and-health.md
  - mcp_03_04_tool-call-tracing-and-lifecycle.md
  - mcp_03_05_lifecycle-and-new-server.md
  - mcp_03_06_tool-runtime-availability-metadata.md
  - mcp_04_02_file-write-file-delete-shell.md
  - mcp_04_03_rag-pipeline-and-cicd.md
  - mcp_04_05_git.md
  - mcp_05_02_auth-profiles-and-sandboxing.md
  - mcp_05_03_fail-open-fail-closed-and-risk-tiers.md
  - mcp_05_04_mdq-rag-boundary.md
  - mcp_06_02_mcpserverconfig-fields-agenttoml-mcp_servers.md
  - mcp_06_03_long-running-http-operation-startup_modesubprocess.md
  - mcp_06_04_verification-methods.md
  - mcp_06_05_reading-audit-logs.md
  - mcp_06_06_end-to-end-tool-call-tracing.md
  - mcp_06_07_mcp-failure-diagnosis.md
  - mcp_06_08_settings-with-high-operational-impact.md
  - mcp_06_09_startup-validation-behavior-tool_definitions_strict.md
  - mcp_06_10_health-reasons-and-error-kinds.md
  - mcp_06_11_new-tool-registration-procedure.md
  - mcp_06_12_new-mcp-server-addition-checklist.md
  - mcp_06_13_pre-production-fail-open-checklist.md
  - mcp_06_14_mcp-authentication-setup.md
  - security_01_architecture-and-trust-boundaries.md
  - security_02_high-risk-tool-common-policy.md
  - governance_02_documentation-metadata.md
  - governance_04_documentation-checks.md
---

# MCP Documentation Guide

Entry point for the restructured MCP documentation set. Read this file first to determine which chapter you should open.

---

## Design Intent

### Purpose of the Documentation Set

Provides guidance on determining which chapters to open as the entry point for the MCP documentation set.

---

## Current Implementation Behavior

### Recommended Reading Order

``` text
01 → 02 → 03 → 04 → 05 → 06
```

---

## Responsibility Boundaries

### Agent Query Routing Table

| Question | File |
|---|---|
| Which MCP servers exist and what do they do? What are their ports? | `mcp_01` |
| `startup_mode` values, startup readiness, and the `/health` response contract (including Security Posture) | `mcp_02_02` |
| `/v1/call_tool`, Bearer authentication, and audit log formats | `mcp_02` |
| Tool routing, ToolExecutor, idempotency and retry at dispatch, and adding new servers | `mcp_03` (config defaults are in `mcp_06` Major Default Values; the dedup ledger is in `db_09`) |
| Handling of tool enabled/disabled_reason, config_dependent, and RuntimeToolRegistry | `mcp_03_06` |
| Tools provided by each MCP server (web-search, file-read, file-write, file-delete, shell, rag-pipeline, cicd, mdq, git, github). mdq-mcp provides FTS5 (BM25) search only; it has no hybrid or semantic search | `mcp_04` |
| allowed_dirs/allowed_repos, fail-closed/fail-open, dry_run, risk tiers, MDQ/RAG boundary | `mcp_05` |
| Config file list, health verification, default values, startup warnings, failure diagnosis | `mcp_06` |
| The `TOOL_LIST` entry fields (Tool Entry Contract), the `/v1/tools` envelope version, and the naming convention for tool schema modules and exports | `mcp_07` |
| Tool capability naming convention (domain.action format) | `mcp_08` |
| What is broken or unimplemented | [governance_03_issue-and-uncertainty-management.md](../00_governance/governance_03_issue-and-uncertainty-management.md) |

---

## Navigation to Known Issues

Open issues and uncertainties for MCP are managed in [governance_03_issue-and-uncertainty-management.md](../00_governance/governance_03_issue-and-uncertainty-management.md). Per-server implementation notes are in [mcp_04_04_mdq.md](mcp_04_04_mdq.md) and [mcp_05_05_mdq-enforcement-and-lockdown.md](mcp_05_05_mdq-enforcement-and-lockdown.md).

---

## Canonical Sources

Canonical sources for this area are defined in the [Canonical Source Registry](../00_governance/governance_01_documentation-policy.md#canonical-source-registry). This area guide does not maintain an independent mapping.

---

## File Index

| File | Description |
|---|---|
| `mcp_00_document-guide.md` | Entry Point |
| [mcp_01_system_overview.md](mcp_01_system_overview.md) | System Overview |
| [mcp_01_tool_ownership_matrix.md](mcp_01_tool_ownership_matrix.md) | Tool Ownership Matrix |
| [mcp_02_service_boundaries.md](mcp_02_service_boundaries.md) | Service Boundary Definitions |
| [mcp_02_01](mcp_02_01_endpoints-and-transport.md) to [_02](mcp_02_02_startup-modes-and-health.md)/[_03](mcp_02_03_audit-logging-and-errors.md) | Protocol and Transport (3 parts) |
| [mcp_03_01](mcp_03_01_dispatch-and-routing.md) to [_02](mcp_03_02_tool-registry.md)/[_03](mcp_03_03_transport-and-health.md)/[_04](mcp_03_04_tool-call-tracing-and-lifecycle.md)/[_05](mcp_03_05_lifecycle-and-new-server.md)/[_06](mcp_03_06_tool-runtime-availability-metadata.md) | Routing and Lifecycle (6 parts) |
| [mcp_04_01](mcp_04_01_web-search-file-read-github.md) to [_02](mcp_04_02_file-write-file-delete-shell.md)/[_03](mcp_04_03_rag-pipeline-and-cicd.md)/[_04](mcp_04_04_mdq.md)/[_05](mcp_04_05_git.md) | Server Catalog (5 parts, _04=mdq; browser page fetch is part of web-search-mcp under _01) |
| [mcp_05_01](mcp_05_01_access-control-and-allowlists.md) to [_02](mcp_05_02_auth-profiles-and-sandboxing.md)/[_03](mcp_05_03_fail-open-fail-closed-and-risk-tiers.md)/[_04](mcp_05_04_mdq-rag-boundary.md)/[_05](mcp_05_05_mdq-enforcement-and-lockdown.md) | Security Model (5 parts) |
| [mcp_06_01_configuration-file-inventory.md](mcp_06_01_configuration-file-inventory.md) | Config Inventory, purpose and major default values |
| [mcp_06_02_mcpserverconfig-fields-agenttoml-mcp_servers.md](mcp_06_02_mcpserverconfig-fields-agenttoml-mcp_servers.md) | McpServerConfig Fields |
| [mcp_06_03_long-running-http-operation-startup_modesubprocess.md](mcp_06_03_long-running-http-operation-startup_modesubprocess.md) | Long-running Operations |
| [mcp_06_04_verification-methods.md](mcp_06_04_verification-methods.md) | Verification Methods |
| [mcp_06_05_reading-audit-logs.md](mcp_06_05_reading-audit-logs.md) | Audit Log |
| [mcp_06_06_end-to-end-tool-call-tracing.md](mcp_06_06_end-to-end-tool-call-tracing.md) | Tracing |
| [mcp_06_07_mcp-failure-diagnosis.md](mcp_06_07_mcp-failure-diagnosis.md) | Failure Diagnosis |
| [mcp_06_08_settings-with-high-operational-impact.md](mcp_06_08_settings-with-high-operational-impact.md) | Settings with High Operational Impact |
| [mcp_06_09_startup-validation-behavior-tool_definitions_strict.md](mcp_06_09_startup-validation-behavior-tool_definitions_strict.md) | Startup Validation |
| [mcp_06_10_health-reasons-and-error-kinds.md](mcp_06_10_health-reasons-and-error-kinds.md) | health_reason / McpServerHealthRegistry |
| [mcp_06_11_new-tool-registration-procedure.md](mcp_06_11_new-tool-registration-procedure.md) | New Tool Registration |
| [mcp_06_12_new-mcp-server-addition-checklist.md](mcp_06_12_new-mcp-server-addition-checklist.md) | New Server Addition Checklist |
| [mcp_06_13_pre-production-fail-open-checklist.md](mcp_06_13_pre-production-fail-open-checklist.md) | Pre-Production Checklist |
| [mcp_06_14_mcp-authentication-setup.md](mcp_06_14_mcp-authentication-setup.md) | Authentication Setup |
| [../91_security/security_01_architecture-and-trust-boundaries.md](../91_security/security_01_architecture-and-trust-boundaries.md) | System architecture / trust boundaries / threat modeling (cross-cutting overview; not a canonical source) |
| [security_02_high-risk-tool-common-policy.md](../91_security/security_02_high-risk-tool-common-policy.md) | High-risk MCP tool common policy (path/repo allowlists, traversal prevention, approval-risk tier mapping) |
| [mcp_07_tool_schema_export_policy.md](mcp_07_tool_schema_export_policy.md) | Schema Export |
| [mcp_08_tool_capability_naming_convention.md](mcp_08_tool_capability_naming_convention.md) | Capability Naming Convention |
| [governance_03_issue-and-uncertainty-management.md](../00_governance/governance_03_issue-and-uncertainty-management.md) | Known Issues (all areas) |

---

*Note: This section only lists major files defined in the routing table and files explicitly referenced in the text.*

## Document Map

A server issue updates the file that owns the contract it changes. Each file below owns one
responsibility; a claim written into a file names the enforcement point, the failure behavior, and
the proving test (see [Documentation Policy](../00_governance/governance_01_documentation-policy.md)).

| File | Update responsibility |
|---|---|
| `mcp_00_document-guide.md` | The file index and this map; a new MCP document is registered here |
| [mcp_03_01_dispatch-and-routing.md](mcp_03_01_dispatch-and-routing.md) | Dispatch and routing contracts: the id definitions, replay ownership, and the dedup ownership boundary |
| [mcp_02_03_audit-logging-and-errors.md](mcp_02_03_audit-logging-and-errors.md) | Audit log types, authoritative locations, and error formats |
| [mcp_04_01_web-search-file-read-github.md](mcp_04_01_web-search-file-read-github.md) | web-search, file-read, and GitHub server sections: read authorization, search scope, file-read controls, timeout and retry policy |
| [mcp_04_02_file-write-file-delete-shell.md](mcp_04_02_file-write-file-delete-shell.md) | file-write, file-delete, and shell server sections: per-operation postconditions, root protection, dry-run parity, audit order |
| [mcp_04_03_rag-pipeline-and-cicd.md](mcp_04_03_rag-pipeline-and-cicd.md) | rag-pipeline and cicd server sections |
| [mcp_04_04_mdq.md](mcp_04_04_mdq.md) | mdq server section and its per-server implementation notes |
| [mcp_04_05_git.md](mcp_04_05_git.md) | git server section: per-operation postconditions and write protection |
| [mcp_05_03_fail-open-fail-closed-and-risk-tiers.md](mcp_05_03_fail-open-fail-closed-and-risk-tiers.md) | Fail-open/fail-closed policy, dry-run, and risk tiers |
| [mcp_05_04_mdq-rag-boundary.md](mcp_05_04_mdq-rag-boundary.md) | MDQ/RAG boundary |
| [mcp_05_05_mdq-enforcement-and-lockdown.md](mcp_05_05_mdq-enforcement-and-lockdown.md) | MDQ/RAG boundary enforcement and mdq-mcp path authorization |
| [mcp_06_06_end-to-end-tool-call-tracing.md](mcp_06_06_end-to-end-tool-call-tracing.md) | The single id-definition table and the end-to-end trace shape |
| [adr_02_01_002_platform-config-isolation.md](../10_adr/adr_02_01_002_platform-config-isolation.md) | Config-isolation ownership contract |
| [adr_02_01_004_platform-environment-failure-handling-policy.md](../10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md) | Environment failure-handling policy and the failure-contract ownership |
| [adr_02_05_008_db-seven-sqlite-store-separation.md](../10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md) | Store separation and the dedup ownership contract |
| [db_09_mcp_dedup_and_execution_snapshot.md](../41_db/db_09_mcp_dedup_and_execution_snapshot.md) | Dedup store state and recovery invariants, each linked to its automated test, and the operator runbook |

## Governance

Cross-cutting documentation rules and policies:

- [Documentation Policy](../00_governance/governance_01_documentation-policy.md)
- [Documentation Metadata](../00_governance/governance_02_documentation-metadata.md)
- [Issue and Uncertainty Management](../00_governance/governance_03_issue-and-uncertainty-management.md)
- [Documentation Checks](../00_governance/governance_04_documentation-checks.md)

## Known Limitations

None currently known. Open items are tracked in `governance_03_issue-and-uncertainty-management.md` (Part 1, Area: MCP).

## Keywords

- mcp
- documentation
- guide
- routing
- file-index
