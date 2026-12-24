---
title: "ADR-004: Failure Handling Policy Across Environments"
area: governance
tags:
  - system
  - failure-handling
  - environment
related:
  - adr_02_02_001_agent-workflow-engine-mandatory.md
  - adr_02_01_002_platform-config-isolation.md
  - adr_02_02_003_agent-runtime-tool-registry-routing-authority.md
  - adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md
  - adr_02_05_008_db-seven-sqlite-store-separation.md
  - deployment_01_deployment.md
  - agent_08_04_configuration-mcp-approval-obs.md
  - agent_10_04_operations-and-observability-validation-and-troubleshooting.md
  - governance_03_issue-and-uncertainty-management.md
  - adr_01_index.md
  - governance_01_documentation-policy.md
---

# ADR-004: Failure Handling Policy Across Environments

## Keywords

- failure handling
- environment policy
- startup validation
- health check

## Status

Accepted

## Summary

Single common failure handling policy for every environment (Decision Group 1); environment names change no safety/validation behavior. Failures are classified as safety/integrity failures (always Fail-Fast/Fail-Closed) or availability failures. Mandatory component unavailability aborts startup; only availability failures of non-mandatory components permit continued startup in partial-availability state. Fallback is prohibited without exception.

## Context

### Problem

Environment names must not change startup validation or Fail-Fast/Fail-Closed boundaries. Treating every dependency uniformly as mandatory lets a temporary unavailability of a peripheral component block startup entirely. Safety/integrity failures must always be Fail-Fast/Fail-Closed; availability failures of components not compromising core safety/integrity may permit continued startup on explicit criteria.

### Constraints

- Execution on a single host with one Agent process and multiple MCP server processes is assumed
- Startup validation of the Agent process runs before the Agent accepts work, so its outcome decides whether the process starts
- Security requirement: safety/integrity failures must never be downgraded to warnings or partial availability
- Operational requirement: the disabled state and reason of a non-mandatory component must be observable
- Safety, validation, authentication, authorization, approval, Routing, and data integrity requirements must not be relaxed by choosing an environment name or changing the configuration

## Assumptions

- Target environment: single host, one Agent process and multiple MCP server processes
- Expected scale: limited concurrency
- Trust boundary: privileges granted only within each process
- External dependencies: MCP servers, the Embedding service, external search and RAG services, and the Observability output destination (classified as mandatory or non-mandatory by the per-server `required` field and its classification table in `agent_08_04` (MCP Configuration))
- Re-evaluate if assumptions no longer hold: multi-host configuration, distributed execution, integration with an external orchestrator or service supervisor

## Decision

### Group 1: Common Policy Across Environments

1. Single common failure handling policy for every environment. No environment-specific policies.
2. Target environments: every environment where the system runs.
3. Environment names change none of: startup validation, auth/authz, Allowlist enforcement, approval control, Tool ownership, Routing, resource-scope validation, DB integrity, Workflow requirements, Fail-Fast/Fail-Closed conditions.

Registered exception (empty `path_denylist`, GitHub server): an empty `path_denylist` in the GitHub server configuration remains permitted at config load and denies no paths, although this group requires identical Allowlist enforcement in every environment and every other GitHub boundary control is fail-closed. This exception is recorded here as the only permitted empty-safety-list relaxation in the platform. With an empty list no path is denied by pattern, and the remaining GitHub boundary controls stay in force: an empty `allowed_repos` denies every repository, an empty `protected_branches` refuses startup, and `require_pr_review`, `max_file_size_kb`, and `allow_global_search` continue to apply.

### Group 2: Failure Classification

4. Failures classified into two kinds: "safety/integrity failures" and "availability failures". Used to decide impact boundary; not used to relax safety/integrity requirements.
5. Safety/integrity failures include: duplicate Tool ownership, missing/invalid Workflow definition, DB connection failure/schema inconsistency, Config Isolation violations, invalid auth/authz/Allowlist/Safety Tier config, a server security-posture `FAILED` result reported by the owning MCP server, missing Secrets, invalid Tool argument schemas, invalid resource-scope definitions, unestablishable approval control, RuntimeToolRegistry initialization failure, undeterminable Tool ownership uniqueness, undeterminable safe Routing destination, unverifiable execution preconditions, data integrity failures.
6. Safety/integrity failures must not be converted to: partial availability, warning-only continuation, continued execution after disabling a component, Fallback, or No-op treated as success.
7. Availability failures may include: unavailability of MCP server, Embedding service, external search, external RAG service, Observability output destination, other dependency reachability failures. The RAG derived-index consistency results are not availability failures, and item 8 does not apply to them: Degraded consistency findings, a consistency check that fails, and a consistency check that times out are warnings, startup continues, and no function is disabled. Fatal consistency findings remain safety/integrity failures.
8. An availability failure alone does not permit startup to continue. Continuing startup permitted only when all hold: target component explicitly classified as non-mandatory, failure localized to that component, every affected function can be safely disabled, no safety/integrity control relaxed, resulting partial-availability state observable.

