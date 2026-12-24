---
title: "ADR-002: Per-Process Configuration Ownership and Config Isolation"
area: governance
tags:
  - system
  - configuration
  - config-isolation
related:
  - adr_02_02_001_agent-workflow-engine-mandatory.md
  - agent_08_01_configuration-loading-agent-config.md
  - mcp_06_01_configuration-file-inventory.md
  - shared_03_01_runtime_and_execution-config-and-logging.md
  - adr_02_01_004_platform-environment-failure-handling-policy.md
  - governance_01_documentation-policy.md
---

# ADR-002: Per-Process Configuration Ownership and Config Isolation

## Keywords

- configuration
- config isolation
- per-process ownership
- secrets
- environment variables

## Status

Accepted

## Summary

The Agent, each MCP server, the RAG ingestion processes, and the EventBus own their own configuration files and read only the files they are permitted to read (see Decision). No new shared configuration file is created, and Secrets are minimally exposed.

## Context

### Problem

When multiple processes (Agent, MCP servers, crawler, ingester, chunk_splitter, eventbus) read the same configuration file, configuration ownership becomes unclear, and excessive Secret exposure and configuration interdependence arise. In addition, creating a new shared configuration file complicates distributed configuration management and makes the impact scope of a configuration change impossible to grasp.

### Constraints

- Execution on a single host with multiple processes is assumed
- In the deployment environment, the existence of each process's configuration file must be confirmed before startup
- Security requirement: Secrets must be exposed only to the processes that need them
- Data integrity: each process's configuration must be managed independently
- Operational requirement: the impact scope and restart targets of a configuration change must be determinable per owning process

## Assumptions

- Target environment: a single host, multiple processes
- Expected scale: limited concurrency
- Trust boundary: privileges are granted only within each process
- External dependencies: none (configuration files are local files)
- Confining each process's Secrets also depends on deployment controls outside the loader (operating-system file permissions and service-user separation); the repository does not establish them
- Items to re-evaluate if the assumptions no longer hold: multi-host configuration, distributed execution, integration with an external configuration store

## Decision

### Decision Details

1. The Agent reads only `config/agent.toml` as its process configuration. The static ownership/capability registry `config/tool_catalog.toml` is read as data through `scripts/shared/tool_catalog.py` and is not a process configuration file; see Exceptions.
2. Each MCP server reads only `config/<key>_mcp_server.toml`.
3. The crawler reads only `config/crawler.toml`.
4. chunk_splitter reads only `config/chunk_splitter.toml`.
5. The ingester reads only `config/ingester.toml`.
6. The EventBus is configured by `config/eventbus.toml`; the operator can override the path through `EVENTBUS_CONFIG_PATH` (see Exceptions).
7. The Agent does not interpret MCP-server-internal configuration.
8. MCP servers do not reference `agent.toml`.
9. Using a shared Config Loader is permitted. A process that calls `ConfigLoader.restrict_to()` is limited by the loader to its permitted files by file name, and loading any other file raises `ConfigPermissionError`. EventBus is the exception: it loads through the shared loader without `restrict_to()` and relies on its local path handling (see Exceptions and Implementation Notes).
10. No new shared configuration file is created.
11. Duplication of values such as DB paths, URLs, and Timeouts across multiple configurations is permitted as explicit dependency declarations of independent processes.
12. Even when a key with the same name exists in multiple files, each is treated as a separate configuration contract.
13. Secrets are exposed only to the processes that need them. Environment variables also have a Prefix or an Allowlist.
14. The impact scope and restart targets of a configuration change are determined per owning process.
15. Configuration is not implicitly loaded at module import time.
16. Each MCP server validates its own security configuration at its own startup and publishes the result as a security posture on `GET /health`. The Agent reads that posture and does not read server configuration files.

### Per-Process Required Files and Keys

File isolation and key validation are separate. File isolation: every process in the table except EventBus restricts the loader to its OWN configuration file via `ConfigLoader.restrict_to()`; EventBus uses its local path handling (see Exceptions). Key validation: "Required Keys" lists only keys that the process's loader or validator fails on when absent; keys with built-in defaults are not listed. "Empty-Allowed Keys" lists keys whose empty value is preserved rather than replaced by a default.

