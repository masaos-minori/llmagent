---
title: "Agent Tool Execution and Approval - Tool-Level Approval and Incomplete Workflow Outcomes"
area: agent
tags:
  - agent
  - tool-execution
  - adr-001
related:
  - agent_00_document-guide.md
  - agent_06_01_tool-execution-and-approval-execution.md
  - agent_06_02_tool-execution-and-approval-approval.md
  - agent_06_03_tool-execution-and-approval-concurrency-safety.md
  - agent_03_01_turn-processing-flow-overview.md
  - mcp_03_01_dispatch-and-routing.md
---

# Agent Tool Execution and Approval

- Turn Flow → [agent_03_01_turn-processing-flow-overview.md](agent_03_01_turn-processing-flow-overview.md)
- MCP Routing → [mcp_03_01_dispatch-and-routing.md](../22_mcp/mcp_03_01_dispatch-and-routing.md)

## Purpose

Documents where human approval is decided (tool-level only) and what an incomplete workflow outcome leaves behind. ADR-001 defines the Workflow Engine foundation and excludes redesign of the tool-level approval policy.

## Design Intent

### Tool-Level Approval

Human approval is decided before a Tool executes, by the tool-level approval in `agent/tool_approval.py`, inside the `execute` stage. It is the only human approval and is always active; the workflow has no approval stage.

#### Terminology

- **Automatic Execution**: Operations that do not require human approval (planning phase, verification phase, low-risk tool operations).
- **Tool-level Approval**: An approval gate triggered before tool execution (real-time risk assessment, interactive via stdin).

#### Behavior

- The gate applies per tool call, for MEDIUM and HIGH risk tools only. Risk classification and the `tool_approval` audit event are described in [agent_06_02](agent_06_02_tool-execution-and-approval-approval.md). No separate approval table is kept.
- A workflow definition that contains the `require_approval` key is rejected at load time.

### Persistence of Incomplete Workflow Outcomes

A turn that ends before every stage completes leaves a task record. The exit path, the resulting status, the writer of each outcome, and the handling of a failing status write are canonical in [agent_03_03 Task Status Transitions](agent_03_03_turn-processing-flow-workflow-engine.md#task-status-transitions). An incomplete workflow outcome is unrelated to the LLM partial completion (an interrupted response stream), which [agent_03_03](agent_03_03_turn-processing-flow-workflow-engine.md#partial-completion-model) and [agent_05](agent_05_llm-and-streaming.md) describe.

**Design judgment**: Completed steps are not persisted individually. An incomplete workflow outcome is **not** automatically resumed — the user must resubmit the request.

## Responsibility Boundary

- **Canonical Source**: `agent/tool_approval.py` (tool-level approval); [agent_03_03](agent_03_03_turn-processing-flow-workflow-engine.md#task-status-transitions) (workflow task status)

## Keywords

- tool-level approval model
- ADR-001
- incomplete workflow outcome persistence
