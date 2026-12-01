# refactor(audit): migrate Agent and MCP audit emission to the Audit Writer

## Priority
High

## Summary
Replace ordinary-logger audit output in the Agent and all MCP servers with typed events sent through an `AuditClient` to the Audit Writer, complete the Agent approval and turn event lifecycle, preserve the MCP exactly-once guard, and tie side-effecting tool availability to Writer health. Application logs, MCP stderr, session diagnostics, and OpenTelemetry stay unchanged. Work package 3 of 6.

## Background
Evidence (Confirmed by repository reads, 2026-12-01):
- The Agent writes audit JSON through the ordinary logger: `scripts/agent/tool_audit.py` calls `ctx.services_required.audit_logger.info(...)` at lines 160, 173, 198, 304, 324, and `scripts/agent/audit_event_emitter.py` does so at lines 73 and 139; `AppServices` takes `audit_logger: Logger` (`scripts/agent/context.py` line 358).
- Plan-mode blocked calls are not audited: `scripts/agent/tool_approval.py` (around lines 364-368) calls `emit_plan_blocked`, which only writes a console line in `scripts/agent/tool_output.py` (lines 58-64); no audit event is emitted.
- `AuditUnavailableError` exists (`scripts/agent/tool_exceptions.py` line 41) and `tool_audit.py` raises it (around line 254) when the audit logger is absent.
- MCP audit lives in `scripts/mcp_servers/audit.py` (`AuditRecord`, `_audit_log`, `AuditEmission`); some servers have their own `_audit_log_safe` helpers (File write and delete, Git).
- `scripts/agent/orchestrator.py` has `finally` blocks around the turn (lines 219 and 229), where a failing `turn_completed` write could replace the original exception once persistence can fail.

Evidence (Explicit in memo, not re-verified): approval request and approval decision are one event today; ordinary loggers fall back to stderr and continue after file-write failure.

## Problem
An ordinary logger cannot give the durable commit acknowledgment an audit system of record needs. Approval coverage is incomplete (plan-mode blocks unaudited; a crash after the prompt leaves no evidence that approval was requested). Side-effect audit failures, turn-lifecycle audit failures, and diagnostic failures would otherwise share one error-handling policy.

## Reason for Change
The new store from issues/20261201-182227_auditsql002_audit-event-store-contract.md is useless until emitters use it, and the legacy-removal issue cannot run until no emitter depends on the logger path. Moving emission also lets the approval and turn lifecycle gaps be closed in the same pass over the same files.

## Implementation Intent
- Remove the Agent and MCP dependency on ordinary loggers for audit persistence; send typed events through one `AuditClient` interface to the Writer.
- Keep the MCP exactly-once guard (`AuditEmission`) and inject the client into it; replace the MCP-specific `AuditRecord` with the shared DTO.
- Use three different failure policies: side-effect audit (fail closed, see the intent-before-dispatch issue), turn-lifecycle audit (must not replace the original turn result or exception), and diagnostics (unchanged).
- Keep application logs, MCP application logs, MCP stderr, session diagnostics, and OpenTelemetry untouched.

## Target Files or Areas
- Agent: `scripts/agent/context.py`, `scripts/agent/audit_event_emitter.py`, `scripts/agent/tool_audit.py`, `scripts/agent/tool_result_audit.py`, `scripts/agent/tool_approval.py`, `scripts/agent/tool_runner.py`, `scripts/agent/orchestrator.py`, `scripts/agent/factory.py`, `scripts/agent/resource_shutdown_coordinator.py`, `scripts/agent/tool_preparation.py`, `scripts/agent/shared/models.py`
- MCP: `scripts/mcp_servers/audit.py`, `scripts/mcp_servers/dispatch.py`, `scripts/mcp_servers/server.py`, bootstrap and main modules for every MCP server (including the per-server `_audit_log_safe` helpers), `scripts/mcp_servers/health_response.py`, `scripts/shared/mcp_health_contract.py`
- Runtime Tool Registry discovery implementation (for removing side-effecting tools when the Writer is unavailable)
- Tests under `tests/agent/` and `tests/mcp_servers/`

