---
title: "ADR-014: Responsibility Boundaries of the Agent Control Plane"
area: governance
tags:
  - system
  - workflow-engine
  - architecture
related:
  - adr_02_02_001_agent-workflow-engine-mandatory.md
  - adr_02_01_002_platform-config-isolation.md
  - adr_02_02_003_agent-runtime-tool-registry-routing-authority.md
  - adr_02_01_004_platform-environment-failure-handling-policy.md
  - agent_03_03_turn-processing-flow-workflow-engine.md
  - agent_03_02_turn-processing-flow-llm-tool-loop.md
  - governance_01_documentation-policy.md
---

# ADR-014: Responsibility Boundaries of the Agent Control Plane

## Keywords

- agent control plane
- responsibility boundaries
- orchestrator
- workflow engine

## Status

Accepted

## Summary

This ADR fixes the responsibility boundaries of `Orchestrator`, `WorkflowEngine`, `LlmTurnExecutor`, `ToolExecutor`, and the MCP Server beneath the mandatory, sole Workflow Engine control path (ADR-001); no component duplicates responsibilities of other layers (see Decision and Invariants).

## Context

### Problem

ADR-001 established that the Workflow Engine is the mandatory and sole workflow control path, but which responsibilities the components other than the Workflow Engine (`Orchestrator`, `LlmTurnExecutor`, `ToolExecutor`, MCP Server) actually bear was not documented. When implementation accumulates while responsibility boundaries remain undocumented, there is a risk that the same responsibility (for example, creating and holding the LLM/Tool call loop) appears duplicated in multiple components, or that one layer takes over a judgment that belongs to another layer (for example, the Orchestrator judging the safety of an individual Tool call).

### Constraints

- Execution on a single host in a single Agent process is assumed (the same assumption as ADR-001)
- The ADR-001 decision that the Workflow Engine is the mandatory and sole workflow control path is not changed
- The calling form of Public APIs between existing components (such as `Orchestrator.handle_turn()`) is not broken

## Assumptions

- Target environment: a single host, a single Agent process
- Trust boundary: privileges are granted only within the Agent process (the same as ADR-001)
- Items to re-evaluate if the assumptions no longer hold: multi-host configuration, distributed execution, a major redesign of the component structure (for example, merging `LlmTurnExecutor` and `ToolExecutor`)

## Decision

### Decision Details

1. The responsibility boundaries are fixed as follows.

   - **Workflow Engine** (`scripts/agent/workflow/workflow_engine.py`): responsible for persistent business state (Task, Attempt), stage transitions (`plan -> execute -> verify -> completed/failed`) and retries, and task status (`pending`/`running`/`completed`/`failed`/`halted`, the `tasks.status` CHECK constraint values in `scripts/db/schema_sql.py`; `halted` is persisted when a retryable stage exceeds its `max_attempts` or the task times out), distinct from the stage vocabulary above. The mandatoriness and uniqueness defined by ADR-001 are maintained as is. Another retry concept (`ToolLoopGuard.check_retry()` in `scripts/agent/tool_loop_guard.py`) operates at a different granularity from the Workflow Engine `retry_policy` and is described in `docs/23_agent/agent_03_02_turn-processing-flow-llm-tool-loop.md`.
   - **Orchestrator** (`scripts/agent/orchestrator.py`): responsible for coordinating processing within a single turn. It performs only coordination that completes within a turn, such as delegating task initialization and startup to the Workflow Engine, managing conversation state, and emitting audit events, and delegates decisions about persistent business state to the Workflow Engine.
   - **LlmTurnExecutor** (`scripts/agent/llm_turn_executor.py`): responsible for the short loop between the LLM and Tool Calls (streaming and Tool call round-trips within a turn). The logical owner of this loop is the WorkflowEngine side, which runs every turn through the single `LlmTurnExecutor` instance it holds; the `Orchestrator` is the construction owner, creating exactly one instance and injecting it. The per-turn loop body is delegated to a `LLMTurnRunner` (`scripts/agent/llm_turn_runner.py`) instance created fresh for each turn; the runner holds no independent authority and is not retained after the turn. No other component holds duplicate unused loop-executing instances.
   - **ToolExecutor** (`scripts/shared/tool_executor.py`): responsible for executing a single Tool Call (gate checks, lifecycle checks, transport resolution, execution records). State spanning multiple calls and per-turn coordination are left to the Orchestrator/LlmTurnExecutor.
   - **MCP Server** (under `scripts/mcp_servers/`, for example `shell/shell_service.py`, `tool_validators.py`): responsible for the technical safety of external operations (allowlist validation, path validation, sandboxed execution, resource limits, argument validation). These safety judgments are not taken over by the Orchestrator/ToolExecutor layers. Each MCP server validates its own security configuration at its own startup and publishes the result as a security posture on `GET /health`.

