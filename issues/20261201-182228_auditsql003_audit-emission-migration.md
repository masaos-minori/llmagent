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

## Adversarial Verification (2026-12-02)
- Confirmed: Agent audit goes through `audit_logger.info(...)` at `tool_audit.py` lines 160, 173, 198, 304, 324 and `audit_event_emitter.py` lines 73 and 139; `AppServices` takes `audit_logger` (`context.py` 361, 378, 388); `AuditUnavailableError` is raised at `tool_audit.py` 254-274; `emit_plan_blocked` is called at `tool_approval.py` 367 and only prints (no audit event); the turn `finally` blocks are at `orchestrator.py` 219 and 229.
- Defect (scope understated): the issue lists the Agent logger path as `AppServices.audit_logger` only. The logger is built in `scripts/agent/factory.py` `_build_audit_logger` from `cfg.obs.audit_log_file` (default `/opt/llm/logs/audit.log` in `config_dataclasses.py` 339 and `config_builders.py` 204-205) and is passed at factory lines 354, 369, and 373 (`audit_logger=audit_logger` into a second consumer at 373). `factory.py` also calls `_build_audit_logger(ctx).info("MemoryServices initialised ...")` at line 235, which is an application message written to the audit log and must move to the application logger, not to the Writer.
- Defect (scope understated): the issue names `_audit_log_safe` helpers in "File write and delete, Git". Confirmed in `git_server.py` 192, `delete_server.py` 179, `write_server.py` 170, but File write/delete and Shell/GitHub ALSO write JSON Lines audit files directly with `open(..., "a")`: `file/write_service.py` 146 (`AUDIT_LOG_PATH=/opt/llm/logs/write_audit.log`), `file/delete_service.py` (`delete_audit.log`), `shell/shell_service.py` 411 (`audit_log_path`), `github/github_service_security.py` 218 (`audit_log_path`). These are separate from `_audit_log()` in `mcp_servers/audit.py`; migrating only `AuditEmission` leaves four direct file writers.
- Defect: the issue's "silent emitter skips" question is answerable now. Skips exist at `tool_audit.py` 132, 171, 196, 322 (all `if audit_logger is None: return`) and in `audit_event_emitter.py` 71 and 135; only `audit_tool_exec` (line 252 onward) is fail-closed, and only for `_MANDATORY_AUDIT_OP_TYPES` excluding the denied path. Approval, workflow, stage, and round events therefore skip silently even for side-effecting tools. This is the exact gap to close; the approved-exception list should be limited to read-only `tool_exec` events.
- Defect: "`turn_completed` write must not replace the original exception": `orchestrator.py` 219-235 has a nested `finally` where `emit_turn_end` is awaited and `deactivate_workflow` runs after it. If `emit_turn_end` raises, `deactivate_workflow` still runs (inner `finally`) but the new exception replaces the in-flight one. Fix: catch and log the audit failure inside the outer `finally` without re-raising. Note the existing event is named `turn_end` and the call `emit_turn_end`; the issue's names `turn_started`/`turn_completed` are new names (the current Agent event is `turn_start`, see `audit_event_emitter.py` docstring).
- Unresolved question answered: MCP servers are `cicd`, `file` (read, write, delete), `git`, `github`, `mdq`, `rag_pipeline`, `shell`, `web_search` under `scripts/mcp_servers/`; the shared path is `server.py`, `dispatch.py`, `audit.py`. Enumerate per-server `main`/bootstrap modules with `rg -n "AuditEmission|_audit_log" scripts/mcp_servers` when planning; this was not exhaustively traced here.
- Prerequisite drift: `issues/20261130-093457_filemcp005_audit-docs-write-policy.md` (File write audit mandatory or best-effort) is still open; File write migration is blocked on it.

## Proposed Realization Approach
- Interface: `AuditClient` protocol in `scripts/audit_store/client.py` with `async emit_event(event) -> Ack` for Agent and a blocking wrapper for MCP handlers (MCP servers are async HTTP services, so prefer the same async client). Provide a `NullAuditClient` only for tests, not for production wiring; production construction fails when the socket is not configured.
- Agent wiring: replace `AppServices.audit_logger` with `audit_client` in `context.py` (constructor tuple at 378 and attribute at 388), build it in `factory.py` instead of `_build_audit_logger`, and delete the `obs.audit_log_file` consumers in issue 006 (not here). Convert `tool_audit.py` functions to build the shared DTO and `await audit_client.emit_event`. Callers in `tool_approval.py`, `tool_runner.py`, `tool_result_audit.py`, `orchestrator.py` become async-safe (check which are sync today; `record_tool_exec` at `tool_runner.py` 344 is called from async code, but confirm before changing signatures).
- Three policies as three small functions, not flags: `emit_side_effect_audit` (raises `AuditUnavailableError`, caller denies), `emit_lifecycle_audit` (catches `Exception`, logs to the application logger, never raises), `emit_diagnostic` (unchanged, not routed to the Writer).
- Approval split: `tool_approval_requested` emitted before the prompt, `tool_approval_decided` after, `tool_approval_blocked` for plan-mode and policy blocks (replace `emit_plan_blocked`'s console-only path by emitting the event and then keeping the console line). A crash after the prompt leaves the requested event as evidence.
- MCP: inject the client into `AuditEmission.__init__`; `emit()` builds the DTO and awaits the client; replace the exactly-once flag with the same semantics but set `_emitted` only after the attempt (so a failed write is not reported as emitted) and keep the "second emission ignored" warning. Convert the four direct file writers (File write, File delete, Shell, GitHub) and the three `_audit_log_safe` helpers to the same `AuditEmission`; File delete and GitHub keep their intent and completion phases (they already satisfy the issue 004 ordering) but the sink changes. Do not change the `applied_audit_failed` reporting.
- Availability: Writer health is checked at MCP startup and per-request; on failure the server's health response (`health_response.py`, `shared/mcp_health_contract.py`) reports side-effecting capabilities `unavailable`, which `McpToolDiscoveryService` (`mcp_tool_discovery.py` lines 50 and 340 already model per-capability `degraded`/`unavailable`) uses to drop them from the Runtime Tool Registry. No new availability mechanism is needed in the registry; add the Writer as a dependency reason.
- Order of work: (1) client and DTO factories, (2) Agent migration with the failure-policy functions, (3) MCP shared path, (4) per-server direct writers, (5) tests; keep legacy writers present but unreferenced until issue 006 (the constraint says "do not delete legacy" so leave dead code, but a removed-name test is added in 006, not here).
- Secret hygiene: `args_preview` currently carries masked args (`mask_args`); convert to `args_hash` plus an allow-listed `resource_scope`, never the preview text, because previews can contain raw queries and paths (acceptance criterion).

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261201-182228
- **Related target files**: `scripts/agent/tool_audit.py`, `scripts/agent/audit_event_emitter.py`, `scripts/agent/tool_approval.py`, `scripts/agent/orchestrator.py`, `scripts/mcp_servers/audit.py`, `scripts/mcp_servers/dispatch.py`