### Group 3: Component Mandatoriness Classification

9. **Criteria for mandatory components**: a component is mandatory if any applies: required to start/complete core processing; establishes auth/authz/approval/Routing/auditability/Config Isolation/persistence/data integrity; absence prevents operations from being safely rejected; absence could cause incorrect success result; owns canonical state for core processing; an Accepted ADR explicitly defines it as mandatory; failure cannot be safely isolated from other mandatory components.
10. **Criteria for non-mandatory components**: a component may be non-mandatory only if all true: absence does not prevent safe core processing; absence bypasses none of auth/authz/approval/Routing/audit/Config Isolation/data integrity controls; failure can be localized to known set of functions; related functions/Tools can be reliably disabled; calls targeting the function can be rejected Fail-Closed; disabled state and impact are observable; other mandatory components remain safe and internally consistent.
11. A component must not be treated as non-mandatory merely because startup is technically possible.
12. When a component's mandatoriness is undefined or cannot be determined: do not assume non-mandatory. Do not use undefined classification as grounds for continuing startup. Treat as unresolved design/configuration error.
13. **Division of classification responsibility**: this ADR defines classification criteria and failure handling contract. Approved classification of each MCP server is recorded in the classification table of `agent_08_04` in machine-readable form at `registry/component_mandatoriness.yaml`; the `agent_08_04` table is generated from it; the `required` field in `config/agent.toml` must match it. Configuration provides effective values only within the range that classification permits. Startup validation verifies effective classification before using it to decide whether startup continues. Configuration alone cannot weaken a mandatory component to non-mandatory without an approved architecture or Specification change.

A posture `FAILED` result is a safety/integrity failure under Group 2 item 5, not an availability failure under item 7. The conditions of item 8 are therefore not all met for such a result: continuing would relax a safety control. A server configured `required = false` does not permit startup to continue past a posture failure, and the server is not treated as disabled; startup aborts.

### Group 4: Startup Fail-Fast Boundary

14. Fail-Fast at startup (startup aborted): Missing/Invalid Workflow definition; Required DB connection failure; DB Schema inconsistency; RuntimeToolRegistry initialization failure; Duplicate Tool ownership; Unavailable required MCP server; Invalid auth/authz/Allowlist/Safety Tier config; Missing Secret; Config Isolation violation; Unestablishable approval control; Environment configuration validation failure; Undeterminable component mandatoriness (no matching entry in the mandatoriness registry).

### Group 5: Runtime Fail-Closed Boundary

15. Fail-Closed at runtime (processing rejected): Unknown/Disabled/Unavailable Tool; Ambiguous Tool ownership; Invalid Tool arguments; Missing required approval; Auth/authz failure; Resource-scope validation failure; Allowlist validation failure; Unverifiable execution preconditions; Undeterminable safe execution destination; Request targeting disabled non-mandatory component.
16. Rejected operation must return failure/rejection result. Must not be converted to No-op treated as success. Routing by name inference prohibited. Must not fall back to static Registry. Unless an Accepted ADR explicitly permits, must not redirect to another Tool. Observable reason must be recorded.

### Group 6: Behavior of Mandatory Components

17. When a mandatory component unavailable: abort startup. Make failure and reason observable. Do not silently disable. Do not perform Fallback.

### Group 7: Behavior of Non-Mandatory Components

> **Applicability:** Every component in `registry/component_mandatoriness.yaml` is classified `required`, so items 18-19 and INV-09 describe behavior no current configuration triggers. They remain in force as written and are inapplicable until the first component is classified non-required (an explicit owner decision per Decision Group 3 item 13). Removal trigger: that first non-required classification in `registry/component_mandatoriness.yaml`. The approval basis is recorded in the Approval Record.

