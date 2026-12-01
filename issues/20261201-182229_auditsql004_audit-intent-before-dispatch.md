# security(audit): require committed audit intent before side-effect dispatch and propagate completion outcomes

## Priority
High

## Summary
Do not dispatch a side-effecting tool until the Audit Writer has acknowledged a committed intent event, and do not report a completion-audit failure as an ordinary failure or a confirmed non-execution: report `applied_audit_failed` and prohibit automatic retry. Keep `workflow.sqlite.tool_call_state` as execution state and correlate it with audit events by operation ID, call ID, and argument hash. Work package 4 of 6.

## Background
Evidence (Confirmed by repository reads, 2026-12-01):
- `scripts/shared/write_outcome.py` already defines `outcome_unknown`, `applied_audit_failed`, and `confirmed-not-applied`, `NO_AUTO_RETRY_OUTCOMES` (the first two), and `AUDIT_PHASES` (`intent`, `completion`).
- The File delete service already writes an intent audit before the destructive call and a completion audit after it, reporting `applied_audit_failed` when the completion audit cannot be written (`scripts/mcp_servers/file/delete_service.py` lines 107 and 150; `delete_server.py` line 182); GitHub does similarly (`github_service_security.py` line 237, `github_server.py` line 254).
- `scripts/agent/tool_audit.py` raises `AuditUnavailableError` when audit is unavailable (around line 254), which is fail-closed before the call but cannot undo an already completed operation if it occurs during completion auditing.
- `issues/20261130-093455_filemcp003_applied-audit-failed-outcome.md` records that the transport response (`CallToolResponse`) has no write-outcome field, so `applied_audit_failed` does not reach the Agent today.

Evidence (Explicit in memo, not re-verified): the current `tool_exec` audit event is written after the tool result is received, and `workflow.sqlite.tool_call_state` is written `pending` before dispatch as execution state, not audit evidence.

## Problem
Pre-dispatch intent commit and post-execution completion commit are not separated for all side-effecting tools, so an audit failure can occur after the side effect has landed and be reported as an ordinary failure. Agent, MCP, dedup, workflow state, and transport responses do not share one write-outcome vocabulary or propagate it.

## Reason for Change
A side effect without a durable audit record, or a completion-audit failure reported as "not executed", can lead to unsafe automatic retry of Git writes, file deletion, or API writes. This is the security-sensitive behavior the audit store exists to protect, and it depends on the Writer and emission migration landing first.

## Implementation Intent
- Standard flow: request preparation and validation; policy check; approval; `tool_call_state=pending`; commit audit intent; `tool_call_state=dispatch_starting`; dispatch; reconcile result; commit audit completion; move `tool_call_state` to a terminal state; return the client response. Preview execution creates no audit intent and no side-effecting `tool_call_state` row.
- Extend the existing `write_outcome` vocabulary rather than creating a parallel one; the memo's outcome set is `rejected`, `denied`, `confirmed_not_applied`, `applied`, `partially_applied`, `applied_postcondition_failed`, `outcome_unknown`, `applied_audit_failed`, `termination_unconfirmed`.
- Failure contract: intent commit failure prohibits dispatch, returns `audit_intent_persist_failed`, and is classified `confirmed_not_applied`; Writer timeout before dispatch prohibits dispatch; completion commit failure returns `applied_audit_failed` or `outcome_unknown` by execution evidence and prohibits automatic retry; dedup or recovery after a Writer outage does not re-execute without explicit reconciliation.
- Reuse the File and GitHub behavior already in code as the reference, and generalize it through the transport and Agent path.

## Target Files or Areas
- `scripts/agent/tool_runner.py`, `scripts/agent/tool_result_audit.py`
- `scripts/shared/write_outcome.py`, `scripts/shared/transport_dto.py`, `scripts/shared/mcp_call_state_contract.py`, `scripts/shared/mcp_dedup*.py`
- `scripts/mcp_servers/dispatch.py`, `scripts/mcp_servers/execution_context.py`, `scripts/mcp_servers/dedup_gate.py`, `scripts/mcp_servers/models.py` (`CallToolResponse`)
- Workflow state-store and call-recovery implementations
- Agent and MCP tool-result transport tests

