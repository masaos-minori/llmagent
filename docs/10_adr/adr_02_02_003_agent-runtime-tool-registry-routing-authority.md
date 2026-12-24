---
title: "ADR-003: RuntimeToolRegistry as the Sole Routing Authority"
area: governance
tags:
  - system
  - tool-routing
  - runtime-tool-registry
related:
  - adr_02_02_001_agent-workflow-engine-mandatory.md
  - adr_02_01_002_platform-config-isolation.md
  - mcp_03_01_dispatch-and-routing.md
  - mcp_03_02_tool-registry.md
  - mcp_03_06_tool-runtime-availability-metadata.md
  - agent_06_01_tool-execution-and-approval-execution.md
  - shared_03_03_runtime_and_execution-llm-and-mcp-clients.md
  - adr_02_01_004_platform-environment-failure-handling-policy.md
---

# ADR-003: RuntimeToolRegistry as the Sole Routing Authority

## Keywords

- runtime tool registry
- routing authority
- drift validation
- tool discovery

## Status

Accepted

## Summary

The authority that determines the target MCP server from a Tool name is consolidated into
`RuntimeToolRegistry`, preventing duplicated routing through static definitions, configuration, and
Discovery results.
At startup, Tool definitions obtained from each MCP server are normalized and registered as
`RuntimeTool`, and `ToolRouteResolver` references only `RuntimeToolRegistry`.
The static `ToolRegistry`, Tool name lists in configuration, and Tool definitions in the LLM Prompt
are not used for runtime Routing.