18. When an availability failure occurs in a non-mandatory component: disable component. Permit system to continue startup in partial-availability state. Exclude component's Tools/functions from executable exposure set. Reject new calls targeting those Tools/functions. Report disabled state, failure reason, affected functions, startup-continuation reason. Expose state through currently approved Diagnostics/Observability mechanisms. Do not report system as fully available.
19. If a safety/integrity failure occurs in same component, continuing startup prohibited. Being classified as non-mandatory is not an exemption from safety/integrity failures.

### Group 8: Observability of Partial Availability

20. Disabled state, failure reason, affected functions, and startup-continuation decision observable through currently approved Diagnostics, Health Checks, logs. System in partial-availability state must not be reported as fully available.

### Group 9: Tool Visibility and Execution Boundary

21. Tools associated with a disabled component: must not be presented to LLM as executable; must not be Routable for new calls; must not be executable; must have observable disable reason.
22. ADR-003 remains authority for `RuntimeToolRegistry`, Tool ownership, Routing, static availability, Dynamic Health, LLM visibility, separation of approval state, execution eligibility, Reload/Rediscovery behavior. This ADR defines only failure-handling consequences of how these concepts relate to component mandatoriness classification; does not redefine ADR-003's decisions.
23. Routing decisions based on static `ToolRegistry` or `tool_names`, Routing fallback to static Registry, and Routing by name inference are not reintroduced. The permitted diagnostic use of the static `ToolRegistry` as startup Drift validation input is defined by ADR-003 Decision Detail #15 (approval pending, AAL-021).
24. Distinguish between a component unavailable because of startup classification (disabled due to non-mandatory availability failure) and one dynamically unavailable after startup due to Dynamic Health. Former relates to ADR-003's "static availability" affecting LLM visibility/Routing eligibility. Latter relates to ADR-003's "Dynamic Health", affects only runtime success/failure, does not automatically change LLM visibility. This ADR does not merge/collapse this distinction defined by ADR-003.

### Group 10: Fallback Boundary

25. Fallback prohibited without exception.
26. A failed execution path is never replaced by another path (Destination substitution); the failure is surfaced as Fail-Fast, Fail-Closed, or the explicit partial-availability state. The following are not Fallback: an in-component degraded mode that uses the same data and the same component (for example Vector retrieval degrading to FTS retrieval inside the RAG component), and operational cleanup, replay, idempotency, and default-value handling that do not replace the failed destination.
27. Ordinary empty RAG result does not trigger any substitute path. Safety/integrity failure must not trigger availability handling that bypasses auth/authz/approval/Allowlist/Routing/data integrity controls.

### Scope

- **Components**: `StartupOrchestrator`, `McpToolDiscoveryService`, `ProductionConfigValidator`, `McpServerHealthRegistry`
- **Processes**: entire Agent process
- **Data**: startup check results, MCP server state, Tool ownership info, approval state
- **Environments**: every environment where the system runs. No environment-specific differences.
- **APIs/paths**: `StartupOrchestrator.run()`, `McpToolDiscoveryService.discover_all()`, `ProductionConfigValidator.validate()`

### Out of Scope

- Failure detection details for individual MCP servers
- Failure detection details for OTel output destinations
- Startup Orchestrator's own precondition checks (Health Checks, pre-startup validation)
- Existing StartupCheckStatus (OK/WARNING/FATAL/SKIPPED) removal
- Existing pipeline.add_fatal()/add_warning() removal
- Concrete mandatory/non-mandatory assignment of individual components (recorded in the classification table of `agent_08_04`)
- New configuration keys or configuration models
- RuntimeToolRegistry, Routing, availability concepts redesign (ADR-003)

## Rationale

### 1. Primary Reason for Adoption — Security

Safety/integrity failures are always Fail-Fast (at startup) or Fail-Closed (at runtime), preventing Security Controls from being bypassed by the choice of environment name.

### 2. Second Reason for Adoption — Data Integrity

Aborting startup unconditionally when a mandatory component is unavailable prevents processing from proceeding without canonical state or Config Isolation/approval control.

### 3. Third Reason for Adoption — Predictability

A single common policy guarantees the same conditions produce the same results (Fail-Fast/Fail-Closed/continue) in every environment, increasing predictability for operators.

### 4. Availability

