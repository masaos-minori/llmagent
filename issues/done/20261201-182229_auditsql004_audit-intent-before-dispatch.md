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

## Adversarial Verification (2026-12-02)
- Confirmed: `write_outcome.py` defines three outcomes (`outcome_unknown`, `applied_audit_failed`, `confirmed-not-applied`), `NO_AUTO_RETRY_OUTCOMES`, `AUDIT_PHASES`; File delete and GitHub implement intent and completion audits; `issues/20261130-093455_filemcp003_applied-audit-failed-outcome.md` is still open (in `issues/`), so the transport write-outcome field does not exist yet.
- Resolved (was 不明): `NO_AUTO_RETRY_OUTCOMES` is referenced by no module outside `write_outcome.py` (searched `scripts` and `tests`). Existing consumers of the individual constants: `scripts/mcp_servers/cicd/cicd_models.py` (`OUTCOME_UNKNOWN`) and `scripts/mcp_servers/git/write_protection_pipeline.py` (`CONFIRMED_NOT_APPLIED`, `OUTCOME_UNKNOWN`). A spelling change of `confirmed-not-applied` therefore touches those definitions, Git protection tests, and any doc quoting the hyphenated value. `scripts/agent/shutdown_budget.py` has an unrelated `ShutdownOutcome.OUTCOME_UNKNOWN`; it must not be conflated with the write outcome.
- Resolved (was 不明): outcomes beyond the three do not exist in `scripts` as write outcomes (`rejected`, `denied`, `partially_applied`, `applied_postcondition_failed`, `termination_unconfirmed` have no definition in `write_outcome.py`; `denied` appears only as an audit error type `_ERROR_TYPE_DENIED` in `tool_audit.py`). They are new values, not extensions of existing consumers.
- Resolved (was 不明/Assumption): `tool_call_state` before dispatch exists. `tool_runner.py` documents the state machine `pending → dispatch_starting → dispatched → response_received → …` (line 93), writes `pending` before dispatch (line 158), and moves to `dispatch_starting` (line 103). The issue's "standard flow" must be mapped onto these real states: the audit intent commit goes between `pending` and `dispatch_starting`. Stale-state recovery is already in `scripts/agent/workflow/tool_call_state_ops.py`: `pending` and `dispatch_starting` are `_STALE_REPLAYABLE_STATES`, while `dispatched` and `response_received` are `_STALE_OUTCOME_UNKNOWN_STATES`. This means the two required crash points are already distinguishable by state: crash after intent and before dispatch leaves `pending`/`dispatch_starting` (replayable, so the intent event must be reconcilable with that replay), and crash after dispatch leaves `dispatched`/`response_received` (outcome unknown). Reconciliation therefore needs the intent event's `operation_id` stored in or derivable from the state row, not a new state.
- Defect: "completion commit failure returns `applied_audit_failed` or `outcome_unknown` by execution evidence" is under-specified. Rule: if a response was received (`response_received`), the side effect is known to have been applied or rejected by the server, so a completion commit failure is `applied_audit_failed`; if no response was received (timeout or transport error after dispatch), the result is `outcome_unknown` regardless of audit. These two cases must be separated in code by the state reached, not by exception type.
- Defect: a replayable stale state (`pending`/`dispatch_starting`) is auto-replayed today. With an intent event already committed for that `operation_id`, a replay would produce a second intent for one operation. The recovery path (`mcp_call_recovery.py`) must reuse the same `operation_id` and either skip the intent commit when one is already acknowledged or emit a distinct `replay` event; this is not addressed in the issue and must be decided at plan time.
- Defect: "preview creates no intent event". Where preview is detected (preview execution mode) must be located before coding; search `tool_preparation.py` and `execution_context.py` (this was not traced here, so state it as Needs Confirmation until read).
- Conflict check with File and GitHub: they write their own intent and completion audit inside the service, after the dispatch has reached the MCP server. If the Agent also commits an intent before dispatch, one operation has two intents (Agent-level and server-level). Resolve with one rule: the Agent intent is the authoritative dispatch gate; the MCP server's phase events carry the same `operation_id` and are `phase` events of the same operation, not independent intents. The issue's "preserve existing File and GitHub behavior" and "stop and report if it conflicts" are therefore both triggered; record this as the first plan decision.

## Proposed Realization Approach
- Order in `tool_runner.py`: validation and approval (unchanged) → `pending` (existing) → `await audit_client.emit_event(tool_dispatch_intent)` which returns only after the Writer commit acknowledgment → `dispatch_starting` (existing) → dispatch → `response_received` → `await audit_client.emit_event(tool_dispatch_completion)` → terminal state. Intent failure (`queue_full`, `timeout`, `schema_mismatch`, connection error) raises a typed `AuditIntentPersistError` that maps to the result `audit_intent_persist_failed` with outcome `confirmed_not_applied`, and the `pending` row is moved to a terminal non-replayable `aborted` state or deleted per the existing state vocabulary (decide in plan; do not leave a replayable `pending` after refusing dispatch).
- `operation_id`: generated once per logical call, equal to the logical call id already used as `idempotency_key` (`_logical_call_id(pc)`), so the join between `tool_call_state` and audit events is by `operation_id` with `args_hash` as an integrity check, with no new column in `workflow.sqlite` if the existing key already carries it; confirm against `tool_call_state_ops.py` schema before deciding, because a schema change must follow `rules/persisted-schema-change.md`.
- Vocabulary: extend `WriteOutcome` in `shared/write_outcome.py` with the new values, and decide the spelling once (recommendation: underscore everywhere, matching every other value and the memo; migrate `confirmed-not-applied` in `cicd_models.py`/Git protection/tests/docs in one change with a removed-name check, since there is no compatibility reader requirement for outcomes). Add `NO_AUTO_RETRY_OUTCOMES` members `partially_applied` and `termination_unconfirmed` in addition to the two present values; `applied_postcondition_failed` also should not auto-retry (owner to confirm).
- Propagation: reuse the field added by `filemcp003` (do not start before it lands); the MCP side maps its completion-audit failure to the response field, the Agent maps the response field to `tool_exec` completion event and the Agent-visible result text, and `NO_AUTO_RETRY_OUTCOMES` is wired into the retry decision in `mcp_call_recovery.py` and the stale-state scan so `outcome_unknown` states are never replayed.
- Writer timeout before dispatch: treat identically to an intent commit failure; use a dispatch-gate timeout shorter than the tool timeout and configurable in `audit_writer.toml`/agent config.
- Tests: fault-injecting fake `AuditClient` (fail intent, delay intent, fail completion) driving `tool_runner`; assert no transport call is made on intent failure; assert completion failure after `response_received` yields `applied_audit_failed`; kill-point tests for the two crash windows using the stale scan; preview test asserting zero client calls.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261201-182229
- **Related target files**: `scripts/agent/tool_runner.py`, `scripts/agent/tool_result_audit.py`, `scripts/shared/write_outcome.py`, `scripts/shared/transport_dto.py`, `scripts/mcp_servers/dispatch.py`, `scripts/mcp_servers/dedup_gate.py`