## Required Changes
- Agent: replace `AppServices.audit_logger` with `audit_client`; convert `AuditEventEmitter` to typed events; split approval auditing into `tool_approval_requested`, `tool_approval_decided`, and `tool_approval_blocked`; audit plan-mode blocks; convert `tool_exec` to a typed completion event; convert workflow, stage, and round events to the shared DTO; correlate `turn_started` and `turn_completed`; ensure a failed `turn_completed` write does not replace the original turn result or exception; stop writing audit JSON to the application logger.
- MCP: inject `AuditClient` into `AuditEmission`; remove logger output from `_audit_log()`; replace `AuditRecord` with the shared DTO; restrict preconditions and postconditions to safe typed structures; convert requested and canonical targets to non-sensitive identifiers; keep exactly one audit event per authenticated call; record disabled, validation, authorization, unknown-tool, and unexpected-error outcomes; verify Writer connectivity, schema version, and health at MCP startup; remove side-effecting tools from availability when the Writer is unavailable.
- Availability: decide whether the Agent may start in read-only mode when the Writer is unavailable; if permitted, remove side-effecting tools from the Runtime Tool Registry; remove silent emitter skips or limit them explicitly to approved read-only events; reflect runtime Writer disconnects in health and tool availability.

## Constraints
- Follow the decisions in issues/20261201-182226_auditsql001_audit-domain-writer-boundary.md and the contract in issues/20261201-182227_auditsql002_audit-event-store-contract.md.
- Do not change ordinary application logging, MCP stderr, session diagnostics, or OpenTelemetry.
- Raw queries, URLs, absolute paths, and credentials must not be persisted.
- Do not delete legacy writers or configuration in this issue (the final issue does that), but no new code may write audit data to a logger.
- Respect `rules/coding.md` and the import-layer contract; Agent code must not import MCP server internals.

## Acceptance Criteria
- Agent and MCP audit events are no longer serialized to application loggers, and all audit events go to the Audit Writer.
- MCP exactly-once emission is preserved.
- Plan-mode blocked calls are audited; approval request and approval decision are distinguishable.
- Agent and MCP events can be correlated by operation and request IDs.
- Raw queries, URLs, absolute paths, and credentials are not persisted.
- Writer outages affect side-effecting tool availability, and ordinary application logging works as before.

## Testing Expectations
- Update and add tests: Agent audit, MCP audit, exactly-once, approval and turn-lifecycle (including the failed `turn_completed` write not masking the original exception), plan-mode block audit, availability and health with a down Writer, and secret-leakage tests.
- Full validation per `rules/toolchain.md`; run affected directories' tests and the taxonomy gate.

## Documentation Impact
Update Agent and MCP audit documentation (`docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md`, `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`) for the new emission path, event lifecycle, and availability behavior; record Needs Confirmation items for any decision left open.

## Out of Scope
- The Writer, DDL, and event contract (previous issue); the intent-before-dispatch flow and outcome propagation (next issue); operations controls; legacy removal.

## Dependencies
- Depends on issues/20261201-182227_auditsql002_audit-event-store-contract.md; depended on by issues/20261201-182229_auditsql004_audit-intent-before-dispatch.md, issues/20261201-182230_auditsql005_audit-ops-recovery-query.md, issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md.
- Related: `issues/20261130-093457_filemcp005_audit-docs-write-policy.md` asks for an owner decision on whether the File write dedicated audit log is mandatory or best-effort; that decision affects how File write audit migrates here. Settle it before migrating File write audit.

## Unresolved Questions
- 不明: whether the Agent may start in read-only mode with the Writer down (decision also named in the architecture issue).
- 不明: which silent emitter skips (`if ctx.services_required.audit_logger is None`) are approved read-only exceptions.
- 不明: the full list of MCP servers and their bootstrap and main modules to change; enumerate by search before editing.
- Assumption: this issue is large; the plan stage may split Agent and MCP migration.

## AI Implementation Instruction
- Change only the emission path; keep every non-audit logging call as is.
- Verify each claim about current emitters against the file before editing; do not widen scope to legacy deletion.
- Stop and report if the Writer interface from the previous issue is not available.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261201-182228
- **Related target files**: `scripts/agent/tool_audit.py`, `scripts/agent/audit_event_emitter.py`, `scripts/agent/tool_approval.py`, `scripts/agent/orchestrator.py`, `scripts/mcp_servers/audit.py`, `scripts/mcp_servers/dispatch.py`