Uniformly aborting all of startup even for availability failures of non-mandatory components needlessly stops functions that do not affect core safety and integrity. Permitting partial availability only under explicit criteria secures the necessary availability.

### 5. Operability

Making the reasons for component disabling and partial availability explicitly observable prevents unavailable functions from appearing available and makes incident response easier.

### 6. Non-Persistence of Startup Validation Results

The startup validation results built by `StartupOrchestrator` are an in-memory aggregate rebuilt at every process startup, intentionally not persisted. Keeping a history of past startups is outside the scope of this Decision; only the decision at each startup is valid.

## Alternatives Considered

### Alternative A: Separate failure-handling policies per Environment Profile

- **Advantages:** Less friction during development
- **Disadvantages:** Behavioral differences between environments can lead to unintended relaxation of safety; It becomes hard to predict which guarantees hold in which environment
- **Reason for Rejection:** Prioritizing Security and Predictability, a single common policy whose guarantees do not change with the environment name was adopted.
- **Reconsideration Conditions:** Friction during development becomes a serious Availability problem

### Alternative B: Treat every dependency as required

- **Advantages:** Simple rule; No risk of misclassification
- **Disadvantages:** Even a temporary failure of a peripheral component that does not affect core processing stops startup as a whole; Operational flexibility is lost
- **Reason for Rejection:** Prioritizing Availability, partial availability was permitted under explicit criteria for components that do not affect core safety and integrity.
- **Reconsideration Conditions:** The operational cost of the classification criteria turns out to exceed the actual availability improvement

### Alternative C: Continue startup after any dependency failure

- **Advantages:** Startup interruptions are minimized
- **Disadvantages:** It would allow continuing even through safety/integrity failures, which carries a significantly high Security risk
- **Reason for Rejection:** Security is the top priority; safety/integrity failures are always Fail-Fast/Fail-Closed.
- **Reconsideration Conditions:** Not applicable (permitting continuation through safety/integrity failures is not reconsidered)

### Alternative D: Allow only explicitly classified non-required components to be disabled

- **Advantages:** Because the classification criteria are explicit, arbitrary continuation decisions are prevented; It can be handled independently of safety/integrity failures
- **Disadvantages:** There is a cost to maintaining the classification of each component; A misclassification could either prevent a necessary startup abort or needlessly disable an available function
- **Reason for Rejection:** Not rejected; this is the approach adopted by this ADR. It is listed for comparison.

### Alternative E: Dynamic failure policy based on real-time risk assessment

- **Advantages:** More flexible failure response
- **Disadvantages:** Requires a complex implementation; Risk of misjudgment in real-time assessment; Unpredictable behavior
- **Reason for Rejection:** Rejected to prioritize Predictability and Maintainability, because static classification criteria were judged sufficient.
- **Reconsideration Conditions:** The accuracy of real-time risk assessment is proven and the operational cost exceeds an acceptable level

## Consequences

### Positive Consequences

- Single consistent failure handling policy across all environments
- No safety relaxation through environment names
- Startup and execution boundaries predictable
- Startup can continue when only non-mandatory components unavailable
- Unavailable functions excluded from executable exposure set
- Partial-availability state observable
- No Fallback path exists

### Negative Consequences

- Component mandatoriness must be defined and maintained
- Misclassification can cause unnecessary startup abort or inappropriate disabling of mandatory function
- Partial availability requires support in Diagnostics, Health Checks, and logs
- Startup validation more comprehensive
- Every environment must meet same safety requirements
- Operators must distinguish availability failures from safety/integrity failures when responding
- A misconfigured non-required server now blocks startup, so operators must fix that server's own configuration rather than rely on `required = false`

## Invariants

- INV-01: Single common failure handling policy for every environment
- INV-02: Environment names do not relax safety/validation requirements
- INV-03: Missing/invalid Workflow → abort
- INV-04: Duplicate Tool ownership → abort
- INV-05: Required DB connection failure or Schema inconsistency → abort
- INV-06: RuntimeToolRegistry initialization failure → abort
- INV-07: Failures of authentication, authorization, Allowlist, Safety Tier, Config Isolation, or establishing approval control are all Fail-Closed (Fail-Fast) at startup
- INV-08: If a mandatory component is unavailable, startup is aborted
- INV-09: A non-mandatory component can be disabled only in the case of an availability failure; the subprocess spawn path is covered by Exceptions
- INV-10: Safety/integrity failures not converted to partial availability
- INV-11: Tools related to a disabled component are not presented to the LLM as executable
- INV-12: Tools related to a disabled component cannot be executed
- INV-13: The partial-availability state and its reason are observable
- INV-14: If a component's mandatoriness is undefined, startup is not permitted to continue
- INV-15: Fallback is prohibited without exception
- INV-16: No path in `scripts/` substitutes another Destination for a failed one

