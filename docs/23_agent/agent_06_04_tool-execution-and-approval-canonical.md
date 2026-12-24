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

Human approval is decided before a Tool executes, by the tool-level approval in `agent/tool_approval.py`, inside the `execute` stage. The workflow has no approval stage.

#### Terminology

- **Automatic Execution**: Operations that do not require human approval (planning phase, verification phase, low-risk tool operations).
- **Tool-level Approval**: An approval gate triggered before tool execution (real-time risk assessment, interactive via stdin).

#### Behavior

- Risk classification uses each tool's declared `agent_safety_tier`, mapped to its risk level; a tool absent from the registry resolves to `high` (fail-safe).
- The gate applies per tool call, for MEDIUM and HIGH risk tools only.
- Every decision, approved or denied, is written to the audit log as a `tool_approval` event (a plan-mode block is the exception: it writes none); the record is described in [agent_06_02](agent_06_02_tool-execution-and-approval-approval.md). No separate approval table is kept.
- A workflow definition that contains the `require_approval` key is rejected at load time.

### Persistence of Incomplete Workflow Outcomes

A turn that ends before every stage completes leaves a task record. The exit path, the resulting status, and the writer of each outcome are canonical in [agent_03_03 Task Status Transitions](agent_03_03_turn-processing-flow-workflow-engine.md#task-status-transitions), and this chapter does not restate them. An incomplete workflow outcome is unrelated to the LLM partial completion (an interrupted response stream), which [agent_03_03](agent_03_03_turn-processing-flow-workflow-engine.md#partial-completion-model) and [agent_05](agent_05_llm-and-streaming.md) describe.

**Design judgment**: Completed steps are not persisted individually. An incomplete workflow outcome is **not** automatically resumed — the user must resubmit the request. The handling of a failing status write is stated once, in Task Status Transitions.

## Responsibility Boundary

- **Canonical Source**: `agent/tool_approval.py` (tool-level approval); [agent_03_03](agent_03_03_turn-processing-flow-workflow-engine.md#task-status-transitions) (workflow task status)

## Key Constraints

- Tool-level approval is the only human approval and is always active
- The workflow has no approval stage
- An incomplete workflow outcome is not automatically resumed
- Automatic execution (planning/verification phases, low-risk tools) does not require human approval

## Known Limitations

- The risk level comes from the tool's declared tier mapping (see [agent_06_02](agent_06_02_tool-execution-and-approval-approval.md))
- An incomplete workflow outcome is not automatically resumed — manual user intervention is required

## Keywords

- tool-level approval model
- ADR-001
- incomplete workflow outcome persistence