| Process | Required Config File | Required Keys | Empty-Allowed Keys |
|---|---|---|---|
| Agent | `config/agent.toml` (absence aborts startup) | `allowed_root` (an empty or absent value is rejected because the path jail would be disabled), and the `[mcp_servers.<key>]` entries validated by `_build_mcp_servers()` (`scripts/shared/mcp_config.py`); every other key has a built-in default. `tool_safety_tiers` is a removed key: a deployed config that still carries it is rejected as an unknown key with the replacement named, and the per-tool `agent_safety_tier` declaration is the single risk source (`tests/agent/test_tool_approval_risk.py::TestMakeCfgDefaults::test_removed_maps_are_unknown_keys_for_the_validator`) | `llm_url`, `tokenize_url`, `embed_url`, `otel_endpoint`, and `encryption_key` (in the `[diagnostics]` table) |
| MCP Server (each) | `config/<name>_mcp_server.toml`, named by the server class attribute `own_config_file` (an empty value aborts startup) | Server-specific; defined by each server's own configuration file. The `[dedup]` table is read from that file through `ConfigLoader.restrict_to()` and validated by `scripts/shared/mcp_dedup_config.py` at the server's own startup (`tests/mcp_servers/test_config_isolation_fail_closed.py::test_invalid_own_table_aborts_startup_before_serving`); the store is opened only through the injected `DedupStoreConfig`, never through a config-discovery import (`tests/mcp_servers/test_config_isolation_import.py::test_mcp_servers_never_reference_the_removed_dedup_loader`). `http_host`, `http_port`, and `app_module` are server class attributes, not configuration keys | — |
| Crawler | `config/crawler.toml` | `rag_src_dir`, `crawl_delay`, `max_depth`, `min_chunk`, `fetch_retry`, `target_urls`, `allowed_private_hosts`, `max_body_bytes` | — |
| Chunk Splitter | `config/chunk_splitter.toml` | `rag_src_dir`, `min_chunk`, `max_chunk`, `en_stopwords`, `ja_stop_pos` | — |
| Ingester | `config/ingester.toml` | `rag_src_dir`, `embed_url`, `embed_retry` | — |
| EventBus | `config/eventbus.toml` by default, overridable through `EVENTBUS_CONFIG_PATH` (loaded through `ConfigLoader` without `restrict_to()`; see Exceptions) | `port`, `db_path`, `storage_dir`, `deadletter_dir`, `max_retry`, `auth_token` (enforced by `load_config()` in `scripts/eventbus/config.py`) | — |
| Audit Writer | `config/audit_writer.toml` by default, overridable through `AUDIT_WRITER_CONFIG_PATH` (the entry points call `ConfigLoader.restrict_to("audit_writer.toml")`; the file itself is read with `tomllib` in `scripts/audit_store/writer_config.py`) | — (every key has a default; a missing file or an unknown key aborts startup) | — |

(Explicit in code — `scripts/agent/config_builders.py`, `scripts/agent/production_config_validator.py`, `scripts/mcp_servers/server.py`, `scripts/rag/ingestion/crawler.py`, `scripts/rag/ingestion/chunk_splitter.py`, `scripts/rag/ingestion/ingester.py`, `scripts/eventbus/config.py`)

### Scope

- **Target components**: `ConfigLoader`, `MCPServer`, `Orchestrator`
- **Target processes**: the Agent process, each MCP server process, the crawler process, the ingester process, the chunk_splitter process, the eventbus process
- **Target data**: configuration files, environment variables, Secrets
- **Target Environment Profile**: production (the only supported execution mode; ADR-004 applies one failure-handling policy to every environment)
- **Target APIs or processing paths**: `ConfigLoader.restrict_to()`, `ConfigLoader.load()`, `MCPServer.run_http()`

### Out of Scope

- Details of individual configuration file schemas
- Detailed Prefix/Allowlist design for environment variables
- Details of how the EventBus integration loads its configuration
- Monitoring and metrics design (handled by a separate ADR)

## Rationale

### 1. Primary Reason for Adoption — Security

Minimal exposure of Secrets prevents configuration leakage across process boundaries. The loader rejects a restricted process's attempt to load another process's configuration file, which guards against accidental cross-reading; it does not stop a process from reading other files by other means.

### 2. Second Reason for Adoption — Operability

The impact scope and restart targets of a configuration change are clear per owning process, and a change does not unexpectedly affect other processes.