### Alignment with INV-01 and INV-02

The unconditional startup checks enforce INV-01 and INV-02 at startup time:

1. **INV-01**: the same strict checks run in every environment; for example, a missing required configuration file (`agent.toml`) raises `ConfigMissingError` (Explicit in code — `scripts/shared/config_loader.py`).
2. **INV-02**: the startup safety checks have no toggle: tool-definition mismatch and routing drift are always fatal, independent of any environment name, and an unrecognized configuration key is rejected as an unknown key (`scripts/agent/production_config_validator.py`).

## Exceptions

- An Agent-launched MCP subprocess that fails to start after its single retry aborts startup regardless of `required`. This exception holds only while every MCP server with `startup_mode = "subprocess"` is classified required; startup validation rejects a configuration in which such a server sets `required = false`. Before any subprocess server is reclassified non-required, the spawn path must apply `required` to spawn failures, and this exception must be removed. Approval: `### Approval Record`.
- **Retryable fail-open (overlay-only `store_error`).** For a *retryable* dispatch-capable MCP tool whose `mcp_dedup.sqlite` is unavailable or freshly recreated, the MCP layer (final pre-handler enforcement, owner lease, terminal evidence) proceeds overlay-only with a `store_error` marker instead of failing closed. Registered exception with rationale: a retryable tool is replayable on recovery by the Agent's retry orchestration, so the fail-open preserves availability without risking an unreplayable duplicate; the non-retryable counterpart fails closed (see ADR-008). Applies to the empty-store and lookup-exception paths (`scripts/mcp_servers/dispatch.py`).
- **Post-open write-failure warning-only (retryable).** For a *retryable* tool, a failed write to `mcp_dedup.sqlite` after a successful open (e.g. a failed `record_pending`) is warning-only rather than fail-closed. Registered exception with rationale: the pending record for a retryable call is not authoritative terminal evidence — the call is replayable by the Agent's retry orchestration, so warning-only risks no unreplayable duplicate; the non-retryable counterpart fails closed (`scripts/mcp_servers/dispatch.py` `_store_op()`).

## Verification

### Automated Tests