2. No component takes over or duplicates responsibilities that belong to layers above or below it (such as deciding persistent business state, creating the Tool call loop twice, or judging the technical safety of external operations).

3. This ADR does not change the mandatoriness and uniqueness of the Workflow Engine defined by ADR-001. It is positioned as a complement that extends ADR-001's Scope (`Orchestrator`, `WorkflowEngine`, `WorkflowLoader`, `StateStore`) to `LlmTurnExecutor`, `ToolExecutor`, and MCP Server.

4. The Agent's MCP-security responsibility is limited to validating the common posture contract that each MCP server publishes (contract version, check set, and result shape) and gating Tool registration on that result. The Agent does not re-derive allowlist, path, sandbox, resource-limit, or argument validation decisions, and does not read a server's configuration file to form its own judgment.

### Scope

- **Target components**: `Orchestrator`, `WorkflowEngine`, `LlmTurnExecutor`, `ToolExecutor`, MCP Server (each server implementation under `scripts/mcp_servers/`)
- **Target processes**: the entire Agent process
- **Target data**: none (this ADR defines the allocation of responsibilities between components and does not change the data model itself)
- **Target Environment Profile**: production (the same as ADR-001; the only supported execution mode)
- **Target APIs or processing paths**: `Orchestrator.handle_turn()`, `WorkflowEngineAdapter.execute_turn()`, `LlmTurnExecutor.handle_llm_turn()`, `ToolExecutor.execute()` (or `_raw_execute()`), `validate_tool_args()` on the MCP Server side

### Out of Scope

- Redefinition of the mandatoriness and uniqueness of the Workflow Engine (handled by ADR-001)
- Redesign of the tool-level approval policy
- Redesign of the component structure itself, such as merging `LlmTurnExecutor` and `ToolExecutor`
- Details of the safety policy of each individual MCP Server (allowlist contents, sandbox types, and so on)

## Rationale

### 1. Primary Reason for Adoption — Maintainability

When responsibility boundaries are not documented, which component should decide what is left to the implementer's discretion when writing new code or changing existing code, which easily causes duplication and gaps. Duplicate or unused holding of the LLM/Tool call loop (INV-02) is the concrete failure that undocumented boundaries permit.

### 2. Second Reason for Adoption — Correctness

When each layer takes over judgments beyond its own scope, judgments become distributed across layers and it becomes ambiguous which layer's judgment is ultimately effective (for example, if both the Orchestrator and the MCP Server separately judge the safety of an individual Tool call, there is a risk of inconsistency where a change to one is not reflected in the other).

### 3. Third Reason for Adoption — Auditability

The mandatoriness and uniqueness of the Workflow Engine defined by ADR-001 are a discipline for the layer that the Workflow Engine manages. By likewise clarifying the responsibilities of the other layers (in-turn coordination, LLM/Tool round-trips, single Tool execution, safety of external operations), this ADR increases the auditability of the Agent control plane as a whole.

## Alternatives Considered

### Alternative A: Leave Responsibility Boundaries Undocumented and Rely on Implicit Implementation Practice (Status Quo)

- **Advantages:** No additional documentation work; no impact on the existing implementation
- **Disadvantages:** Duplicated holding of the LLM/Tool Call loop cannot be prevented in advance by documentation alone; the risk remains that new implementers mistakenly implement responsibilities that cross layers
- **Reason for Rejection:** Rejected to prioritize Maintainability and prevent recurrence by making the boundaries explicit.
- **Reconsideration Conditions:** The component structure is greatly simplified and the cost of documenting boundaries is no longer justified

### Alternative B: Merge `Orchestrator` and `LlmTurnExecutor` into a Single Component

- **Advantages:** The risk of duplicate creation between components disappears structurally; the call path is simplified
- **Disadvantages:** A large-scale refactoring of the already extracted concern classes (`WorkflowEngineAdapter`, `LlmTurnExecutor`, and so on) is required; the responsibilities of a single class grow, with a risk of reduced readability instead
- **Reason for Rejection:** Rejected because this ADR aims to clarify responsibility boundaries, and a redesign of the component structure itself should be a separate refactoring decision (see Out of Scope).
- **Reconsideration Conditions:** Operational experience shows that making the responsibility boundaries explicit alone cannot prevent duplicate creation from recurring

