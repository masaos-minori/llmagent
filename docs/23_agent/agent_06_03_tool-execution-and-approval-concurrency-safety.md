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

| Control | Behavior |
|---|---|
| `allowed_tools` (`cfg.tool`) | Whitelist; its effect for each `tool_policy_mode`, including the empty-list case, is stated in [agent_08_03](agent_08_03_configuration-tools-memory.md) (Explicit in code — `scripts/shared/runtime_tool_registry.py` `apply_policy`) |
| `allowed_root` (`cfg.approval`) | Path jail; required (an empty or absent value fails config load) |
| `approval_github_allowed_repos` (`cfg.approval`) | GitHub write allowlist; if empty, all are rejected (**Fail-closed**) |

The remaining controls (`plan_blocked_tools`, `approval_protected_paths`, `approval_high_risk_branches`, `gitops_push_blocked`) are described in [agent_06_02](agent_06_02_tool-execution-and-approval-approval.md).

### ToolLoopGuard Design Decisions

Controls the internal tool loop within `LlmTurnExecutor`. The guards (deduplication, cycle detection, retry limit, consecutive errors, empty result repeat, progress stagnation, unavailable repeat), their thresholds (config fields: [agent_08](agent_08_03_configuration-tools-memory.md)), and the distinction from `WorkflowEngine` stage-level retry are canonical in [agent_03_02](agent_03_02_turn-processing-flow-llm-tool-loop.md). Every guard terminates the loop when triggered; `tool_empty_result_max_repeats=0` disables the empty-result guard.

**Design judgment**: Guard hints are stored for offline diagnostics only. They are **not injected** into `ctx.conv.history`.

### Concurrency Limits

The per-server limits are configured by `tool_concurrency_limits`. The effective limit for each case (a configured positive value, no entry, `0` or a negative value, an unknown server key) is canonical in [agent_08_03](agent_08_03_configuration-tools-memory.md) (Parallel Execution). The transport invoker creates one `asyncio.Semaphore` per capped server on first use (Explicit in code — `scripts/shared/tool_transport_invoker.py`).

### Fail-Closed Execution Policy

The Orchestrator never falls back directly to unapproved execution if it cannot create a workflow. If workflow definitions fail to load, `WorkflowLoader().load()` raises a `RuntimeError` during `Orchestrator.__init__()`, and construction of the Orchestrator fails at startup.

**Design judgment**: This is a fail-closed policy — safety is prioritized over availability.

## Responsibility Boundary

- **Canonical Source**: `shared/tool_executor.py` (ToolExecutor), `agent/tool_loop_guard.py` (ToolLoopGuard)

## Key Constraints

- Fail-closed: `approval_github_allowed_repos=[]`, `allowed_tools=[]` under `explicit_allowlist` (denies every tool at runtime, also after reload), workflow creation failure
- Fail-safe: a tool whose producer declares no `agent_safety_tier` is rejected when it is registered by the strict builder; at classification time a tool absent from the registry is `high`
- ToolLoopGuard guard hints are not injected into history

## Known Limitations

See Known Limitations in [agent_06_02_tool-execution-and-approval-approval.md](agent_06_02_tool-execution-and-approval-approval.md) (the dry-run path for GitHub tools is currently dormant).

## Keywords

- safety controls summary
- ToolLoopGuard
- concurrency limits
- fail-closed execution policy
