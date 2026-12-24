---
title: "Agent Operations and Observability - Audit Log and OTel"
area: agent
tags:
  - agent
  - operations
  - audit-log
  - otel
  - observability
related:
  - agent_00_document-guide.md
  - agent_10_01_operations-and-observability-startup-and-health.md
  - agent_10_03_operations-and-observability-workflow-observability.md
  - agent_10_04_operations-and-observability-validation-and-troubleshooting.md
  - agent_10_05_operations-and-observability-monitoring.md
  - agent_10_06_operations-and-observability-rag-diagnostics-and-memory.md
  - agent_08_04_configuration-mcp-approval-obs.md
---

# Agent Operations and Observability

- Configuration → [agent_08_04_configuration-mcp-approval-obs.md](agent_08_04_configuration-mcp-approval-obs.md)

## Purpose

To document the design intent and operational methods for audit logs and OTel tracing.

## Design Intent

### Audit Logs

The Orchestrator's `_execute_turn` bracket emits exactly one `turn_end` event per user turn on every exit path (success, soft LLM error, workflow halt, escaping exception, cancellation); `AuditEventEmitter` is the single emitter of both lifecycle events. Workflow-specific events (`workflow_start`, `stage_completed`) are additionally issued by the workflow engine.

Audit logs serve as a persistent record, enabling analysis even after restarts. Unlike in-session observation counters like `RuntimeStats`, they can be used for incident response and change management decisions.

The `args_preview` field of agent-side `tool_approval` and `tool_exec` events is bounded after masking: a preview whose serialized form exceeds the limit (1500 characters) is replaced by an object holding a `preview` string cut to that limit and a boolean `truncated` key set to true. Treat a row carrying `truncated: true` as structurally reduced; the marker is distinct from the masked string value. Rows within the limit are unchanged, and MCP-side audit records are not bounded by this rule.

### OTel Tracing

The OTel SDK is treated as an optional dependency; the agent always falls back to a NoOp implementation so it can start even in environments where it is not installed. A global `TracerProvider` is intentionally not configured to allow multiple tracer instances to coexist within a process and to prevent contamination between tests.

## Responsibility Boundaries

- **In Scope**: Output of observability data from the agent process (audit logs, OTel spans).
- **Out of Scope**: Data transmission to external systems, details of metrics collection infrastructure.
- **Owners**: `agent/tool_audit.py` (event builder and append through the client),
  `shared/otel_tracer.py` (tracer initialization).

## Key Constraints

- Audit events are appended through the audit client (`scripts/audit_store/client.py`), which is
  the only append path: no consumer carries its own audit sink and the Agent writes no audit file,
  so there is no Agent-side audit log path in the configuration. The shape and the closed
  vocabularies are read from `scripts/audit_store/events.py`; the Agent adds no shape of its own.
  The Writer is a separate process that the client reaches over its socket (ADR-018), so a process
  whose Writer cannot be reached is refused with the typed `AuditUnavailableError`, which is the
  caller-visible unavailable state.
- OTel is configured in `config/agent.toml` (see agent_08_04); an empty `otel_endpoint` writes spans to standard output.
- Calling `audit_approval`, or `audit_tool_exec` for a call that is not mandatory, outside a
  workflow context (empty `workflow_id`) writes no event and is counted and reported with one
  warning naming the writer and the tool, so the skipped write is never read as success. A
  mandatory `tool_exec` record that cannot be written raises `AuditUnavailableError` instead (see
  Mandatory and Best-Effort Records).

## Operational Notes

### Reading Audit Logs

- `turn_start` / `turn_end` occur in every turn; `turn_end` carries the workflow context (`workflow_id`). Workflow-engine events are additional (see agent_10_03). `turn_end` also carries `error_kind` (`None` on success; e.g. `'PREMATURE_EOF'`, `'RuntimeError'`, `'CancelledError'` on failure paths) and `partial_completion`; `elapsed_ms` is measured from turn entry (captured before `emit_turn_start`), not process uptime.
- Without a reachable Writer nothing is written: an audit-required append is refused with
  `AuditUnavailableError` before the operation runs, and a best-effort append failure is counted
  and reported rather than skipped. Records are read from the store through the canonical audit
  runbook [mcp_06_05](../22_mcp/mcp_06_05_reading-audit-logs.md), which states the bounded read path;
  this section does not restate it.

### Record Kinds

- **Audit events** (`turn_start`, `turn_end`, `workflow_start`, `stage_completed`, `tool_approval`, `tool_exec`, `round_exec`): contract events appended to the `audit.sqlite` store through the client. They record what happened, for incident response and change management.
- **Application log**: free-form operational messages in the application log (`agent.log`). It is not an audit record and does not replace one.
- **OTel spans**: timing and error traces for the guard-fallback final-answer LLM call and workflow runs, stages, and retry waits. They are optional and are not an audit record.
- **Session diagnostics**: operator-facing rows in `session_diagnostics` (LLM transport errors, guard hints, session summaries). They are separate from audit events and from conversation messages.

### Mandatory and Best-Effort Records

- **Mandatory**: the `tool_exec` record of a side-effecting call (write, delete, execute, or API write) other than a denied call. When the client cannot reach the Writer, the call identity (`request_id` or `source`), the logical call id (the raw `idempotency_key` the dedup store keys on: [db_09](../41_db/db_09_mcp_dedup_and_execution_snapshot.md)), or the workflow context is missing, `audit_tool_exec` raises `AuditUnavailableError`, and the caller treats the call as denied (fail-closed; record shape: [mcp_02_03](../22_mcp/mcp_02_03_audit-logging-and-errors.md)).
- **Best-effort**: every other record — `turn_start`, `turn_end`, `workflow_start`, `stage_completed`, `round_exec`, `tool_approval`, and the `tool_exec` record of a read-only or denied call. A missing workflow context, or an append that the client refuses on this path, writes no record and is counted and reported with one warning naming the writer and the tool; it is never reported as a successful write.
- The writers do not catch an exception raised by the append call, with one approved exception (owner decision of 2026-12-04): the read-only `tool_exec` path is not an audit-required operation, so a refused append there is counted and reported instead of denying the call (Explicit in code — `scripts/agent/tool_audit.py`).

### Reading OTel Spans

Expected span names:
- `final_answer` — Final-answer LLM call after a tool-loop guard
- `workflow.run` — Workflow execution
- `workflow.stage` — Stage execution
- `workflow.retry` — Retry wait

### Troubleshooting

- Use the audit store or `session_diagnostics` to check LLM transport errors or token statistics.
- To extract spans, use `grep '"name":' <agent log file>`.

## Known Limitations / Unresolved Items

- OTel is an optional dependency and is typically disabled outside of production environments.
- Because a global `TracerProvider` is not configured, tracing integration with other processes is not possible.

## Keywords

- agent
- operations
- audit-log
- otel
- observability