`RuntimeToolRegistry` is the sole authority for Tool ownership, Routing, LLM-visibility metadata,
and the declared values used by execution eligibility; `ToolRouteResolver` resolves a Tool name
through it only.
Dynamic Health is owned by the Dynamic Health Subsystem (`McpServerHealthRegistry`, `ToolExecutor`),
which has no authority over LLM visibility.
Approval is owned by the Approval Subsystem (`agent/tool_policy.py`, `agent/tool_approval.py`) as a
per-call decision applied after Routing is resolved.
These concepts are distinct and are not merged into a single "enabled/disabled" flag.
Approval risk and execution eligibility derive from the `agent_safety_tier` and write attributes
each tool's producer declares on its `RuntimeTool` entry, not from per-tool configuration maps
(Decision Details #2, #8, #9, #14).

## Context

### Problem

When routing from a Tool name to an MCP server happens through multiple paths, ownership conflicts and unexpected Tool routing occur. Specifically, there are the following problems.

- If both `ToolRegistry` (static definitions) and `RuntimeToolRegistry` (live Discovery) have routing authority, ownership of the same Tool name can conflict
- If the `tool_names` list in a configuration file acts as a routing input, mismatches between configuration and Discovery results cause unexpected routing
- Routing an unregistered Tool by inferring from naming conventions allows Security Controls to be bypassed
- When multiple MCP servers expose the same Tool name, it becomes unclear which one to route to
- Tool definition existence, Discovery, LLM visibility, Routing ownership, static
configuration-derived availability, dynamic server health, approval state, and execution eligibility
are distinct concepts; when they are implicitly merged into a single "enabled/disabled" flag, code
references the wrong concept, or documentation describes processing stages as filtering when they
actually do not.
The same separation applies to the two policy inputs: the declared tier feeds approval risk, and the
declared tier and write attributes feed execution eligibility

### Constraints

- Execution on a single host with multiple processes is assumed
- In the deployment environment, Tool definitions must be obtained from each MCP server before startup
- Security requirement: execution of unregistered Tools must be rejected
- Data integrity: Safety Tier and Write attributes must reference the same values in Routing,
approval, and auditing.
Argument validation on the registered schema also fails closed: a tool schema that defines no
`properties` (or an empty `properties`) rejects any non-empty argument set
(`agent/tool_arg_validator.py`); `allow_extra_fields` on the `RuntimeTool` is the only per-tool
escape hatch
- Operational requirement: Discovery results are obtained once at startup and are not re-obtained until the Agent process restarts
- External dependencies: the `/v1/tools` endpoint of each MCP server

## Assumptions

- Target environment: a single host, multiple processes (one Agent process, each MCP server process)
- Expected scale: limited concurrency
- Trust boundary: privileges are granted only within each MCP server
- External dependencies: the MCP servers' `/v1/tools` endpoints
- Items to re-evaluate if the assumptions no longer hold: multi-host configuration, distributed
execution, integration with an external tool-definition store, adding or removing MCP servers
without restarting the Agent (Hot Reload)

## Decision

### Decision Details

1. At startup, Tool definitions obtained from each MCP server are normalized and registered as `RuntimeTool`.
2. `RuntimeTool` holds the policy fields its producer declares on the tool definition — Tool name,
owning MCP server, description, Input Schema, Read/Write classification (`is_write`,
`side_effect_class`), Safety Tier (`agent_safety_tier`), execution constraints (`requires_serial`,
`retry_policy`, `reconciliation_policy`, `idempotency_required`, `preview_capability`), and resource
scope declarations (`resource_scope_kind`, `resource_scope_keys`) — plus the policy-derived state
the registry applies to it, such as LLM visibility.
3. `ToolRouteResolver` references only `RuntimeToolRegistry`.
4. The static `ToolRegistry`, Tool name lists in configuration, and Tool definitions in the LLM Prompt are not used for runtime Routing.
5. Static definitions are limited to tests, expected values, and documentation generation; their only
runtime-adjacent use is startup Drift validation (Decision Detail #15).
They never supply a runtime value.
6. Unregistered Tools are not routed by inferring from naming conventions. There is no Fallback to the static Registry.
7. When multiple MCP servers expose the same Tool name, startup fails.
8. Safety Tier and Write attributes reference the same `RuntimeTool` in Routing, approval, and
auditing, and the value referenced is the one its producer declared on that entry; no configuration
map or static set supplies them.
9. Registry updates are limited to policy application (`RuntimeToolRegistry.apply_policy()`), which
builds a complete replacement mapping and installs it in a single assignment, so lookups never
observe a partially updated Registry.
`apply_policy()` applies allowlist policy only: it never applies a configuration-derived tier, and
the tier each entry carries remains the value its producer declared.
(Explicit in code — `scripts/shared/runtime_tool_registry.py`)
10. Defined, Discoverable, Owned, LLM-visible, Statically available, Dynamically available, Routable,
Approved, and Executable are distinct concepts and are not merged, without distinction, into a
single "enabled/disabled" flag.
11. Static availability (a value based on configuration, computed by each MCP server at Discovery time
and taken in once at startup by `McpToolDiscoveryService`) and Dynamic Health (server reachability
and Circuit Breaker state, continuously tracked during execution by
`McpServerHealthRegistry`/`ToolExecutor`) are separate subsystems.
Static availability controls whether a Tool is exposed to the LLM and whether it is eligible for
Routing; Dynamic Health controls whether an already Routable call succeeds at runtime.
A Tool that is statically enabled but dynamically Down stays visible to the LLM and Routable, and
fails only at runtime.
12. Dynamic Health state must not automatically change LLM visibility (such as `enabled_for_llm`).
13. An Approval requirement is not a kind of disabled Tool state.
Approval is owned by `agent/tool_policy.py`/`tool_approval.py` and is a per-call policy decision
applied after Routing is resolved (risk can vary with arguments); it must not be represented as, or
confused with, a disabled Tool.
14. Reflecting Discovery-derived Tool definitions (`raw_definition`, the static `status`, and so on)
requires a full restart of the Agent process.
Unless the currently approved specification explicitly defines Rediscovery, a Reload operation
updates only policy-derived fields such as allowlist-derived LLM visibility; the Safety Tier is a
declared value carried by the Tool definition and is not updated by Reload.
Reload behavior is described only to the extent currently supported.
15. The static `ToolRegistry` may be used only as input data for startup Drift validation (comparison of
the configured `tool_names` and the runtime `/v1/tools` responses by
`shared/tool_routing_validation.py`; the live `/v1/tools` check runs via
`agent/services/mcp_tool_discovery.py`).
This use is not a Routing decision itself; it is a diagnostic verification of the already determined
`RuntimeToolRegistry`-based Routing result whose drift finding aborts startup (ADR-004 INV-02), and
it does not change the principle that `ToolRouteResolver.resolve()` references only
`RuntimeToolRegistry` (Decision Detail #3, INV-02).
16. A server whose Security Posture is not accepted is excluded when `RuntimeToolRegistry` is
constructed, so its Tools are neither exposed to the LLM nor routable.
The exclusion is a Static Availability decision (Decision Detail #11): it is computed once at
startup from the posture each server publishes on its own `/health`, it is not a Dynamic Health
state, and it is not re-evaluated until the process restarts (Decision Detail #14).
For this rule a Security Posture that is not accepted is a `FAILED` result: ADR-004 treats a
`FAILED` posture as a safety/integrity failure that aborts Agent startup regardless of the server's
`required` value, and a `required = false` server does not permit startup to continue.
A server that is unreachable or not ready is also absent from `RuntimeToolRegistry`; that exclusion is not a
`FAILED` result, and whether it aborts Agent startup follows the availability rules of ADR-004.
This row restates only the registry-exclusion decision; ADR-004 owns the abort consequence and
remains the single normative authority for it.
17. Dynamic health hints are advisory error metadata and do not change the static visibility contract: a
tool is registered and exposed based on registration-time configuration (Decision 11), and a
transient health state only annotates an error result that the runtime already produced (Decision 12).
18. Retry classification for dispatch deduplication (the `retryable`/`non_retryable` class recorded by
`scripts/agent/tool_state_rows.py`; the dedup layer and its storage are owned by ADR-008) is owned by
each tool's declared `retry_policy`.
`RETRYABLE_TOOLS` in `shared/tool_constants.py` is reference data: it detects drift against the
declarations and never decides the class itself.
No configuration key supplies the retry class.
(Explicit in code — `scripts/agent/tool_call_identity.py::_classify_retry_class`,
`scripts/shared/mcp_dedup_config.py`)

### State and Effect

Exclusions are decided once at construction, with the reason `unavailable`, `disabled`, `posture`, or `capability`; `apply_policy()` rebinds LLM visibility only.

| State | Registration | LLM visibility | Routability | Execution behavior | Restart required |
|---|---|---|---|---|---|
| Configured disablement (`startup_mode=none`) | dropped, `disabled` | none | no | refused by the Agent's route resolver as a routing error (`server_unavailable`, `error_type="routing"`) | yes |
| Posture not accepted | dropped, `posture` | none | no | not executed; a `FAILED` posture aborts startup for any `required` value (ADR-004) | yes |
| Startup unavailability | dropped, `unavailable` | none | no | not executed; startup continues only for `required = false` | yes |
| Capability degradation | dropped, `capability` | none | no | not executed; no `diagnostics()` row | yes |
| Post-startup Circuit Breaker state | unchanged | unchanged (INV-07) | unchanged | the call fails at runtime | no |
| Restart-required recovery | recomputed only at a restart | unchanged | unchanged | unchanged | yes |

Evaluation order: the posture gate is read once per server from its own `/health`, then
`RuntimeToolRegistry` is constructed from that result and applies the exclusions, and the
startup-abort conditions owned by ADR-004 are evaluated for a `FAILED` posture.

### Responsibility Boundaries

- **RuntimeToolRegistry**: the current runtime authority for Tool ownership, Routing, LLM-visibility metadata, and execution-related metadata (Safety Tier, Write attributes, and so on).
- **MCP Live Discovery** (`McpToolDiscoveryService`): the current source of runtime Tool definitions. It calls each MCP server's `/v1/tools` once at startup.
- **Dynamic Health Subsystem** (`McpServerHealthRegistry`, `ToolExecutor`): the current subsystem responsible for reachability and Circuit Breaker state. It has no authority to change LLM visibility.
- **Approval Subsystem** (`agent/tool_policy.py`, `agent/tool_approval.py`): the current subsystem responsible for per-call approval and risk decisions after Tool resolution.

Being Discoverable or Owned alone does not mean the Tool is always Executable. It can fail or be rejected at runtime by Dynamic Health or an Approval decision.

### Scope

- **Target components**: `RuntimeToolRegistry`, `ToolRegistry`, `ToolRouteResolver`, `McpToolDiscoveryService`, `McpServerHealthRegistry`, `ToolExecutor`
- **Target processes**: the Agent process and each MCP server process
- **Target data**: Tool definitions, Discovery results, configuration files
- **Target Environment Profile**: production (the only supported execution mode; ADR-004 applies one failure-handling policy to every environment)
- **Target APIs or processing paths**: `RuntimeToolRegistry.resolve()`,
`RuntimeToolRegistry.llm_tool_definitions()`, `RuntimeToolRegistry.apply_policy()`,
`ToolRouteResolver.resolve()`, `McpToolDiscoveryService.discover_all()`

### Out of Scope

- Details of individual Tool definition schemas
- Per-MCP-server mandatoriness and failure policy (handled by a separate ADR)
- Implementation details of how each MCP server computes static availability (the responsibility of each MCP server itself; only referenced in this ADR)
- Redesign of the Approval Policy itself (owned by `tool_policy.py`/`tool_approval.py`; only referenced in this ADR)
- Adoption of Rediscovery through Hot Reload (Policy B) (an option that a future ADR may address; this ADR defines only the current policy, Discovery updates through a full restart)
- Monitoring and metrics design (handled by a separate ADR)

## Rationale

### 1. Primary Reason for Adoption — Security

To reject execution of unregistered Tools Fail-Closed.
If both static definitions and Discovery results are referenced, a Tool that exists only in a
configuration file can be routed to an unexpected MCP server.
If RuntimeToolRegistry is the only authority, a Tool whose Discovery failed is not executed.

### 2. Second Reason for Adoption — Data Integrity

Because Safety Tier and Write attributes reference the same values in Routing, approval, and
auditing, the approval decision matches the actual privileged operation.
If different paths reference different values, a contradiction arises in which an approved Tool
actually has Write privileges.

### 3. Third Reason for Adoption — Operability

Because the Routing authority is limited to one, it is always clear which path's value was actually
applied.
If both static definitions and Discovery results are referenced, it becomes unclear which path's
value was actually applied.

### 4. Fourth Reason for Adoption — Correctness / Maintainability

A single "enabled/disabled" concept carrying several meanings causes the misreferences described in
Context.
Explicitly distinguishing "static availability vs.
Dynamic Health" and "Approval vs. disabled state" prevents the cheap and likely mistake of writing a
Dynamic Health-driven feature into the same field as LLM visibility.

## Alternatives Considered

### Alternative A: Dual routing authority (ToolRegistry + RuntimeToolRegistry)

- **Advantages:** Redundancy when Discovery fails; Continued support for the legacy specification
- **Disadvantages:** Possible ownership conflicts; Unexpected routing due to mismatches between
configuration and Discovery results; Reduced safety for unregistered Tools; Inconsistent Safety Tier
and Write attributes
- **Reason for Rejection:** Rejected to prioritize Security and reject execution of unregistered Tools Fail-Closed.
- **Reconsideration Conditions:** The reliability of the Discovery mechanism improves significantly; Consistency between static definitions and Discovery results is guaranteed

### Alternative B: Dynamic tool registration at runtime

- **Advantages:** Flexible Tool management; Tools can be added at runtime
- **Disadvantages:** Difficulty keeping consistency with Tools being executed; More complex Security Controls; Risk of approval state becoming stale
- **Reason for Rejection:** Rejected to prioritize Data Integrity and guarantee consistency with Tools being executed.
- **Reconsideration Conditions:** Adding Tools at runtime becomes necessary; Dynamic updates of approval state become necessary

### Alternative C: No static definition at all

- **Advantages:** Simple structure; Low complexity
- **Disadvantages:** No expected values for tests and Drift validation; No seed data for documentation generation; New Tools cannot be pre-registered
- **Reason for Rejection:** Rejected to prioritize Operability, because expected values are needed for tests.
- **Reconsideration Conditions:** Discovery results alone allow sufficient verification; Test automation is sufficiently advanced

### Alternative D: Unify static availability and dynamic health into one `enabled` signal

- **Advantages:** Simple mental model; Only one flag to check
- **Disadvantages:** The list of LLM-visible Tools changes every time a Circuit Breaker trips, so
temporary network trouble destabilizes Tool availability as seen by the LLM; The impact is far
larger than that of a runtime error
- **Reason for Rejection:** The current separation is the safer design.
- **Reconsideration Conditions:** A new requirement arises that changes in Dynamic Health should be reflected in LLM visibility

### Alternative E: Represent approval-required as a disabled state

- **Advantages:** The existing disabled-Tool mechanism can be reused
- **Disadvantages:** Approval is a per-call decision involving Risk Escalation based on arguments
(for example, a path or a Branch) and cannot be expressed as a static per-Tool disable flag; Merging
the two would make Approval-target Tools invisible even where they should be visible to the LLM,
making the design of gating at runtime impossible
- **Reason for Rejection:** Confuses call-time Policy decisions with per-Tool availability flags.

## Consequences

### Positive Consequences

- The Routing authority becomes clear and ownership conflicts are prevented
- Execution of unregistered Tools is rejected Fail-Closed
- Safety Tier and Write attributes are consistent across Routing, approval, and auditing
- Duplicate Tool names across multiple MCP servers are detected at startup
- The shared vocabulary (Defined/Discoverable/Owned/LLM-visible/Statically available/Dynamically
available/Routable/Approved/Executable) makes misuse easier to prevent in future MCP server
implementations and Agent-side Routing implementations
- Making the Reload/restart boundary explicit prevents the mistaken operational judgment that a Config change has already been reflected in the Live Registry

### Negative Consequences

- Tools of an MCP server whose Discovery fails are not executed (Fail-Closed)
- Adding a new Tool requires updating the Discovery results
- Cost of building RuntimeToolRegistry
- Modifying existing code that depends on static definitions

### Operational Consequences

- Routing is determined at startup based on Discovery results
- Adding or removing Tools at runtime is prohibited
- A configuration change that affects Discovery-derived state requires a full restart of the Agent process and is not reflected by Reload
- Impact on Health Checks: startup is aborted when Discovery fails for a required MCP server; when a
non-mandatory MCP server is unavailable at Discovery, its Tools are disabled and startup continues
(ADR-004 Decision Group 7, item 18); a subprocess server that fails to spawn aborts startup
regardless of `required` (ADR-004 Exceptions)
- Incident response: a restart is required when Discovery fails

### Security Consequences

- Trust boundary: only Discovery results are the Routing authority
- Authentication and authorization: RuntimeToolRegistry centrally manages Safety Tier
- Secret handling: not applicable (this ADR handles no Secrets)
- Fail-Open, Fail-Closed: unregistered Tools are Fail-Closed
- Because static availability continues to gate LLM visibility, Config-driven Security Controls (for example, `read_only=true`) are prevented from being weakened by Dynamic Health signals
- Audit Log: Routing, approval, and auditing reference the same Safety Tier

## Invariants

- INV-01: When multiple MCP servers expose the same Tool name, Agent startup is aborted.
- INV-02: `ToolRouteResolver.resolve()` references only `RuntimeToolRegistry` and immediately raises `ValueError` for an unknown Tool name.
- INV-03: Safety Tier and Write attributes reference the same `RuntimeTool` in Routing, approval, and auditing, as declared values carried by that entry.
- INV-04: The static `ToolRegistry` is not used for runtime Routing and is limited to input data for tests, documentation generation, and startup Drift validation (`shared/tool_routing_validation.py`) (Decision Detail #15).
- INV-05: Defined, Discoverable, Owned, LLM-visible, Statically available, Dynamically available, Routable, Approved, and Executable are treated as distinct concepts and are not merged into a single "enabled/disabled".
- INV-06: A statically disabled Tool must not be exposed to the LLM as executable.
- INV-07: Dynamic Health state must not change LLM visibility such as `enabled_for_llm`.
- INV-08: The approval-required state must not be represented as a disabled Tool state.
- INV-09: Being Discoverable, Owned, Statically Available, or Routable does not mean the Tool is always Executable. It can be rejected at runtime by Dynamic Health or Approval.

## Failure Policy

### Fail-Fast Conditions

- Multiple MCP servers expose the same Tool name
- Initialization of `RuntimeToolRegistry` fails

### Fail-Open or Degraded Conditions

Not applicable

### Retry Policy

Dynamic Health uses the Circuit Breaker's CLOSED/OPEN/HALF_OPEN Trial-Recovery Semantics in the execution layer. This ADR does not change that behavior.

### Fallback Policy

There is no Fallback to the static `ToolRegistry` and no Routing by name inference (Decision Details #4
and #6).
An unregistered Tool is rejected at runtime (Fail-Closed, ADR-004 Decision Group 5 item 15):
`ToolRouteResolver.resolve()` raises `ValueError` (INV-02).

## Data Ownership and Persistence

- **System of Record**: `RuntimeToolRegistry` (Discovery results obtained from `McpToolDiscoveryService` at startup)
- **Static Reference Data**: `ToolRegistry` (populated from the tool constants, not derived from `RuntimeToolRegistry`; used by tests, documentation generation, and startup Drift validation)
- **Ownership**: `RuntimeToolRegistry`
- **Persistence**: in memory (per process, rebuilt on restart)
- **Transaction Boundary**: at startup
- **Recovery Source**: Discovery after a restart
- **Deletion Rule**: Not applicable

## Verification

### Automated Tests

| Test | Verifies | Type | Blocking | Implementation |
|---|---|---|---|---|
| Startup fails on duplicate Tool name ownership | INV-01 | Integration | Yes | `tests/agent/services/test_mcp_tool_discovery.py` |
| Unregistered Tools are not executed | INV-02 | Unit | Yes | `tests/shared/test_route_resolver.py::TestRegistryRouting` |
| There is no Fallback to the static ToolRegistry | INV-04 | Regression | Yes | `tests/shared/test_route_resolver.py::TestRoutingSourceIsolation` |
| Startup Drift validation (config/live comparison) uses the static `ToolRegistry` as input and does not change the `RuntimeToolRegistry`-based Routing decision itself | INV-04 (Decision Detail #15) | Integration | No (startup is aborted on drift, but the Routing decision itself is not affected) | `tests/agent/shared/test_startup_validation_pipeline.py`, `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py`, `tests/shared/test_tool_registry.py`, `tests/shared/test_tool_safety_tiers.py` |
| Routing, approval, and auditing reference the same Safety Tier | INV-03 | Integration | Yes | `tests/agent/test_safety_tier_single_source.py::TestSafetyTierSingleSource` |
| A registered write tool outside the static sets is never classified as READ, and a write-flag mismatch is reported at startup | INV-03 | Unit | Yes | `tests/agent/test_tool_policy_comprehensive.py`, `tests/agent/services/test_mcp_tool_discovery.py` |
| A statically disabled Tool is not included in `llm_tool_definitions()` | INV-06 | Regression | Yes | `tests/shared/test_runtime_tool_registry.py` |
| Tools belonging to a Circuit-Open server remain in `llm_tool_definitions()` | INV-07 | Integration | Yes | `tests/shared/test_tool_executor_routing.py::TestCircuitOpenKeepsLlmVisibility` |
| Tools of a server whose Security Posture is not accepted are absent from `RuntimeToolRegistry` | INV-06 | Unit | Yes | `tests/shared/test_runtime_tool_registry.py`, `tests/agent/test_mcp_health_posture.py` |

### Startup Validation

- Routing is determined at startup based on Discovery results
- Startup aborts when Discovery fails for a required MCP server or a subprocess server fails to spawn (ADR-004 Exceptions); an unavailable non-mandatory server has its Tools disabled (ADR-004 item 18)
- Each MCP server's published Security Posture is evaluated before `RuntimeToolRegistry` is built: a
posture that is not accepted excludes that server's Tools, and a posture failure aborts startup
through `check_service_health()` regardless of the server's `required` value (Decision Detail #16;
ADR-004)

### Deployment Validation

- Check the Discovery results before and after deployment
- Check Schema, configuration, Artifacts, Checksums, and so on

### Runtime Monitoring

- Alert conditions: when Discovery fails

### Manual Review

- INV-05, INV-08, and INV-09 have no dedicated automated test and are verified by review of the Registry and approval code paths.
- The Safety Tier reference part of INV-03 (Routing, approval, and auditing referencing the same
Safety Tier) is verified by
`tests/agent/test_safety_tier_single_source.py::TestSafetyTierSingleSource`; review remains a
secondary trigger for changes to the Registry, approval and audit code paths.
- Confirm that a future PR does not re-merge static availability and Dynamic Health by writing to `enabled_for_llm` from a Dynamic Health-driven code path.

## Implementation Notes

- Startup validation runs MCP tool discovery and connects the resulting `RuntimeToolRegistry` to
`ToolExecutor`; `ToolRouteResolver.resolve()` consults only that Registry (Explicit in code —
`scripts/agent/startup_validation.py`, `scripts/shared/route_resolver.py`).
- Approval and audit operation types never classify a tool whose `RuntimeTool` is a write tool as
READ; startup validation reports a mismatch between the static tool sets and `RuntimeTool` write
attributes (FATAL) (Explicit in code — `scripts/agent/tool_policy.py`,
`scripts/agent/services/mcp_tool_discovery.py`).
- Tool discovery rejects a malformed producer entry with a finding instead of defaulting it: an entry without `config_dependent`, or with a non-string capability, is dropped, and the finding is FATAL for a required server. The readiness path keeps the legacy `ready` fallback for a server that declares no required capability, so an unreadable catalog fails open there while tool discovery stays the fail-closed point; the shipped catalog declares the capability for every server (Explicit in code —
`scripts/agent/services/mcp_tool_discovery_fetch.py`, `scripts/shared/tool_catalog.py`).

See Implementation References for the file/symbol list.

## Known Deviations

Not applicable

## Review Triggers

- The operational scale or concurrency changes significantly
- The deployment changes from a single host to multiple hosts or a distributed configuration
- Security or audit requirements change
- Performance targets or resource constraints change
- An external protocol or adopted library is changed or discontinued
- Failure history shows that the assumptions or the Failure Policy are no longer valid
- The reasons for rejecting an alternative no longer hold
- Changes to per-MCP-server mandatoriness and failure policy (linked with ADR-004)
- Changes to RuntimeTool field definitions
- Adding or removing MCP servers without restarting the Agent (Hot Reload/Rediscovery, Policy B) becomes a requirement
- The design changes so that availability is computed centrally instead of individually by each MCP server
- The Security Posture contract changes posture-gated Registry construction (Decision Detail #16; linked with ADR-002 and ADR-004)

## Approval

### Required Reviewers

- Architecture Owner
- Affected Component Owner
- Security Reviewer: when there is a security impact
- Operations Reviewer: when operations, monitoring, or recovery are affected
- Data Owner: when data ownership, schema, or retention are affected

### Approval Record

Approval of Decision Details #1 to #9:

- **Approved By**: repository owner
- **Approval Date**: 2026-08-20
- **Approval Reference**: ADR-003 creation

Task-level approval decision for Decision Details #10 to #15 and INV-04 (runtime tool-registry routing and the static `ToolRegistry` drift-validation rule):

- **Approved By**: repository owner
- **Approval Date**: 2026-10-07
- **Approval Reference**: documentation task reviewing the approval scope of ADR-003; the repository owner approved the current content, including Decision Details #10 to #15

- **Current Decision Approval (amendment, 2026-11-21)**: The repository owner approved
moving authority from per-tool configuration maps and static sets to the metadata each tool's
producer declares: Decision Detail #2 (the declared field set `RuntimeTool` holds), Decision Detail #5
(static definitions limited to tests, expected values, documentation generation, and Drift
validation only), Decision Detail #8 (the declared tier and write attributes as the shared
reference), Decision Detail #9 (`apply_policy()` applies allowlist policy only and never a
configuration-derived tier), Decision Detail #14 (Reload does not update the declared Safety Tier),
Decision Detail #18 (the declared `retry_policy` owns dispatch dedup retry classification; the dedup
layer stays owned by ADR-008), and the INV-03 wording change restating the same rule.
The Summary and Context sentences that previously named the removed
`approval_risk_rules`/`tool_safety_tiers` config keys were reworded to match.
Scope: Decision Details #2, #5, #8, #9, #14, #18, INV-03, Summary, Context.

- **Current Decision Approval (amendment, 2026-12-24)**: The Decision Detail #15 severity correction: a Drift finding aborts startup instead of warning. Approved by the maintainer (individual reviewer names are not recorded); reference: Maintainer statement, session of 2026-12-24 (`docs/00_governance/governance_01_documentation-policy.md` ADR Acceptance Evidence Standard). Was AAL-021.
- **Current Decision Approval (amendment, 2026-12-24)**: Decision Detail #16: a server whose Security Posture is not accepted is excluded from `RuntimeToolRegistry`, with the startup consequence owned by ADR-004. Approved by the maintainer (individual reviewer names are not recorded); reference: Maintainer statement, session of 2026-12-24 (`docs/00_governance/governance_01_documentation-policy.md` ADR Acceptance Evidence Standard). Was AAL-022.
- **Current Decision Approval (amendment, 2026-12-24)**: Decision Detail #17: dynamic health hints are advisory error metadata. Approved by the maintainer (individual reviewer names are not recorded); reference: Maintainer statement, session of 2026-12-24 (`docs/00_governance/governance_01_documentation-policy.md` ADR Acceptance Evidence Standard). Was AAL-023.
- **Current Decision Approval (amendment, 2026-12-24)**: Decision Detail #16: an unreachable or not-ready server is also excluded from `RuntimeToolRegistry`, and ADR-004's availability rules decide the startup consequence. Approved by the maintainer (individual reviewer names are not recorded); reference: Maintainer statement, session of 2026-12-24 (`docs/00_governance/governance_01_documentation-policy.md` ADR Acceptance Evidence Standard). Was AAL-051.

## Related ADRs

- ADR-001: Mandatory Workflow Engine
- ADR-002: Config Isolation
- ADR-004: Failure Handling Policy Across Environments

## Implementation References

- `scripts/shared/runtime_tool_registry.py::RuntimeToolRegistry`
- `scripts/shared/route_resolver.py` — `ToolRouteResolver`
- `scripts/shared/tool_registry.py::ToolRegistry`
- `scripts/shared/runtime_tool.py::RuntimeTool`
- `scripts/agent/services/mcp_tool_discovery.py` — `McpToolDiscoveryService`
- `scripts/agent/services/mcp_tool_discovery_fetch.py` — the discovery fetch path
- `scripts/shared/tool_catalog.py` — the catalog read by readiness and discovery
- `scripts/agent/startup_validation.py` — Discovery invocation and `set_runtime_registry()` wiring
- `scripts/shared/mcp_health.py::McpServerHealthRegistry`
- `scripts/shared/tool_executor.py::ToolExecutor`
- `scripts/agent/tool_policy.py` — `classify_operation_type()`, `check_write_classification()`
- `[mcp_servers.*]` in `config/agent.toml`
- The frozensets in `tool_constants.py` (for tests and documentation generation)
- Tests — `tests/shared/test_runtime_tool_registry.py`, `tests/shared/test_route_resolver.py`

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
- [x] Each Invariant has a corresponding Verification
- [x] Automatable verification does not rely only on Manual Review
- [x] The relationship with existing ADRs is recorded
- [x] The ADR does not contradict related Specifications
- [x] Discrepancies with the current implementation are registered as Known Issues
- [x] The Owner and required Reviewers are defined
- [x] Review Triggers are recorded
- [x] The ADR is registered in the ADR index and the Document Guides of related areas