| Test | Verifies | Type | Blocking | Implementation |
|---|---|---|---|---|
| Missing/invalid Workflow → abort | INV-03 | Integration | Yes | Confirmed |
| Inconsistent DB Schema → abort | INV-05 | Integration | Yes | Confirmed |
| Duplicate Tool ownership → abort | INV-04 | Integration | Yes | Confirmed |
| Initialization failure of RuntimeToolRegistry, failure of a required DB connection, and failures of authentication/authorization/Allowlist/Safety Tier/Config Isolation/establishing approval control abort startup | INV-06, INV-07 | Integration | Yes | Partial by phase — Fail-Fast confirmed at startup for Allowlist, Safety Tier, Config Isolation, required DB connection, RuntimeToolRegistry init via the startup validation pipeline and `ProductionConfigValidator.validate()`; Fail-Closed confirmed at runtime for unknown/disabled Tool, ambiguous ownership, invalid args, missing approval, auth/authz, resource-scope, allowlist. Full authentication flow, Secrets, approval-control establishment, duplicate Tool ownership lack a single crosscutting startup test; manual-reason fallback. Tests: `tests/agent/test_production_config_validator.py`, `tests/agent/test_failure_handling_policy_cross_cutting.py` |
| Unavailability of a mandatory component (such as a required MCP server) aborts startup | INV-08 | Integration | Yes | Confirmed (the TestDiscoverAllUnreachableServers suite in `tests/agent/services/test_mcp_tool_discovery.py`) |
| An availability failure of a non-mandatory component permits startup to continue and disables that component | INV-09 | Integration | Yes | Confirmed (the TestDiscoverAllUnreachableServers suite in `tests/agent/services/test_mcp_tool_discovery.py`; spawn path: see Exceptions) |
| Safety/integrity failures not converted to partial availability | INV-10 | Regression | Yes | Partial by phase — each class yields a startup abort (Fail-Fast) or runtime reject (Fail-Closed); none permits continued partial availability. The non-mandatory availability-failure path (disable + exclude from executable exposure) is tested via `McpToolDiscoveryService.discover_all()` and the unified `required` field; the safety/integrity guarantee has no single crosscutting test. Tests: `tests/agent/test_production_config_validator.py`, `tests/agent/test_failure_handling_policy_cross_cutting.py` |
| Calls to Tools of disabled component → rejected | INV-11, INV-12 | Unit | No | Confirmed |
| No Fallback path | INV-15, INV-16 | Manual Review | No | Manual-release-review decision: automated fallback-path detector rejected because "fallback" appears as defensive default-value/best-effort patterns across production sources, so a pattern-based check yields unmanageable false positives. Manual audit retained as the controlling gate |
| A server posture `FAILED` result aborts startup even when the server is `required = false` | INV-07, INV-09, INV-10 | Integration | Yes | Confirmed (`tests/agent/test_mcp_health_posture.py`, `tests/agent/test_failure_handling_policy_cross_cutting.py`) |
| Undefined component mandatoriness must not be treated as non-required; startup aborts (Decision #12) | INV-14 | Unit | Yes | `tests/shared/test_mcp_config.py::TestRequiredDefault`, `tests/shared/test_component_mandatoriness.py`, `tests/agent/test_startup_validation.py::TestComponentMandatorinessAbort` |

### Startup Validation

- Validation of environment configuration (the same validation items apply regardless of environment name)
- Validation of each component's effective mandatoriness classification
- Decision on whether startup can continue based on failure classification
- Each MCP server's published Security Posture is read from its own `/health` before Tool Discovery and Registry construction, and a `FAILED` result is classified as a safety/integrity failure whatever the server's `required` value

### Deployment Validation

- Check the failure handling policy configuration before and after deployment
- Confirm that Fail-Fast is effective for mandatory components

### Runtime Monitoring

- Health Check: MCP server health checks
- Metrics: number of disabled components and Tools
- Logs: failure classification results, startup-continuation reasons, disable reasons
- Alert conditions: safety/integrity failures

### Manual Review

- Review of changes to the failure policy
- Review of component mandatoriness classification
- No automated test directly verifies INV-01 (single common failure handling policy); INV-02 and INV-13 have no dedicated entry in the list above
- INV-14 (no startup continuation with undefined mandatoriness) verified by unit tests: the default `required` handling (`tests/shared/test_mcp_config.py::TestRequiredDefault`), the registry loader and its unknown-component error (`tests/shared/test_component_mandatoriness.py`), and the unmocked startup abort for an unknown configured server and a missing or invalid registry (`tests/agent/test_startup_validation.py::TestComponentMandatorinessAbort`)
- INV-15/INV-16 cross-cutting audit (no fallback exists in `scripts/`):
  - **Why not automated**: "fallback" appears throughout production code in defensive patterns (default-value substitution, best-effort cleanup) not Destination substitution; pattern-based detector would produce unmanageable false positives.
  - **Procedure**: search production sources for fallback paths and classify each as a Destination substitution (a violation; file a follow-up issue) or a defensive default/within-component degradation (outside this ADR's scope).
  - **Classification of known paths**:
    - **Orchestrator workflow loading** (`orchestrator.py`): no fallback exists. A workflow definition that fails to load aborts Orchestrator construction, consistent with INV-03.
    - **Vector-to-FTS degradation** (`retriever.py`): accepted current behavior. Rationale: vector→FTS is a within-database mode switch (both modes read the same `episodic_events` table, through its derived FTS and vector tables), not a Destination substitution.
    - **MQE, Rerank, and Refiner degradation**: each degrades within the same in-process pipeline (original query, RRF order, raw chunks), not a Destination.
  - **Automated fallback registry: not adopted.** Scope is unbounded, so a registry cannot be kept complete or trustworthy; the manual audit above remains the controlling gate.
  - **Cadence**: at each release review, and when a change introduces fallback or Destination substitution.
  - **Owner**: Repository owner.

## Implementation Notes

- For the non-persistence of startup validation results, see "6. Non-Persistence of Startup Validation Results" in the Rationale section of this document.
- Retry policy for an unreachable MCP server: live `/v1/tools` discovery (`scripts/agent/services/mcp_tool_discovery_fetch.py::_fetch_server_tools()`) does not retry; subprocess startup retries once after a fixed delay (`scripts/agent/startup_mcp_starter.py::McpServerStarter`, through `retry_once_with_delay()`). Subprocess readiness is polled by `HttpServerLifecycleManager._health_poll_until_ready`.
- When a subprocess fails to start after the retry, `retry_once_with_delay()` re-raises the second failure with a `[fatal]` prefix and startup aborts regardless of `required` (Explicit in code — `scripts/agent/startup_mcp_starter.py`, `scripts/agent/shared/retry_helper.py`). This is the spawn-failure exception listed in Exceptions.
- A stamped EventBus database whose shape differs from the canonical shape, or an EventBus process that is not ready, is a safety/integrity failure: it is refused at startup and not reported as started (Fail-Fast; the mechanism is in ADR-006).

## Known Deviations

Not applicable

## Review Triggers

Re-evaluate when:

- Operational scale/concurrency changes significantly
- Deployment changes from single host to multiple hosts/distributed configuration
- Security/audit requirements change
- Performance targets/resource constraints change
- External protocol/adopted library changed or discontinued
- Failure history shows assumptions no longer valid
- Reasons for rejecting an alternative no longer hold
- Component mandatoriness classification criteria change
- An MCP subprocess server is to be reclassified non-required (the spawn-failure exception must be removed first)
- A change introduces a Fallback or Destination substitution
- The Security Posture contract changes how posture failures are classified as safety/integrity failures (linked with ADR-002 and ADR-003)

## Approval

### Required Reviewers

- Architecture Owner
- Affected Component Owner
- Security Reviewer: when security impact
- Ops Reviewer: when ops/monitoring/recovery affected
- Data Owner: when data/schema/retention affected

### Approval Record

- **Approved By**: Task-level approval decision (repository owner; individual reviewer names not recorded)
- **Approval Date**: Not recorded (individual approval dates not recorded for task-level approval decision)
- **Approval Reference**: `docs/00_governance/governance_01_documentation-policy.md` ADR Acceptance Evidence Standard
- **Current Decision Approval**: Task-level approval decision (repository owner instruction) covers the current decision text as of 2026-10-13; individual reviewer names are not recorded.
- **Current Decision Approval**: Task-level approval decision by the repository owner acting as `@lead`, given in the task `memo-issue.md` (Part 1, AAL-002), covers Decision Group 10: a failed execution path is not replaced by another destination; an in-component degraded mode that uses the same data and component (such as Vector-to-FTS retrieval) is not destination substitution; and operational cleanup, replay, idempotency, and default-value handling are not Fallback unless they replace the failed destination. No approval date is recorded because the task context gives none; individual reviewer names are not recorded.
- **Current Decision Approval**: Task-level approval decision (repository owner instruction) of 2026-11-10 (option B) covers the Group 7/INV-09 applicability statement added here; individual reviewer names are not recorded.
- **Current Decision Approval (amendment, 2026-12-04)**: The INV-14 verification text that cites the startup-abort and registry tests. Approved by the maintainer (individual reviewer names are not recorded); reference: Maintainer statement, session of 2026-12-04 (`docs/00_governance/governance_01_documentation-policy.md` ADR Acceptance Evidence Standard). Was AAL-003.
- **Current Decision Approval (amendment, 2026-12-04)**: The classification of the RAG derived-index results as availability failures in Decision Group 2 item 7: Degraded consistency findings, a failed consistency check, and a timed-out consistency check are warnings and startup continues; Fatal consistency findings remain safety/integrity failures. This approval did not answer whether every affected function can be safely disabled; the 2026-12-06 amendment below closes that question. Approved by the maintainer (individual reviewer names are not recorded); reference: Maintainer statement, session of 2026-12-04 (`docs/00_governance/governance_01_documentation-policy.md` ADR Acceptance Evidence Standard). Was AAL-019.
- **Current Decision Approval (amendment, 2026-12-04)**: Stating the ADR-008 store count in the Related ADRs entry as seven stores, following the ADR-008 title. Approved by the maintainer (individual reviewer names are not recorded); reference: Maintainer statement, session of 2026-12-04 (`docs/00_governance/governance_01_documentation-policy.md` ADR Acceptance Evidence Standard).
- **Current Decision Approval (amendment, 2026-12-06)**: The Group 1 registered exception for an empty `path_denylist` in the GitHub server configuration is approved as written, together with the statement of the controls that remain in force; the maintainer decided that no further rationale is required for it, which closes the open request for one. Approved by the repository owner (individual reviewer names are not recorded); reference: Maintainer statement, session of 2026-12-06 (`docs/00_governance/governance_01_documentation-policy.md` ADR Acceptance Evidence Standard).
- **Current Decision Approval (amendment, 2026-12-06)**: The RAG derived-index consistency results in Decision Group 2 item 7 are reclassified: Degraded consistency findings, a failed consistency check, and a timed-out consistency check are not availability failures and item 8 does not apply to them; they are warnings, startup continues, and no function is disabled, while Fatal consistency findings remain safety/integrity failures. This replaces the availability-failure classification of the 2026-12-04 amendment above and closes the open question of whether every affected function can be safely disabled. Approved by the repository owner (individual reviewer names are not recorded); reference: Maintainer statement, session of 2026-12-06 (`docs/00_governance/governance_01_documentation-policy.md` ADR Acceptance Evidence Standard).
- **Current Decision Approval (amendment, 2026-12-06)**: The three Exceptions are approved as written: the Agent-launched MCP subprocess that fails to start after its single retry aborts startup regardless of `required`; the retryable fail-open (overlay-only `store_error`) when `mcp_dedup.sqlite` is unavailable or freshly recreated; and the retryable post-open write-failure warning-only, each with its non-retryable counterpart failing closed. Approved by the repository owner (individual reviewer names are not recorded); reference: Maintainer statement, session of 2026-12-06 (`docs/00_governance/governance_01_documentation-policy.md` ADR Acceptance Evidence Standard).

This ADR's `Accepted` status uses the task-level approval decision defined by the governance document above as its acceptance evidence. No formal Approval Record with individual reviewer names and approval dates has been created.

## Related ADRs

- ADR-001: Mandatory Workflow Engine — missing/invalid Workflow → Fail-Fast
- ADR-002: Per-Process Configuration Ownership and Config Isolation — Config Isolation violation → Fail-Fast
- ADR-003: RuntimeToolRegistry as the Sole Routing Authority — RuntimeToolRegistry init failure → Fail-Fast; authority for Tool visibility/Routing/Dynamic Health
- ADR-006: EventBus SQLite Persistence and SSE Delivery — EventBus readiness and shape failures are classified under this policy
- ADR-008: Seven SQLite Stores: Separation and Lifecycle — dedup-store availability failures reference this ADR's separation decisions

## Implementation References

- `scripts/agent/startup.py` — `StartupOrchestrator.run()`
- `scripts/shared/mcp_config.py` — `McpServerConfig`
- `scripts/agent/production_config_validator.py` — `ProductionConfigValidator.validate()`
- `scripts/agent/services/mcp_tool_discovery.py` — `McpToolDiscoveryService.discover_all()`
- `scripts/shared/mcp_health.py` — `McpServerHealthRegistry`
- `scripts/agent/services/mcp_health.py` — `check_service_health()`
- `scripts/agent/startup_mcp_starter.py` — `McpServerStarter`
- `scripts/agent/shared/retry_helper.py` — `retry_once_with_delay()`
- `scripts/agent/http_lifecycle.py` — `HttpServerLifecycleManager._health_poll_until_ready()`
- `config/agent.toml` — configuration file
- Tests — `tests/agent/shared/test_startup_validation_pipeline.py`, `tests/agent/test_startup.py`

## Completion Checklist

Acceptance conditions and their current state.

- [x] Problem is clear
- [x] Decision is single primary design decision
- [x] Decision uses clear terms (mandatory/prohibited/canonical/Fallback)
- [x] Adoption reasons from non-implementation perspectives
- [x] Alternatives and rejection reasons recorded
- [x] Positive consequences recorded
- [x] Negative consequences recorded
- [x] Invariants defined
- [x] Each Invariant has Verification
- [x] Automatable verification does not rely only on Manual Review (gaps: Verification > Manual Review)
- [x] Relationship with existing ADRs recorded
- [x] ADR does not contradict related Specifications
- [x] Discrepancies registered as Known Issues
- [x] Owner and required Reviewers defined
- [x] Review Triggers recorded
- [x] ADR registered in index and related Document Guides