### 3. Third Reason for Adoption — Data Integrity

Because each process's configuration is managed independently, data corruption from configuration conflicts or overwrites is prevented. Making it explicit that same-named keys can have different meanings prevents unintended sharing of configuration.

## Alternatives Considered

### Alternative A: Shared common config file

- **Advantages:** Centralized configuration management; Duplication of the same values can be avoided
- **Disadvantages:** Excessive exposure of Secrets; Configuration interdependence; Unclear impact scope of configuration changes; Bloated configuration files
- **Reason for Rejection:** Rejected to prioritize Security and Operability and to prevent the excessive Secret exposure and configuration interdependence caused by a shared configuration file.
- **Reconsideration Conditions:** The operational scale grows and centralized configuration management becomes necessary; Introducing an external configuration store makes Secret separation possible

### Alternative B: Dynamic config resolution at runtime

- **Advantages:** Flexible configuration management; Configuration files are easy to add
- **Disadvantages:** Unclear configuration ownership; Unintended configuration loading; Unclear impact scope of configuration changes
- **Reason for Rejection:** Rejected to prioritize Data Integrity and make configuration ownership clear.
- **Reconsideration Conditions:** Dynamic generation of configuration files becomes necessary; Configuration management in a cloud environment becomes necessary

### Alternative C: No config isolation enforcement

- **Advantages:** Simple structure; Low complexity
- **Disadvantages:** Excessive exposure of Secrets; Configuration interdependence; Unclear impact scope of configuration changes; Security risk
- **Reason for Rejection:** Rejected to prioritize Security and prevent configuration leakage across process boundaries.
- **Reconsideration Conditions:** The trust boundary changes significantly; The system moves to a single-process configuration

## Consequences

### Positive Consequences

- Minimal exposure of Secrets is ensured
- The impact scope of a configuration change becomes clear
- Each process's configuration is managed independently
- Configuration file ownership becomes clear

### Negative Consequences

- The same values must be written in multiple places
- The number of configuration files increases
- Overhead of keeping configuration files consistent

### Operational Consequences

- The existence of each process's configuration file must be confirmed at startup
- A configuration change requires restarting the owning process, except that fields which the config field registry (`registry/manifests/config_ownership.yaml`) lists as hot-reloadable are applied by the agent process's `/reload` without a restart; fields it lists as startup-only, and every change to another process's configuration file, still require restarting the owning process
- Incident response requires investigating configuration files

### Security Consequences

- Trust boundary: privileges are granted only within each process
- Trust boundary: an MCP server's security settings are read and validated only by that server, and the Agent consumes the posture that server publishes instead of holding a copy of the settings
- Authentication and authorization: permission decisions based on configuration files
- Secret handling: follow the principle of minimal exposure
- The loader check is an application-level guard, not an operating-system boundary
- Audit Log: `ConfigLoader` emits no configuration-loading audit event

## Invariants

- INV-01: Each process reads only its permitted configuration files, except as listed in Exceptions.
- INV-02: Access to non-permitted configuration files is rejected.
- INV-03: An MCP server can start standalone without agent.toml.
- INV-04: The Agent configuration contains no MCP-server-owned settings. For each enabled server, the Agent receives only the connection token required by ADR-017 through the approved environment-variable mechanism. An enabled server resolving to an empty token aborts startup under ADR-017.

## Exceptions

- EventBus does not call `ConfigLoader.restrict_to()`; it reads `config/eventbus.toml` by default, the operator can override the path through `EVENTBUS_CONFIG_PATH`, and its path handling is described in Implementation Notes.
- The Agent also reads `config/tool_catalog.toml` as data through `scripts/shared/tool_catalog.py`, outside `ConfigLoader`, so no `ConfigPermissionError` check runs for that read. The catalog is a static ownership and capability registry: it carries static ownership and capability declarations (including the `required_capability` that the ADR-004 startup check uses) and no tunable runtime parameters, and it crosses no import boundary. The per-process ownership contract is unchanged for every other file.

For the Agent, MCP server, crawler, chunk_splitter, and ingester entry points the loader enforces the restriction: each calls `ConfigLoader.restrict_to()` with its own configuration file (the Agent with `agent.toml`, an MCP server with its `own_config_file`, the other three with their own files), no environment variable disables the restriction, and reading a non-permitted file is rejected.