## Required Changes
- Commit an audit intent event and receive the Writer acknowledgment before dispatching any side-effecting tool; correlate it with `tool_call_state` by operation ID, call ID, and argument hash.
- Separate the completion commit from the intent commit, and propagate completion-audit failure to the Agent response as `applied_audit_failed` or `outcome_unknown`.
- Extend the shared write-outcome vocabulary, and carry the extended outcomes through the write-outcome field and Agent handling that `issues/20261130-093455_filemcp003_applied-audit-failed-outcome.md` adds, and through dedup and workflow state; do not add a second transport field.
- Never retry `applied_audit_failed`, `partially_applied`, or `outcome_unknown` automatically; make a crash after intent commit and before dispatch, and a crash after dispatch and before completion, identifiable for reconciliation.
- Ensure preview execution creates neither an intent event nor a side-effecting `tool_call_state` row.

## Constraints
- Depends on the Writer, event contract, and emission migration; do not start until they are available.
- Keep `workflow.sqlite.tool_call_state` as execution state; do not turn it into audit evidence or merge the two stores.
- No cross-store transaction; the ordering in the standard flow provides correlation, not atomicity.
- Preserve existing File and GitHub behavior that already satisfies this contract; do not regress their tests.

## Acceptance Criteria
- No side-effecting tool is dispatched without a committed audit intent.
- `tool_call_state` and audit events can be joined by operation ID.
- Completion-audit failure reaches the Agent response.
- `applied_audit_failed`, `partially_applied`, and `outcome_unknown` are never retried automatically.
- Preview creates no intent event.
- A crash after intent commit but before dispatch, and a crash after dispatch but before completion, are each identifiable for reconciliation.

## Testing Expectations
- Tests for each failure-contract case (intent failure, Writer timeout before dispatch, completion failure, dedup or recovery after a Writer outage), each outcome's retry behavior, preview, and crash-point identification; Agent and MCP tool-result transport tests for outcome propagation.
- Full validation per `rules/toolchain.md`; run dedup, workflow, and transport test directories.

## Documentation Impact
Update the write-outcome, dedup, transport, and audit documentation for the intent and completion flow, the outcome vocabulary, and the no-auto-retry rule; record Needs Confirmation items for unresolved reconciliation details.

## Out of Scope
- The Writer and event contract, the general emission migration, retention and backup, and legacy removal; changing deduplication semantics beyond the no-auto-retry and reconciliation rules above.
- Adding the optional write-outcome field to `CallToolResponse` and the shared transport DTOs, populating it for File delete, and connecting `NO_AUTO_RETRY_OUTCOMES` to the Agent retry path (owned by `issues/20261130-093455_filemcp003_applied-audit-failed-outcome.md`).

## Dependencies
- Depends on issues/20261201-182227_auditsql002_audit-event-store-contract.md and issues/20261201-182228_auditsql003_audit-emission-migration.md; depended on by issues/20261201-182230_auditsql005_audit-ops-recovery-query.md and issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md.
- Depends on `issues/20261130-093455_filemcp003_applied-audit-failed-outcome.md`, which lands first and adds the optional closed-vocabulary write-outcome field to `CallToolResponse` and the shared transport DTOs, populates `applied_audit_failed` for File delete, parses it in HTTP transport and Agent result handling, and connects `NO_AUTO_RETRY_OUTCOMES` to the Agent retry path. This issue reuses that field and does not add a second one. Coordination decision (2026-12-01): filemcp003 stays a separate issue because it does not depend on the Audit Writer and can proceed now.
- Related: `issues/20261130-093457_filemcp005_audit-docs-write-policy.md` (File write audit policy decision).

## Unresolved Questions
- 不明: the spelling of the not-applied outcome (`confirmed-not-applied` in `write_outcome.py`, `confirmed_not_applied` in the memo) and whether to rename, which affects existing consumers. This issue owns that decision; `filemcp003` keeps the existing values unchanged.
- 不明: whether `termination_unconfirmed`, `partially_applied`, `applied_postcondition_failed`, `rejected`, and `denied` already exist anywhere in code; only three outcomes exist in `write_outcome.py`.
- 不明: where the Agent retry and reconciliation path that should consume `NO_AUTO_RETRY_OUTCOMES` lives (the File issue also lists this as not located).
- Assumption: Agent-side `tool_call_state=pending` before dispatch already exists as the memo states; verify in `tool_runner.py`.

## AI Implementation Instruction
- Keep changes on the side-effect boundary; do not alter unrelated tool behavior.
- Reuse and extend `write_outcome.py`; do not add a second outcome vocabulary.
- Stop and report if the File and GitHub behavior conflicts with the required ordering instead of rewriting it.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261201-182229
- **Related target files**: `scripts/agent/tool_runner.py`, `scripts/agent/tool_result_audit.py`, `scripts/shared/write_outcome.py`, `scripts/shared/transport_dto.py`, `scripts/mcp_servers/dispatch.py`, `scripts/mcp_servers/dedup_gate.py`
