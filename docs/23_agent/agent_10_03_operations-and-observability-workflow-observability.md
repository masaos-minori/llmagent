---
title: "Agent Operations and Observability - Workflow Observability"
area: agent
tags:
  - agent
  - operations
  - workflow-observability
  - tracing
related:
  - agent_00_document-guide.md
  - agent_10_01_operations-and-observability-startup-and-health.md
  - agent_10_02_operations-and-observability-audit-and-otel.md
  - agent_10_04_operations-and-observability-validation-and-troubleshooting.md
  - agent_10_05_operations-and-observability-monitoring.md
  - agent_10_06_operations-and-observability-rag-diagnostics-and-memory.md
  - agent_09_01_data-layer-session-db.md
  - agent_08_04_configuration-mcp-approval-obs.md
---

# Agent Operations and Observability

- Configuration → [agent_08_04_configuration-mcp-approval-obs.md](agent_08_04_configuration-mcp-approval-obs.md)

## Purpose

Documents observability (spans, status, state transitions) during workflow execution.

## Design Intent

Workflow observability is divided into three layers:

1. **OTel Spans** — Records execution time, errors, and metadata for workflow execution through the `workflow.run`, `workflow.stage`, and `workflow.retry` spans.
2. **Audit Events** — Appends `turn_start`/`turn_end` and workflow-specific records (`workflow_start`, `stage_completed`) as contract audit events through the client.
3. **Workflow State** — Persists the task status and the attempt records, including the failure kind of a failed attempt, in `workflow.sqlite` (see [agent_03_03](agent_03_03_turn-processing-flow-workflow-engine.md)).

These three layers support three use cases: real-time execution monitoring, post-mortem failure investigation, and long-term operational metrics.

## Responsibility Boundary

- **Scope**: Generation and output of observational data during workflow execution.
- **Out of Scope**: Execution logic of the workflow engine itself, decision logic for tool-level approvals.
- **Owners**: `agent/workflow/workflow_engine.py` (`WorkflowEngine`), `agent/tool_audit.py` (Audit Writer).

## Key Constraints

- Workflow execution is mandatory; the workflow engine issues additional observability events beyond `turn_start`/`turn_end`.
- The behavior of the `tool_approval` / `tool_exec` writers outside a workflow context, and which records are mandatory, is stated in [agent_10_02](agent_10_02_operations-and-observability-audit-and-otel.md).
- Session diagnostics do not record workflow completion status; they are separate from the messages table and from workflow state.

## Operational Notes

### Reading Workflow Spans

Span names (`workflow.run`, `workflow.stage`, `workflow.retry`) are defined in [agent_10_02](agent_10_02_operations-and-observability-audit-and-otel.md).

### Troubleshooting Failure

1. Look for the `workflow_start` and `stage_completed` audit records of the run to identify which stage failed; the reading path for those records is the bounded query command the canonical audit runbook [mcp_06_05](../22_mcp/mcp_06_05_reading-audit-logs.md) states.
2. Check the task status and the failed attempt's failure kind in `workflow.sqlite` (see [agent_03_03](agent_03_03_turn-processing-flow-workflow-engine.md)).
3. Refer to OTel spans for detailed execution time and metadata.

### Verifying Normal Operation

- Verify that `workflow_start` occurs after `turn_start`.
- Verify that `stage_completed` occurs at the end of each stage.

## Known Limitations / Unresolved Issues

- Workflow-specific events are additional to `turn_start`/`turn_end` and should be distinguished from them when analyzing logs.
- Workflow information is recorded in audit records and in workflow state; the audit store is not the source of task status.

## Keywords

- agent
- operations
- workflow-observability
- tracing