## Consequences

### Positive Consequences

- Each component's scope of responsibility is made explicit, making it easier to avoid duplicating or taking over judgments across layers in new implementations
- The mandatoriness and uniqueness of the Workflow Engine defined by ADR-001 are complemented consistently for the other layers

### Negative Consequences

- An implementation that does not follow this ADR's boundaries, if found, requires additional fix work and is recorded in Known Deviations
- Documenting component boundaries makes it necessary to verify the validity of boundary changes each time during future refactoring

## Invariants

- INV-01: Components other than the Workflow Engine (`Orchestrator`, `LlmTurnExecutor`, `ToolExecutor`) do not themselves decide persistent Task/Attempt state, stage transitions, or retries. These are decided only under the management of the Workflow Engine.
- INV-02: Creation of the `LlmTurnExecutor` instance is centralized in the `Orchestrator`, which constructs exactly one and passes that same instance to the Workflow Engine side, the logical owner of the LLM/Tool Call round-trip loop. The executor is not recreated per turn or per workflow step. No other component holds unused or duplicate `LlmTurnExecutor` instances.
- INV-03: The technical safety judgments of external operations that the MCP Server is responsible for (allowlist validation, path validation, sandboxed execution, resource limits, argument validation) are not taken over or duplicated in the Orchestrator layer or the ToolExecutor layer.

## Verification

### Automated Tests