The Audit Writer entry points (`scripts/audit_store/writer_main.py` and `scripts/audit_store/maintenance_cli.py`) restrict the loader to `audit_writer.toml` and read that file with `tomllib`, so the operator can override its path through `AUDIT_WRITER_CONFIG_PATH` while any other `ConfigLoader` read in those processes is rejected. The database entry points `scripts/db/create_schema.py` and `scripts/db/recovery_drill.py` restrict the loader to `agent.toml` (`tests/audit_store/test_entry_point_config_isolation.py`, `tests/db/test_entry_point_config_isolation.py`).

## Failure Policy

### Fail-Fast Conditions

- A process's configuration file is missing
- A configuration file is invalid

### Fail-Open or Degraded Conditions

- None: ADR-004 defines a single common failure-handling policy, and no environment-specific downgrade to warnings exists

### Retry Policy

Not applicable (this ADR defines no retry policy of its own)

### Fallback Policy

- Fallback targets: none
- Fallback destination: none
- Conditions that prohibit Fallback: a missing configuration file
- Where Fallback reasons are recorded: not applicable (no Fallback exists)

## Data Ownership and Persistence

- **System of Record**: each process's configuration files (TOML format)
- **Derived Data**: none
- **Ownership**: each process (owner of its configuration files)
- **Persistence**: file system (`config/` directory)
- **Transaction Boundary**: per configuration-file load
- **Recovery Source**: configuration files (manual recovery)
- **Deletion Rule**: deleting a configuration file requires restarting the related processes

## Verification

### Automated Tests

| Test | Verifies | Type | Blocking | Implementation |
|---|---|---|---|---|
| Each process can read only its permitted configuration files | INV-01 | Integration | Yes | `tests/shared/test_config_loader.py::TestRestrictToIsolation::test_restricted_load_allows_authorized`, `tests/mcp_servers/test_mcp_server_base.py::TestConfigIsolationValidation::test_truthy_own_config_file_calls_restrict_to`, `tests/mcp_servers/test_mcp_server_base.py::TestConfigIsolationValidation::test_falsy_own_config_file_raises_error`, `tests/mcp_servers/test_config_isolation_fail_closed.py` |
| No Agent module imports MCP server configuration models, and the posture DTOs hold no secret fields | INV-01 | Unit | Yes | `tests/agent/test_security_audit_config_isolation.py::test_only_audit_module_imports_security_server_config`, `tests/agent/test_security_audit_config_isolation.py::test_audit_dtos_hold_no_secret_fields`, and the `agent-mcp-config-models` import-linter contract in `.importlinter` |
| Each MCP server validates its own security configuration at its own startup and publishes the resulting posture | INV-01 | Unit | Yes | `tests/mcp_servers/` |
| Access to non-permitted configuration files is rejected | INV-02 | Regression | Yes | `tests/shared/test_config_loader.py::TestRestrictToIsolation::test_restricted_load_denies_unauthorized`, `tests/agent/test_config_permission_cross_server.py::test_cross_server_config_load_raises_config_permission_error` |
| An MCP server can start standalone without agent.toml | INV-03 | Integration | Yes | `tests/mcp_servers/test_config_isolation_import.py::test_a_server_starts_when_only_its_own_config_file_is_present` |
| The Agent configuration contains no MCP-server-owned settings, and the Agent receives only each enabled server's connection token through the approved environment-variable mechanism | INV-04 | Integration | Yes | Partial — the connection-only key set (`tests/agent/test_security_audit_config_isolation.py::test_agent_config_holds_only_connection_keys`), the empty-token startup abort (`tests/agent/test_security_audit_config_isolation.py::test_enabled_server_with_empty_auth_token_is_fatal`), and control-path closure without startup (`tests/agent/test_security_audit_config_isolation.py::test_empty_control_auth_token_closes_control_paths_without_abort`), all passing; no automated test yet proves the remaining Agent-side MCP transports carry no server-owned settings |

### Startup Validation

- Whether each process's configuration file exists
- Whether configuration files are valid (parseable TOML, required fields)
- Whether each MCP server's published Security Posture validates at startup; how a `FAILED` posture is handled is defined by ADR-004, the single normative authority for posture handling

### Deployment Validation

