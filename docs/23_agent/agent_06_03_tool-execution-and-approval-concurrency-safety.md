---
title: "Agent Tool Execution and Approval - Concurrency and Safety"
area: agent
tags:
  - agent
  - tool-execution
  - concurrency-limits
  - fail-closed
related:
  - agent_00_document-guide.md
  - agent_06_01_tool-execution-and-approval-execution.md
  - agent_06_02_tool-execution-and-approval-approval.md
  - agent_06_04_tool-execution-and-approval-canonical.md
  - agent_03_01_turn-processing-flow-overview.md
  - mcp_03_01_dispatch-and-routing.md
---

# Agent Tool Execution and Approval

- Turn Flow → [agent_03_01_turn-processing-flow-overview.md](agent_03_01_turn-processing-flow-overview.md)
- MCP Routing → [mcp_03_01_dispatch-and-routing.md](../22_mcp/mcp_03_01_dispatch-and-routing.md)

## Purpose

Documents responsibility separation for safety controls, design decisions for `ToolLoopGuard`, and the fail-closed policy.

## Design Intent

### Summary of Safety Controls

`allowed_tools` (`cfg.tool`) is the tool whitelist; its effect for each `tool_policy_mode`, including the empty-list case, is stated in [agent_08_03](agent_08_03_configuration-tools-memory.md) (Explicit in code — `scripts/shared/runtime_tool_registry.py` `apply_policy`). The remaining controls (`allowed_root` and `approval_github_allowed_repos` in `cfg.approval`, `plan_blocked_tools`, `approval_protected_paths`, `approval_high_risk_branches`, `gitops_push_blocked`) are described in [agent_06_02](agent_06_02_tool-execution-and-approval-approval.md).

### ToolLoopGuard Design Decisions

Controls the internal tool loop within `LlmTurnExecutor`. The guards (deduplication, cycle detection, retry limit, consecutive errors, empty result repeat, progress stagnation, unavailable repeat), their termination behavior and hints (stored for diagnostics, not injected into history), and the distinction from `WorkflowEngine` stage-level retry are canonical in [agent_03_02](agent_03_02_turn-processing-flow-llm-tool-loop.md); their threshold config fields are in [agent_08_03](agent_08_03_configuration-tools-memory.md).

### Concurrency Limits

The per-server limits are configured by `tool_concurrency_limits`. The effective limit for each case (a configured positive value, no entry, `0` or a negative value, an unknown server key) is canonical in [agent_08_03](agent_08_03_configuration-tools-memory.md) (Parallel Execution). The transport invoker creates one `asyncio.Semaphore` per capped server on first use (Explicit in code — `scripts/shared/tool_transport_invoker.py`).

### Fail-Closed Execution Policy

The Orchestrator never falls back directly to unapproved execution if it cannot create a workflow. If workflow definitions fail to load, `WorkflowLoader().load()` raises a `RuntimeError` during `Orchestrator.__init__()`, and construction of the Orchestrator fails at startup.

**Design judgment**: This is a fail-closed policy — safety is prioritized over availability.

## Responsibility Boundary

- **Canonical Source**: `shared/tool_executor.py` (ToolExecutor), `agent/tool_loop_guard.py` (ToolLoopGuard)

## Key Constraints

- Fail-safe: a tool whose producer declares no `agent_safety_tier` is rejected when it is registered by the strict builder

## Keywords

- safety controls summary
- ToolLoopGuard
- concurrency limits
- fail-closed execution policy