| Test | Verifies | Type | Blocking | Implementation |
| --- | --- | --- | --- | --- |
| A regression test that `LlmTurnExecutor` is constructed exactly once by the `Orchestrator` and no component holds an unused or duplicate instance | INV-02 | Unit | No | `tests/agent/test_orchestrator.py` |
| Agent-side posture contract validation; a server whose posture is not accepted has no `RuntimeToolRegistry` entry (ADR-003 Decision Detail #16, approval pending, AAL-022), and its `FAILED` posture aborts startup (ADR-004); contract gate only; the INV-03 duplication rule itself is gated by the source-boundary test below | INV-03 | Unit | No | `tests/agent/test_mcp_health_posture.py`, `tests/shared/test_runtime_tool_registry.py` |
| `TestNoServerSideSafetyReimplementation` source scan: the Orchestrator/ToolExecutor-layer modules contain no import of `mcp_servers.tool_validators` and no re-definition of server-owned path-validation/sandboxing/allowlist helpers, and keep delegating to `check_allowed_root()` / `check_allowed_repo()` / `RepositoryGateway` | INV-03 | Unit | No | `tests/agent/test_orchestrator.py` (`TestNoServerSideSafetyReimplementation`) |

### Startup Validation

Not applicable (this ADR is a static design discipline about allocating responsibilities between components and is not a target of startup validation).

### Deployment Validation

Not applicable.

### Runtime Monitoring

- Health Check: Not applicable
- Metrics: substituted by existing workflow events and Tool execution audit logs (ADR-001, the existing audit mechanism)
- Logs: continue to use existing audit-log mechanisms such as `agent.tool_audit`
- Alert conditions: Not applicable

### Manual Review

- When adding a new component, or during code review of a change that alters the scope of responsibility of the Orchestrator/LlmTurnExecutor/ToolExecutor/MCP Server, confirm consistency with this ADR's responsibility boundaries
- When new Agent-side code inspects MCP server configuration or re-implements a server-side safety decision, review it against INV-03; the known re-implementation surface is already gated automatically by `TestNoServerSideSafetyReimplementation` (`tests/agent/test_orchestrator.py`)

INV-01 has no automated test and depends only on code review (Manual Review). INV-03 is gated by `TestNoServerSideSafetyReimplementation` (`tests/agent/test_orchestrator.py`, source-boundary scan) and additionally reviewed when new Agent-side code touches server-side safety decisions.

## Implementation Notes

`Orchestrator` constructs a single `LlmTurnExecutor` instance and passes it to `WorkflowEngineAdapter`; turn handling reaches the LLM/Tool loop through that one instance (Explicit in code — `scripts/agent/orchestrator.py`). Each turn's loop body runs in a fresh `LLMTurnRunner` instance created by the `LlmTurnExecutor` and discarded at turn end; the runner holds no independent authority.

See Implementation References for the current file/symbol list.

## Known Deviations

Not applicable

## Review Triggers

Re-evaluate this ADR when any of the following conditions occurs.

- The structure of any of the Orchestrator/LlmTurnExecutor/ToolExecutor/MCP Server components changes significantly through merging or splitting
- The mandatoriness and uniqueness of the Workflow Engine (ADR-001) itself are re-evaluated
- The deployment changes to multiple hosts or a distributed configuration
- An implementation that contradicts this ADR's responsibility boundaries is newly found at a scale that Known Deviations can no longer track
- The Security Posture contract changes the boundary between server-side validation and Agent-side contract validation (linked with ADR-002, ADR-003, ADR-004)

## Approval

### Required Reviewers

- Architecture Owner
- Affected Component Owner

### Approval Record

- **Approved By**: Task-level approval decision (repository owner; individual reviewer names are not recorded)
- **Approval Date**: Not recorded (individual approval dates are not recorded for a task-level approval decision)
- **Approval Reference**: `docs/00_governance/governance_01_documentation-policy.md` ADR Acceptance Evidence Standard
- **Current Decision Approval**: Task-level approval decision (repository owner instruction) covers the current decision text as of 2026-10-14; individual reviewer names are not recorded.
- **Current Decision Approval**: Task-level approval decision by the repository owner acting as `@lead`, given in the task `memo-issue.md` (Part 1, AAL-016), covers the INV-02 wording: the `Orchestrator` creates exactly one `LlmTurnExecutor`, the same instance is passed to the Workflow Engine, and the executor is not recreated per turn or per workflow step. No approval date is recorded because the task context gives none; individual reviewer names are not recorded.
- **Current Decision Approval (amendment, 2026-12-06)**: Decision Detail 1 states that each MCP server validates its own security configuration at its own startup and publishes the result as a security posture on `GET /health`, and Decision Detail 4 limits the Agent's MCP-security responsibility to validating the common posture contract (contract version, check set, and result shape), gating Tool registration on that result, and never re-deriving the server's safety decisions or reading its configuration file. Both are approved as written. Approved by the repository owner (individual reviewer names are not recorded); reference: Maintainer statement, session of 2026-12-06 (`docs/00_governance/governance_01_documentation-policy.md` ADR Acceptance Evidence Standard).

This ADR's `Accepted` status uses the task-level approval decision defined by the governance document above as its acceptance evidence. No formal Approval Record with individual reviewer names and approval dates has been created.

## Related ADRs

- ADR-001: Mandatory Workflow Engine
- ADR-002: Per-Process Configuration Ownership and Config Isolation
- ADR-003: RuntimeToolRegistry as the Sole Routing Authority
- ADR-004: Failure Handling Policy Across Environments

## Implementation References

- `scripts/agent/orchestrator.py` — `Orchestrator.handle_turn()`
- `scripts/agent/workflow/workflow_engine.py` — `WorkflowEngine.run()`
- `scripts/agent/workflow_engine_adapter.py` — `WorkflowEngineAdapter.execute_turn()`
- `scripts/agent/llm_turn_executor.py` — `LlmTurnExecutor.handle_llm_turn()`
- `scripts/shared/tool_executor.py` — `ToolExecutor._raw_execute()`
- `scripts/mcp_servers/tool_validators.py` — `validate_tool_args()`
- `scripts/mcp_servers/shell/shell_service.py`
- Tests — `tests/agent/workflow/test_workflow_engine.py`, `tests/agent/test_orchestrator.py`, `tests/agent/test_orchestrator_bg_failure_threshold.py`, `tests/agent/test_llm_turn_runner.py`

## Completion Checklist

Acceptance conditions and their current state.

- [x] The problem to solve is clear
- [x] The Decision is narrowed to one primary design decision
- [x] The Decision is stated in clear terms such as mandatory, prohibited, canonical, or Fallback conditions
- [x] The reasons for adoption are explained from perspectives other than the current implementation
- [x] Substantive alternatives and the reasons for rejecting them are recorded
- [x] Positive Consequences are recorded
- [x] Negative Consequences are recorded
- [x] Verifiable Invariants are defined
- [x] Each Invariant has a corresponding Verification
- [x] Automatable verification does not rely only on Manual Review (INV-01 uses Manual Review; INV-02 uses an automated unit test; INV-03 uses an automated source-boundary test with secondary Manual Review)
- [x] The ADR does not contradict related Specifications
- [x] Discrepancies with the current implementation are registered as Known Issues
- [x] The Owner and required Reviewers are defined (the task-level approval decision defined by `docs/00_governance/governance_01_documentation-policy.md` ADR Acceptance Evidence Standard is used as acceptance evidence; no individual Approval Record [approver, approval date, approval reference] has been created)
- [x] Review Triggers are recorded
- [x] The ADR is registered in the ADR index and the Document Guides of related areas