- Check the SHA256 checksum of `config/workflows/default.json` before and after deployment (`deploy/deploy.sh`)
- Whether the deployed configuration files match the source (deploy/deploy.sh verifies the workflow definition `config/workflows/default.json` by SHA256 before and after deployment; per-process `*.toml` files are copied without a checksum)

### Runtime Monitoring

- `ConfigLoader` emits no metric or audit event for configuration loading; a missing or invalid configuration file surfaces as a startup failure of the owning process
- Alert conditions: process startup failure caused by a configuration file error

### Manual Review

- Review of configuration file changes
- Configuration file validation before deployment

## Implementation Notes

- EventBus does not call `ConfigLoader.restrict_to()`, so no `ConfigLoader` permission check runs for it. `get_config_path()` in `scripts/eventbus/config.py` returns the `EVENTBUS_CONFIG_PATH` operator override when set and the default path otherwise; `load_config()` does not itself restrict the path, and `tests/eventbus/test_eventbus_config.py` locks both call sites in `scripts/eventbus/app.py` to pass `get_config_path()`.
- The Agent calls `ConfigLoader.restrict_to("agent.toml")` in `AgentContext.create()` (`scripts/agent/context.py`); `AgentContext.__init__` takes an already-loaded configuration and performs no I/O.
- The required-file/required-key table in the Per-Process Required Files and Keys subsection of Decision lets operators audit configuration completeness without reading dataclass definitions.
- `scripts/shared/tool_catalog.py` reads `config/tool_catalog.toml` with `tomllib` directly (the Exceptions entry for the catalog). No test pins the single-reader contract; the tests that exercise the catalog read patch the shared reader symbol at each call site (`tests/agent/test_mcp_health_posture.py`, `tests/agent/services/test_mcp_tool_discovery.py`). The two readiness call sites resolve the catalog through the shared `required_capability_or_none` helper, so their tests patch the shared reader through that helper (`tests/agent/test_http_lifecycle_health_check.py`, `tests/agent/test_startup_mcp_starter.py`).

## Known Deviations

Not applicable

## Review Triggers

Re-evaluate this ADR when any of the following conditions occurs.

- The operational scale or concurrency changes significantly
- The deployment changes from a single host to multiple hosts or a distributed configuration
- Security or audit requirements change
- Performance targets or resource constraints change
- An external protocol or adopted library is changed or discontinued
- Failure history shows that the assumptions or the Failure Policy are no longer valid
- The reasons for rejecting an alternative no longer hold

- The configuration file format changes significantly
- A new shared configuration file becomes necessary
- Persistent storage moves to something other than files

## Approval

### Required Reviewers

- Architecture Owner
- Affected Component Owner
- Security Reviewer: when there is a security impact
- Operations Reviewer: when operations, monitoring, or recovery are affected
- Data Owner: when data ownership, schema, or retention are affected

### Approval Record

- **Approved By**: Task-level approval decision (repository owner; individual reviewer names are not recorded)
- **Approval Date**: Not recorded (individual approval dates are not recorded for a task-level approval decision)
- **Approval Reference**: `docs/00_governance/governance_01_documentation-policy.md` ADR Acceptance Evidence Standard
- **Current Decision Approval**: Task-level approval decision (repository owner instruction) covers the current decision text as of 2026-10-13; individual reviewer names are not recorded.
- **Current Decision Approval**: Task-level approval decision by the repository owner acting as `@lead`, given in the task `memo-issue.md` (Part 1, AAL-030), covers the amended INV-04 contract: the Agent configuration contains no MCP-server-owned settings; for each enabled server the Agent receives only the connection token required by ADR-017 through the approved environment-variable mechanism; an enabled server resolving to an empty token aborts startup under ADR-017. No approval date is recorded because the task context gives none; individual reviewer names are not recorded.
- **Current Decision Approval**: Task-level approval decision by the repository owner acting as `@lead`, given in the task `memo-issue.md` (Part 1, AAL-032), covers the INV-04 verification row as Non-Blocking and Not Verified until a complete automated test proves the amended contract. No approval date is recorded because the task context gives none; individual reviewer names are not recorded.
- **Current Decision Approval**: Task-level approval decision by the repository owner, recorded through the `adrr013` gate-promotion plan and issue trail on 2026-11-29, covers the INV-04 verification row as Blocking and Partial with the `tests/agent/test_security_audit_config_isolation.py` boundary tests that row now cites and the remaining Agent-side MCP transport coverage gap it names, and supersedes the Non-Blocking and Not Verified row-state claim of the preceding `Current Decision Approval` bullet. No approval date is recorded because the task context gives none; individual reviewer names are not recorded.
- **Current Decision Approval (amendment, 2026-12-06)**: Task-level approval decision by the repository owner, given interactively in the working session on 2026-12-06 (previously recorded as a Known Deviation), covers the Decision 1 and Exceptions treatment of `config/tool_catalog.toml`: the Agent reads that static ownership and capability registry as data through `scripts/shared/tool_catalog.py`, outside `ConfigLoader`, and it is not a process configuration file. The per-process ownership contract is unchanged for every other file. Individual reviewer names are not recorded.

This ADR's `Accepted` status uses the task-level approval decision defined by the governance document above as its acceptance evidence. No formal Approval Record with individual reviewer names and approval dates has been created.

## Related ADRs

- ADR-001: Mandatory Workflow Engine
- ADR-004: Failure Handling Policy Across Environments

## Implementation References

- `scripts/shared/config_loader.py` — `ConfigLoader.restrict_to()`, `ConfigLoader.load()`
- `scripts/mcp_servers/server.py` — `MCPServer.run_http()`
- `scripts/rag/ingestion/crawler.py` — configuration loading for the `crawler` process
- `scripts/rag/ingestion/chunk_splitter.py` — configuration loading for the `chunk_splitter` process
- `scripts/rag/ingestion/ingester.py` — configuration loading for the `ingester` process
- `scripts/agent/context.py` — `AgentContext.create()` (`restrict_to("agent.toml")`); `AgentContext.__init__` takes a loaded `AgentConfig` and performs no I/O
- `scripts/eventbus/app.py` — EventBus `load_config()` call sites
- `scripts/eventbus/config.py` — `load_config()`, `get_config_path()`
- `config/agent.toml` — Agent configuration file
- `config/*_mcp_server.toml` — MCP server configuration files
- `config/crawler.toml` — crawler configuration file
- `config/chunk_splitter.toml` — chunk_splitter configuration file
- `config/ingester.toml` — ingester configuration file
- `config/eventbus.toml` — EventBus configuration file
- `scripts/shared/tool_catalog.py` — the catalog reader named in the Exceptions entry for the catalog
- Tests — `tests/shared/test_config_loader.py`, `tests/eventbus/test_eventbus_config.py`, `tests/agent/test_config_permission_cross_server.py`, `tests/agent/test_mcp_health_posture.py`, `tests/agent/services/test_mcp_tool_discovery.py`, `tests/agent/test_http_lifecycle_health_check.py`, `tests/agent/test_startup_mcp_starter.py`

## Completion Checklist

Acceptance conditions and their current state.

- [x] The problem to solve is clear
- [x] The Decision is narrowed to one primary design decision
- [x] The Decision is stated in clear terms such as mandatory, prohibited, canonical, or Fallback conditions
- [x] The reasons for adoption are explained from perspectives other than the current implementation
- [x] Substantive alternatives and the reasons for rejecting them are recorded
- [x] Positive Consequences are recorded
- [x] Negative Consequences are recorded
- [x] The impact on Security has been evaluated
- [x] The impact on Operations, Monitoring, and Recovery has been evaluated
- [x] Verifiable Invariants are defined
- [x] Exceptions or out-of-scope cases are clear
- [ ] Each Invariant has a corresponding Verification (INV-04 is Partial; see the Verification section for the covered configuration-key boundary, empty-token startup failure, and control-path closure, and for the remaining Agent-side MCP transport gap)
- [ ] Automatable verification does not rely only on Manual Review (INV-04 is Partial: automated evidence covers the three boundary tests named in the Verification section; the remaining Agent-side MCP transport paths that could carry server-owned settings are not covered)
- [x] The relationship with existing ADRs is recorded
- [x] The ADR does not contradict related Specifications
- [x] Discrepancies with the current implementation are registered as Known Issues (no open discrepancy remains; the `config/tool_catalog.toml` read is an approved Exception)
- [x] The Owner and required Reviewers are defined
- [x] Review Triggers are recorded
- [x] The ADR is registered in the ADR index and the Document Guides of related areas
