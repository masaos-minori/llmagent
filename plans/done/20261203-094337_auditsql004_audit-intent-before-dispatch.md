## Goal
- Make a committed audit intent a precondition for dispatching any side-effecting tool, keep the intent
  commit and the completion commit separate, and report a completion-audit failure as a write outcome
  rather than as an ordinary failure or a confirmed non-execution, so that automatic retry is refused for
  every outcome that may already have landed. One shared write-outcome vocabulary is read by the Agent,
  the transport, the dedup gate, and the workflow state store. Work package 4 of 6.

## Priority
High

## Scope
- **In-Scope**: the write-outcome vocabulary decision and its extension; the intent-before-dispatch gate
  in the Agent execution path; the separation of intent and completion commits and the classification of a
  completion-audit failure by the state reached; the no-auto-retry rule connected to the replay decision;
  the two crash windows kept identifiable; the preview guarantee; the outcome propagation that reuses the
  transport field another issue adds; documentation for the flow, the vocabulary, and the no-auto-retry rule.
- **Out-of-Scope**: the Audit Writer, the event contract, the general emission migration, retention and
  backup, legacy removal; adding the write-outcome field to `CallToolResponse` and the shared transport DTOs
  and wiring it into the HTTP transport and Agent result handling (owned by `issues/20261130-093455_filemcp003_applied-audit-failed-outcome.md`);
  a second transport outcome field; turning `workflow.sqlite.tool_call_state` into audit evidence or merging
  the two stores; any cross-store transaction; changing deduplication semantics beyond the no-auto-retry and
  reconciliation rules.
- **Dependencies**: the event contract and the single emission entry point must exist before an intent can be
  committed and acknowledged, and the transport outcome field must exist before the outcome can reach the
  Agent response. The File write audit policy decision is related but not an ordering dependency.
  - **Depends on**: plans/20261203-072812_auditsql002_audit-event-store-contract.md | phase all | the event contract, DDL, store identity, and append-only interface are what a committed intent means; without them there is no acknowledged write.
  - **Depends on**: plans/20261203-092459_auditsql003_audit-emission-migration.md | phase all | the client is the only place that emits an event, so the intent gate calls it rather than building a record.
  - **Depends on**: issues/20261130-093455_filemcp003_applied-audit-failed-outcome.md | phase all | it lands first and adds the single write-outcome field this Plan reuses; this Plan does not add a second field.
  - **Ordering note**: this Plan's Phase 1 vocabulary decision is upstream of the emission plan's assertion
    rows, which name the values this Plan decides. The emission plan records that naming is owned here, so the
    freeze order is this Plan's decision, then the emission plan's assertion rows. The two plans share
    `scripts/agent/tool_result_audit.py`, `tests/agent/test_tool_runner.py`,
    `tests/agent/test_dedup_audit_correlation.py`, `tests/mcp_servers/test_mcp_dispatch.py`,
    `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`, and
    `docs/00_governance/governance_03_issue-and-uncertainty-management.md`; `tools/check_plan_target_overlaps.py`
    reports no conflict, so the overlap is a sequencing dependency, not a scope conflict.

## Background
The audit store exists to make a side effect provable after it lands. Two facts make that impossible today:
the Agent writes its audit record after the tool result is received, so nothing is durably recorded before
the side effect happens; and the outcome of a write that cannot be confirmed has no path to the caller, so a
replay decision is made without knowing whether the write already landed.

Verified against current source (2026-12-03, revision `2846ba7e21e04e9a678c79f49b371bf72c6736a7`):
- `scripts/shared/write_outcome.py` defines three outcomes (`OUTCOME_UNKNOWN` line 25, `APPLIED_AUDIT_FAILED`
  line 26, `CONFIRMED_NOT_APPLIED` line 27), `NO_AUTO_RETRY_OUTCOMES` lines 33-35 (the first two), and
  `AUDIT_PHASES` line 37 (`intent`, `completion`). `build_write_audit_fields()` lines 40-61 emits
  `op`, `phase`, `session`, `request`, `call` and has no `operation_id` field.
- `NO_AUTO_RETRY_OUTCOMES` has one consumer in `scripts/`: `scripts/agent/tool_loop_guard.py`
  imports it at line 26, records outcomes through `record_no_auto_retry()` at line 330, and blocks
  automatic retry at the guard decision point (line 483, filemcp003 REQ-008). Tests read the set
  directly. The rule is enforced at the in-process guard, but not at the replay-directive gate or the
  recovery service. Corrected 2026-12-04; the earlier claim that no consumer exists in `scripts/` is stale.
- File delete already writes an intent audit before `unlink()` (`scripts/mcp_servers/file/delete_service.py`
  lines 162-165, fail closed through `FileAuthorizationError`) and reports `APPLIED_AUDIT_FAILED` when the
  completion record cannot be written (line 183-184, response fields `file_info` and `write_outcome`; re-measured 2026-12-04). The issue's line numbers 107
  and 150 now point at the method docstring; the behavior is confirmed at the current lines.
- GitHub writes its intent record before the API call (`scripts/mcp_servers/github/github_service_security.py`
  `_write_intent_audit()` at line 225, fail closed) and reports `applied_audit_failed` at line 249.
- `scripts/mcp_servers/git/write_protection_pipeline.py` reports `CONFIRMED_NOT_APPLIED` for a result that
  claimed success and `OUTCOME_UNKNOWN` when the deadline fired before the write could be confirmed.
  `scripts/mcp_servers/cicd/cicd_models.py` uses `OUTCOME_UNKNOWN` as a dispatch state.
- `scripts/agent/tool_runner.py` documents the state machine `pending → dispatch_starting → dispatched →
  response_received → completed/failed` (lines 92-97), writes `pending` before dispatch through
  `_record_pending_state()` (line 157, called at line 101; re-measured 2026-12-04), and refuses to run a side-effecting call when the
  state row cannot be recorded (`IntentRecordUnavailableError`). Preview calls return before the row is written
  (line 173). The audit record is written after the result, through `scripts/agent/tool_result_audit.py`
  `record_tool_exec()`.
- `scripts/agent/workflow/tool_call_state_ops.py` splits the stale scan into two groups: `_STALE_REPLAYABLE_STATES`
  (line 141, `pending`, `dispatch_starting`) become `interrupted` and are replayed; `_STALE_OUTCOME_UNKNOWN_STATES`
  (line 142, `dispatched`, `response_received`) become `outcome_unknown` and are never replayed. The vocabulary in
  `scripts/agent/workflow/models.py` `TOOL_CALL_STATES` (lines 24-34) has no `aborted` state, and `reconciliation_required`
  is documented as vocabulary-only until a writer exists.
- `scripts/db/schema_sql.py` line 275 carries the `state` CHECK constraint for `tool_call_state`; the columns are
  `idempotency_key`, `task_id`, `tool`, `state`, `retry_class`, `args_hash`, `created_at`, `updated_at`.
- Preview detection: `scripts/agent/tool_preparation.py` resolves the mode through `resolve_execution_mode()`
  (line 287, `execution_mode` set at line 189); the `execution_mode == "preview"` guard is at
  `scripts/agent/tool_runner.py` line 172; `_HEADER_MODES` is at line 26 of
  `scripts/mcp_servers/execution_context.py`.
- `scripts/mcp_servers/models.py` `CallToolResponse` (line 62, re-measured 2026-12-04) has `result`, `is_error`, `dedup_state`,
  `execution_mode`, `side_effect_applied` and the write-outcome field at line 85, so `applied_audit_failed` reaches
  the Agent. The issue's claim that the model has no write-outcome field, and the earlier statement that the issue
  adding it was still open in `issues/`, are corrected: the field landed in `491371c1b` and
  `issues/20261130-093455_filemcp003_applied-audit-failed-outcome.md` is archived in `issues/done/`.
- The Agent's pre-dispatch audit today is `audit_approval` in `scripts/agent/tool_audit.py` (event name
  `audit_approval`), which is a best-effort silent skip for operation types outside `_MANDATORY_AUDIT_OP_TYPES`
  (the set at line 37, the `mandatory` decision at line 254, re-measured 2026-12-04; the recorded line 249 is
  superseded); it is an approval record, not a committed intent. `AuditUnavailableError` is raised only for the
  mandatory path (re-measured 2026-12-04: raises at 260, 267, 273, 280; the recorded pair 254 and 261 is
  superseded).

Re-verified 2026-12-07 at HEAD `9b1245a9c40d62ed2de2660eeca8e93c36d0f57f` (adversarial verification, this cycle):
- Citation drift only; no behavioral claim failed. Current positions: `scripts/agent/tool_audit.py`
  `_MANDATORY_AUDIT_OP_TYPES` line 54 (was 37), `AuditUnavailableError` raised at 226 and 236;
  `scripts/mcp_servers/execution_context.py` `resolve_execution_mode()` called at 54 and 100 (line 63 is
  `configure_tool_preview_capabilities()`); `scripts/mcp_servers/github/github_service_security.py`
  `_write_intent_audit()` at 242, `applied_audit_failed` at 253; `scripts/mcp_servers/git/write_protection_pipeline.py`
  233 and 258; `scripts/mcp_servers/file/delete_service.py` intent append at 176-177; `scripts/agent/tool_runner.py`
  state-machine docstring 142-147, `_record_pending_state()` 213-259 called at 156, preview guard at 228;
  `scripts/agent/workflow/tool_call_state_ops.py` `_STALE_REPLAYABLE_STATES` 150, `_STALE_OUTCOME_UNKNOWN_STATES` 151,
  `classify_stale_pending()` from 201, `reconstruct_replay_directives()` from 263, `nosec B608` at 155 (was 145);
  `scripts/agent/workflow/state_store.py` guarded-update reference at 187 (was 175); `scripts/agent/mcp_call_recovery.py`
  `_LEDGER_STATES` at 45 (was 34); `scripts/agent/workflow/workflow_engine.py` `build_turn_control_message()` 185,
  `_build_replay_directives()` 233, unreplayable condition 225, the set imported at 19;
  `scripts/mcp_servers/dedup_gate.py` docstring 43-45, outcome decision at 270, `GateDecision.outcome()` 77 (was 69,
  then 75); `scripts/mcp_servers/dispatch.py` attaches `write_outcome` at 300, 531, 617 (was 257, 476, 562);
  `scripts/db/schema_sql.py` `tool_call_state` at 234 with the state CHECK at 238 (was 271 and 275);
  `scripts/agent/workflow/models.py` `TOOL_CALL_STATES` 26-36 (was 24-34);
  `docs/41_db/db_02_architecture_and_schema-schema-reference.md` line 44 (was 46);
  `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` quotes the value at line 127 (was 118) and the per-server
  decisions at line 33 (was 60); `docs/00_governance/governance_03_issue-and-uncertainty-management.md` `NC-004`
  at line 270 (was 406).
- `SHARED-009` is no longer in the governance ledger (only `SHARED-003`–`SHARED-006` remain), and `NC-004` states that
  the Audit Writer process is implemented; `config/audit_writer.toml` exists (initial values approved 2026-12-07) and
  `scripts/audit_store/` holds the client, the event contract, and the Writer process, so the Operational state
  paragraph's "no audit writer process exists yet" and "`config/audit_writer.toml` does not exist" are superseded.
- The plan's own scope is executed at HEAD: the rename is applied at the definition (`scripts/shared/write_outcome.py`
  line 27), the pinned assertion (`tests/shared/test_write_outcome.py` line 25), and both doc quotes; the intent gate is
  implemented through `_commit_intent()` (`scripts/agent/tool_runner.py` line 90) and `record_tool_intent()`
  (`scripts/agent/tool_result_audit.py` line 42), classification by state reached through
  `classify_completion_audit_failure()` (line 82), the gate refusal in `scripts/mcp_servers/dedup_gate.py` (decision at
  line 270), the replay gate in `scripts/agent/workflow/workflow_engine.py` (lines 221-224 and 249), and the guard in
  `scripts/agent/tool_loop_guard.py` (line 330); the dispatch doc records the gate at
  `docs/22_mcp/mcp_03_01_dispatch-and-routing.md` line 60. `test_write_outcome.py` now asserts the underscore spelling
  and that the not-applied outcome stays retryable. The twenty-three procedure documents of this Plan's pass
  (`implementations/done/20261204-120758_*`, 23 code and docs rows plus six companion test rows covered by their
  code rows) cover every row of the frozen table, so this cycle generated no new document.
- Baselines re-measured 2026-12-07: the ten target test files are 502 passed, 0 failed (supersedes the recorded 440);
  module sizes `scripts/agent/tool_runner.py` 28224 B (headroom 4544, was 8203), `scripts/mcp_servers/dispatch.py`
  24113 B (headroom 8655, was 11410), `scripts/agent/workflow/tool_call_state_ops.py` 12540 B,
  `scripts/mcp_servers/dedup_gate.py` 14236 B, `scripts/agent/workflow/models.py` 3527 B. No target crosses the
  32768 B gate, so UNK-07 stays closed without a split.

Correction to the issue's claims:
- The spelling change touches the definition, one test assertion
  (`tests/shared/test_write_outcome.py` line 25; the earlier record said line 23, re-measured 2026-12-04), and the docs that quote the hyphenated value
  (`docs/22_mcp/mcp_04_05_git.md` lines 127 and 131, confirmed at HEAD 2026-12-04). Git protection tests read the value
  through the constant
  (`tests/mcp_servers/git/test_git_write_postconditions.py` lines 41 and 109), so a value-only rename does not
  change them; they are reference files, not modification targets.
- There is no `aborted` state in the persisted vocabulary, so the issue's "move to a terminal `aborted` state"
  is a schema decision, not a code choice, and it must follow `rules/persisted-schema-change.md`.

## Problem
Pre-dispatch intent commit and post-execution completion commit are not separated for all side-effecting
tools: the Agent records the call state before dispatch but records the audit event only after the result, so
an audit failure can occur after the side effect has landed and be reported as an ordinary failure. The
write-outcome vocabulary is not shared: `NO_AUTO_RETRY_OUTCOMES` is read by the in-process guard
(`scripts/agent/tool_loop_guard.py`) only, so the no-auto-retry rule is enforced at the guard decision
point but not at the replay-directive gate or the recovery service. (Superseded 2026-12-07: the rule is now read
through the constant by `scripts/agent/workflow/workflow_engine.py` (import line 19, decision at lines 221-224 and
249) and by `scripts/mcp_servers/dedup_gate.py` (import line 26, decision at line 270), so the enforcement point this
Plan named exists.) The Agent, the transport, the
dedup gate, and the workflow state store name the same logical call by three different vocabularies, and the
outcome that decides replay is not carried across them.

## Reason for Change
A side effect without a durable audit record, or a completion-audit failure reported as "not executed", can
lead to unsafe automatic retry of Git writes, file deletion, or API writes. This is the security-sensitive
behavior the audit store exists to protect. The vocabulary decision is also blocking for the emission plan,
which defers naming to this issue.

## Implementation Intent
- Standard flow: preparation and validation; policy check; approval; `tool_call_state=pending`; commit the
  audit intent and receive the Writer acknowledgment; `tool_call_state=dispatch_starting`; dispatch; reconcile
  the result; commit the audit completion; move `tool_call_state` to a terminal state; return the response.
  Preview execution creates neither an intent event nor a side-effecting `tool_call_state` row.
- Extend the existing `write_outcome` vocabulary rather than creating a parallel one; the spelling decision was
  taken once here on 2026-12-04 (UNK-01, closed: `confirmed_not_applied`) and is applied at the consumers that
  read through the constants; no outcome is added (UNK-02, closed), so extension is limited to the rename.
- Failure contract: intent commit failure prohibits dispatch, returns `audit_intent_persist_failed`, and is
  classified as the not-applied outcome; a Writer timeout before dispatch is the same case with a dispatch-gate
  timeout shorter than the tool timeout; completion failure is classified by the state reached — a response
  received means the server answered, so the failure is `applied_audit_failed`, and no response means
  `outcome_unknown`; a crash after dispatch before completion is identifiable by state, and reconciliation
  after a Writer outage never re-executes.
- The Agent intent is the authoritative dispatch gate. The MCP server's intent and completion records for the
  same operation carry the same operation id and are phases of one operation, not independent intents.
- Correlation uses the identifier that already exists: the logical call id, which is the `tool_call_state`
  primary key and the `call` field of the write-audit record. No new column, no new store, no cross-store
  transaction.

## Requirements
- `REQ-001`: `scripts/shared/write_outcome.py` is the single write-outcome authority. The spelling of the
  not-applied outcome was decided once on 2026-12-04 (UNK-01, closed): `confirmed_not_applied`, and every consumer
  reads the constant rather than a literal.
- `REQ-002`: The vocabulary gains the memo's outcomes only where an owner decision approves them; the decision of
  2026-12-04 (UNK-02, closed) approves none, so the vocabulary keeps its three members and the audit event
  vocabulary in the contract is read from this definition rather than from a copy.
- `REQ-003`: `NO_AUTO_RETRY_OUTCOMES` gains a consumer: the replay decision refuses automatic retry for every
  member, enforced at the replay-directive gate and the recovery service. Its membership is not extended: the
  decision of 2026-12-04 (UNK-02, closed) keeps it at `{outcome_unknown, applied_audit_failed}`.
- `REQ-004`: A side-effecting tool call is not dispatched until the intent event is committed and acknowledged
  by the Writer. Intent failure, including a timeout before dispatch, prohibits dispatch, returns
  `audit_intent_persist_failed`, and moves the state row to a terminal non-replayable state.
- `REQ-005`: Intent commit and completion commit are separated, and a completion-commit failure is classified by
  the state reached, not by exception type: `response_received` yields the applied-with-failed-audit outcome,
  any dispatch-stage state yields the unknown outcome.
- `REQ-006`: `tool_call_state` stays execution state and is correlated with audit events by the logical call id
  (the existing primary key and the audit `call` field) with `args_hash` as the integrity check. No new column,
  no store merge, no cross-store transaction.
- `REQ-007`: The two crash windows stay identifiable through the existing state vocabulary, and a replay of a
  never-dispatched row reuses the same operation id without producing a second intent.
- `REQ-008`: Preview execution creates neither an intent event nor a side-effecting `tool_call_state` row.
- `REQ-009`: Completion-audit failure reaches the Agent response through the single write-outcome field that the
  transport issue added (`491371c1b`); this Plan verifies the field and its attachment, it does not create it, and
  it does not add a second field.
- `REQ-010`: Existing File delete and GitHub intent-before-write behavior is preserved and not rewritten; the
  Agent gate is the dispatch gate, and the server-side phase records stay phases of the same operation.
- `REQ-011`: Tests cover each failure-contract case, each outcome's retry behavior, preview, and the two crash
  windows, including the cross-process crash-injection pair.
- `REQ-012`: Documentation records the intent and completion flow, the outcome vocabulary, the no-auto-retry
  rule, and the correlation key, and files Needs Confirmation items for the reconciliation details that are not
  yet decided.

## Implementation Target Files
**Freeze status**: Frozen (2026-12-04, `issue-to-plan` Step 8). `UNK-01`–`UNK-04` are closed by the owner
decisions recorded on 2026-12-04 (see the Unknowns table); all 29 rows are `Verified`, no path appears in both
`Implementation Target Files` and `Reference Files`, and every row is a file path. Stale citations were
re-measured at HEAD `dab39ffe8b2adf93ba039eaf952b56f08977d717` and the Evidence revision line re-recorded.
Adversarial re-verification 2026-12-07 at HEAD `9b1245a9c40d62ed2de2660eeca8e93c36d0f57f` confirmed every
behavioral claim; only citation drift was found, recorded in the Background block above. The line numbers in the
rows below are the values measured at the evidence revision; the current positions are listed there. No row's
Change Responsibility changes as a result.
Pre-freeze checks (`check_workitem_structure.py --file`, `check_plan_citations.py`,
`check_plan_target_overlaps.py`) pass; target-row order matches the step sequence. The seven paths shared with
Plan `auditsql003` are judged a sequencing dependency (see `Assumptions`), not a conflict, so this section is
validated.

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/shared/write_outcome.py` | Modify: rename the not-applied value to the decided spelling `confirmed_not_applied` (value and `WriteOutcome` literal) only; no new outcome, `NO_AUTO_RETRY_OUTCOMES` unchanged; keep `AUDIT_PHASES` and the field builder as the single contract | The vocabulary is the authority the Agent, the transport, the dedup gate, and the state store must share; the spelling and the membership are decided (UNK-01, UNK-02, closed 2026-12-04) | REQ-001, REQ-002, REQ-003; AC-1, AC-2, AC-4 | `WriteOutcome` lines 21-23 has three members; `NO_AUTO_RETRY_OUTCOMES` lines 33-35 has two and no `scripts/` consumer (superseded 2026-12-04: the consumer is `scripts/agent/tool_loop_guard.py`, see Reference Files and Background); `build_write_audit_fields()` line 40 has no `operation_id` | `tests/shared/test_write_outcome.py` | Verified |
| `tests/shared/test_write_outcome.py` | Modify: assert the resolved value, the extended membership, and that the not-applied outcome stays retryable | The test pins the literal value at line 25, so a spelling decision changes it | REQ-001, REQ-003; AC-1, AC-4 | Line 25 asserts `CONFIRMED_NOT_APPLIED == "confirmed-not-applied"`; line 34 pins the exact `NO_AUTO_RETRY_OUTCOMES` set | itself | Verified |
| `scripts/agent/workflow/models.py` | Comment only: record that a refused dispatch ends in the existing terminal state `failed`; `TOOL_CALL_STATES` is unchanged, no new member | `TOOL_CALL_STATES` has no `aborted` member; the state decision (UNK-03, closed 2026-12-04) reuses `failed` and adds no member | REQ-004, REQ-007; AC-3, AC-6 | `TOOL_CALL_STATES` lines 24-34 lists nine states and notes `reconciliation_required` is vocabulary-only until a writer exists | `tests/agent/workflow/test_workflow_status_vocabulary.py` | Verified |
| `scripts/db/schema_sql.py` | Verify only: the `tool_call_state.state` CHECK stays unchanged, because the state decision adds no member (`rules/persisted-schema-change.md` does not apply; decision UNK-03, closed 2026-12-04) | A CHECK change would be a persisted schema change, but the recorded decision adds no member, so no fingerprint or archive-and-recreate path is triggered | REQ-004, REQ-007; AC-3, AC-6 | Line 271 `CREATE TABLE IF NOT EXISTS tool_call_state`, the state CHECK at line 275; `docs/41_db/db_02_architecture_and_schema-schema-reference.md` line 46 records the fingerprint rule | `tests/deploy/test_init_db_schema_gate.py` | Verified |
| `scripts/agent/workflow/tool_call_state_ops.py` | Modify: the intent gate writes the state row before the intent event, refuses dispatch without a committed intent, records the refused-dispatch terminal state, keeps the two crash windows distinct, and never replays a row whose outcome is in the no-auto-retry set | The stale scan already separates never-dispatched from dispatched rows, but nothing connects the committed intent to the replay decision | REQ-004, REQ-006, REQ-007; AC-1, AC-5, AC-6 | `_STALE_REPLAYABLE_STATES` line 141, `_STALE_OUTCOME_UNKNOWN_STATES` line 142, `classify_stale_pending()` lines 182-241, `reconstruct_replay_directives()` lines 244-265 | `tests/agent/workflow/test_workflow_state_store.py` | Verified |
| `scripts/agent/tool_runner.py` | Modify: insert the intent commit between `pending` and `dispatch_starting`, await the Writer acknowledgment, map an intent failure to `audit_intent_persist_failed` with the not-applied outcome, and keep the preview path free of any intent or state row | The runner is the single writer of the agent-side state row and the only place that can refuse dispatch before the side effect | REQ-004, REQ-005, REQ-008, REQ-010; AC-1, AC-3, AC-7 | `_record_pending_state()` lines 157-203 (fail closed through `IntentRecordUnavailableError` for side-effecting tools), called at line 101, preview returns at line 173 (re-measured 2026-12-04) | `tests/agent/test_tool_runner.py` | Verified |
| `scripts/agent/tool_result_audit.py` | Modify: emit the intent event for the call, emit the completion event after the result, and classify a completion-commit failure by the state reached | The bridge is where the audit record is written today and it already carries the logical call id | REQ-005, REQ-006, REQ-010; AC-4, AC-5, AC-6 | `record_tool_exec()` lines 24-46 passes `idempotency_key=call_id` and `dedup_state`; `record_transport_failure()` lines 49-62 | `tests/agent/test_dedup_audit_correlation.py` | Verified |
| `scripts/agent/mcp_call_recovery.py` | Modify: consume the no-auto-retry set in the recovery decision, and reuse the operation id so a recovery after a Writer outage does not create a second intent for one operation | Recovery reads the shared mapping table today and never executes a handler, but it has no outcome-based rule | REQ-003, REQ-007; AC-4, AC-6 | Module docstring: "recovery of a side effect must not repeat it"; `_LEDGER_STATES` line 34; `_resolved_target` handling in the state ops | `tests/agent/test_mcp_call_recovery.py` | Verified |
| `scripts/agent/workflow/workflow_engine.py` | Modify: the replay-directive gate must skip a row whose write outcome is in the no-auto-retry set, so `retry_class` alone cannot authorize a replay | The gate builds directives from `interrupted` retryable rows only; the outcome rule has no enforcement point today | REQ-003, REQ-007; AC-4, AC-6 | `build_turn_control_message()` lines 183-229, `_build_replay_directives()` lines 231-241, unreplayable condition at line 223 | `tests/agent/workflow/test_workflow_engine.py` | Verified |
| `scripts/shared/mcp_call_state_contract.py` | Verify only: no outcome mapping is added, because the write outcome is recorded only in the audit event (UNK-04, closed 2026-12-04); confirm the mapping still covers ledger statuses only | The contract is the one shared closed vocabulary read by the ledger, the control API, and the recovery service; the recorded decision leaves the write outcomes out of it | REQ-003, REQ-006; AC-4, AC-5 | `agent_state_for()` lines 57-70 is the only mapping; `RESULT_CLASSES` line 18 and `RECONCILE_OUTCOMES` line 26 have no write-outcome entry | `tests/shared/test_mcp_call_state_contract.py` | Verified |
| `scripts/mcp_servers/dedup_gate.py` | Modify: refuse dispatch for a call whose outcome is in the no-auto-retry set and route it to reconciliation instead of replay after a Writer outage | The gate already refuses terminal and uncertain outcomes, but its decision is shape-based, not outcome-based | REQ-003, REQ-007; AC-4, AC-6 | `dedup_unreplayable` docstring lines 42-43, `outcome_unknown` handling lines 262-290 | `tests/mcp_servers/test_mcp_dispatch.py` | Verified |
| `scripts/mcp_servers/dispatch.py` | Verify: the dispatcher already attaches `write_outcome` through the field that the transport issue added (`scripts/mcp_servers/models.py` line 85, set at `scripts/mcp_servers/dispatch.py` lines 257, 476, 562; commit `491371c1b`); the remaining change is to verify the attachment and any gap the tests find | The dispatcher is the only place that knows the outcome of a call at the transport boundary, and the stale claim that the field does not exist is corrected here: the transport issue landed, so this row no longer waits for it | REQ-009; AC-4 | `dedup_gate` outcome is read through `GateDecision.outcome()` line 69; the stale claim that `CallToolResponse` in `scripts/mcp_servers/models.py` has no write-outcome field is corrected: the field is at line 85 and the dispatcher attaches it at lines 257, 476, 562 | `tests/mcp_servers/test_mcp_dispatch.py` | Verified |
| `tests/agent/test_tool_runner.py` | Modify: fault-injecting fake audit client — no transport call when the intent fails, `applied_audit_failed` when completion fails after `response_received`, zero client calls for a preview | The runner's failure contract is only observable through its tests | REQ-004, REQ-005, REQ-008, REQ-011; AC-1, AC-4, AC-7 | `tests/agent/test_tool_runner.py` exists and passes today (21 audit assertions recorded in the emission plan) | itself | Verified |
| `tests/agent/workflow/test_workflow_state_store.py` | Modify: assert the refused-dispatch terminal state and the two crash windows, and that a no-auto-retry outcome produces no replay directive | The state store is where the crash windows are recorded | REQ-004, REQ-007, REQ-011; AC-3, AC-6 | `tests/agent/workflow/test_workflow_state_store.py` exists; `classify_stale_pending()` is its only writer of `interrupted` | itself | Verified |
| `tests/agent/test_mcp_call_recovery.py` | Modify: assert recovery reuses the operation id and refuses replay for a no-auto-retry outcome | Recovery is the reconciliation path after a Writer outage | REQ-003, REQ-007, REQ-011; AC-6 | `tests/agent/test_mcp_call_recovery.py` exists | itself | Verified |
| `tests/agent/test_tool_preparation.py` | Modify: assert that a prepared preview call produces no intent event and no side-effecting state row | The preview guarantee is a behavior the plan must prove, not assume | REQ-008, REQ-011; AC-7 | `scripts/agent/tool_preparation.py` sets `execution_mode` at line 189 (`new_execution_context()`, line 172); the `execution_mode == "preview"` guard is at `scripts/agent/tool_runner.py` line 172; the test exists and passes today | itself | Verified |
| `tests/mcp_servers/test_mcp_dispatch.py` | Modify: assert outcome propagation through the dispatcher and the refusal after a Writer outage | The dispatcher boundary test covers all ten servers | REQ-003, REQ-009, REQ-011; AC-4, AC-6 | `tests/mcp_servers/test_mcp_dispatch.py` exists and passes today | itself | Verified |
| `tests/shared/test_mcp_call_state_contract.py` | Modify: assert the mapping totality for the extended outcome vocabulary | The mapping is asserted by totality tests today and a new value must be covered | REQ-003, REQ-006, REQ-011; AC-5 | `agent_state_for()` raises `ValueError` on an unknown status; the test exists and passes today | itself | Verified |
| `tests/agent/test_dedup_audit_correlation.py` | Modify: assert the join by the logical call id, `args_hash`, and the audit `call` field for an intent and a completion event of one operation | This is the correlation the acceptance criterion names, and it has no intent-side assertion today | REQ-006, REQ-011; AC-5 | `tests/agent/test_dedup_audit_correlation.py` exists (11 audit assertions) and passes today | itself | Verified |
| `tests/integration/test_call_state_crash_injection_across_processes.py` | Modify: add the two crash points — after the intent commit and before dispatch, and after dispatch and before completion — as cross-process cases | The crash windows must be identifiable from persisted state, not from in-process memory | REQ-007, REQ-011; AC-6 | The file exists and covers the call-state crash matrix across processes; the integration marker excludes it from the default run | itself | Verified |
| `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | Modify: record the intent and completion phases as one operation, the outcome vocabulary, and the no-auto-retry rule | The doc owns the audit record shape and the per-consumer failure policies, and the plan changes what it states | REQ-001, REQ-005, REQ-012; AC-8 | `docs/00_index.md` MCP server spec row maps the audit doc; lines 22-28 name the three layers and line 60 records a per-server decision | `tests/docs/test_db_ownership_boundaries.py` | Verified |
| `docs/22_mcp/mcp_03_01_dispatch-and-routing.md` | Modify: record that dispatch is gated on a committed intent and that the outcome is attached at the transport boundary | The dispatch doc owns the routing order this plan changes | REQ-004, REQ-009, REQ-012; AC-1, AC-4 | `docs/00_index.md` MCP server implementation task-scope row names this doc | `tests/docs/test_db_ownership_boundaries.py` | Verified |
| `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` | Modify: record the correlation key for the intent and completion records | The doc owns cross-layer correlation and the reading procedure | REQ-006, REQ-012; AC-5 | Lines 17-36 describe correlation through the agent-side audit log and name the identifiers | `tests/docs/test_db_ownership_boundaries.py` | Verified |
| `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` | Modify: record that the preserved File intent-before-`unlink()` behavior is the reference implementation, with the corrected line numbers | The doc states the File behavior as current, and the issue's cited lines no longer match | REQ-010, REQ-012; AC-8 | `docs/00_index.md` MCP server spec row maps the per-server docs | `tests/docs/test_db_ownership_boundaries.py` | Verified |
| `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md` | Modify: restate the no-auto-retry rule for `outcome_unknown` against the extended set | Line 78 states the rule today for two values only | REQ-003, REQ-012; AC-4, AC-8 | `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md` line 78 | `tests/docs/test_db_ownership_boundaries.py` | Verified |
| `docs/22_mcp/mcp_04_05_git.md` | Modify: replace the quoted hyphenated outcome value with the decided spelling, or record the decision if the value is not renamed | Lines 127 and 131 quote `confirmed-not-applied` (re-measured 2026-12-04, matching the Background correction); a vocabulary decision changes what a doc may quote | REQ-001, REQ-012; AC-1, AC-8 | Lines 127 and 131 of the doc name the value and the `WriteOutcomeError` path | `tests/docs/test_db_ownership_boundaries.py` | Verified |
| `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | Modify: record that `tool_call_state` is execution state correlated with audit events by the logical call id, not audit evidence | The doc owns the two-store contract and the column contract | REQ-006, REQ-012; AC-5, AC-8 | Lines 25-35 name the two stores and their owners; the store is never opened by the agent | `tests/docs/test_db_ownership_boundaries.py` | Verified |
| `docs/41_db/db_02_architecture_and_schema-schema-reference.md` | Verify only: the `tool_call_state.state` CHECK vocabulary is unchanged, because the state decision adds no member (UNK-03, closed 2026-12-04) | The schema reference is the doc the fingerprint rule is read from, and the recorded decision leaves its vocabulary unchanged | REQ-004, REQ-007, REQ-012; AC-3, AC-6 | Line 46 records the CHECK pattern for `tool_call_state.state` and the fingerprint refusal | `tests/docs/test_db_ownership_boundaries.py` | Verified |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify: file the Needs Confirmation items for the reconciliation details that remain undecided | The governance doc is the inventory of unconfirmed claims and the docs gate reads it | REQ-012; AC-8 | `docs/00_index.md` MCP known-issues row maps the governance doc; `NC-004` is open there for the audit query interface at line 270 (re-measured 2026-12-07, was line 406). `SHARED-009` no longer exists in the ledger: `SHARED-003`–`SHARED-006` are the only `SHARED-*` entries, so the recorded claim that `SHARED-009` (Part 1, line 294) states the Writer and `audit.sqlite` are not implemented is stale — the Writer is implemented (see Background, re-verified 2026-12-07) | `tests/docs/test_db_ownership_boundaries.py` | Verified |

Rules (see `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan
Freeze) for the full validation procedure):
- One row per file. A directory, glob pattern (`*`, `**`), component/module name, file
  group, or a vague phrase (e.g. "related files", "as necessary", "etc.") MUST NOT
  appear as a row — list each file individually by its exact repository-relative path.
- Record a test, configuration, schema, migration, deployment, or documentation file as
  its own row when it requires modification — do not fold it into the row for the
  source file it accompanies.
- `Validation Status` is `Verified` or `Needs confirmation` per row; every row must be
  `Verified` before this section may be marked `Frozen`.
- Write every `File Path` cell, every `tests/...py` path in `Related Tests`, and every path in
  `Implementation steps` in backticks: `tools/close_procedures_batch.py` and the companion check read
  only backticked paths. `uv run python tools/backtick_plan_related_tests.py plans/{filename}.md`
  normalizes a Plan, and `tools/check_workitem_structure.py` reports a plain path
  (`plain-path-citation`).
- Order rows by implementation sequence: row N is the Nth implementation unit, and
  `plan-to-implementation-procedure` derives each procedure's `seq` from this 1-indexed
  position, so the rows of a `Frozen` table MUST NOT be reordered. Canonical
  implementation order lives in this table.

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/tool_audit.py` | The approval event is not an intent event, and the mandatory-versus-best-effort rule decides whether a pre-dispatch record can be skipped | REQ-004, REQ-008; `_MANDATORY_AUDIT_OP_TYPES` line 54, `AuditUnavailableError` raised at lines 226 and 236, `audit_approval()` at line 298 (re-measured 2026-12-07; the recorded lines 249, 254 and 261 no longer match) |
| `scripts/agent/tool_preparation.py` | Preview detection is the guard for the preview guarantee; no change is needed because `record_tool_exec` and the state row are already skipped for preview | REQ-008; `execution_mode` set at line 189, `resolve_execution_mode()` called at line 287 |
| `scripts/mcp_servers/execution_context.py` | The resolved execution mode decides whether an intent is created; `_HEADER_MODES` line 26 and `resolve_execution_mode()` at lines 54 and 100 (re-measured 2026-12-07; the recorded line 63 is `configure_tool_preview_capabilities()`) | REQ-008 |
| `scripts/mcp_servers/models.py` | `CallToolResponse` shows the write-outcome field this plan reuses and does not add (line 85, re-measured 2026-12-04; the earlier claim that the field does not exist is corrected) | REQ-009; added by the transport issue (`491371c1b`) |
| `scripts/shared/transport_dto.py` | `ToolCallResult` carries `dedup_state` and `error_type` into the audit bridge; the outcome field was added by the transport issue (`491371c1b`) | REQ-009 |
| `scripts/mcp_servers/file/delete_service.py` | The reference intent-before-destructive-call behavior, reported as `applied_audit_failed` when completion cannot be written | REQ-010; docstring lines 161-164, the intent append at lines 176-177 (`phase="intent"`, `fail_closed=True`) (re-measured 2026-12-07; the recorded lines 162-165 and 176 no longer match) |
| `scripts/mcp_servers/github/github_service_security.py` | The reference intent-before-API-call behavior, fail closed | REQ-010; `_write_intent_audit()` line 242, `applied_audit_failed` stated at line 253 (re-measured 2026-12-07; the recorded lines 225 and 249 no longer match) |
| `scripts/mcp_servers/git/write_protection_pipeline.py` | The consumer of `CONFIRMED_NOT_APPLIED` and `OUTCOME_UNKNOWN`; reads through the constants, so the spelling decision does not change its code | REQ-001; lines 233 (`OUTCOME_UNKNOWN`) and 258 (`CONFIRMED_NOT_APPLIED`), import at line 21 (re-measured 2026-12-07; the recorded lines 231 and 256 no longer match) |
| `tests/mcp_servers/file/test_delete_service.py` | The behavior that must not regress | REQ-010 |
| `tests/mcp_servers/git/test_git_write_postconditions.py` | Reads the outcome through the constant at lines 41 and 109; a value-only rename does not change it | REQ-001, REQ-010 |
| `tests/mcp_servers/cicd/test_cicd_models.py` | Asserts `OUTCOME_UNKNOWN in DISPATCH_STATES` at line 383 as a shared-vocabulary check | REQ-001 |
| `scripts/shared/tool_metadata.py` | `retry_policy_is_retryable()` line 49 is the declared-policy basis for `retry_class`, which is what the replay gate reads today | REQ-003, REQ-007 |
| `scripts/agent/tool_loop_guard.py` | The existing `scripts/` consumer of `NO_AUTO_RETRY_OUTCOMES` (import line 26, `record_no_auto_retry()` line 330, decision check line 483); membership extension propagates to it through the constant without a code change, so its behavior must not regress | REQ-003; added by adversarial re-verification 2026-12-04 |
| `scripts/agent/tool_call_identity.py` | `_classify_retry_class()` lines 32-38 and the logical call id are the existing correlation basis | REQ-006, REQ-007 |
| `scripts/agent/workflow/state_store.py` | The caller that owns the guarded update used by the turn-entry scan | REQ-007 |
| `.importlinter` | No new package is created, so the existing contracts must stay satisfied; `agent` may import the audit package and `mcp_servers` cannot import an Agent-side client | REQ-004; 10 contracts, 0 broken, measured 2026-12-04 |
| `rules/persisted-schema-change.md` | Does not apply: the state decision of 2026-12-04 (UNK-03, closed) adds no CHECK member | REQ-004, REQ-007 |
| `skills/DESIGN.md` | Shared Vocabulary single-authority rule; the import-layer contract statement | REQ-001, REQ-003 |

## Acceptance Criteria
- `AC-1`: No side-effecting tool is dispatched without a committed audit intent acknowledged by the Writer
  (REQ-001, REQ-004).
- `AC-2`: The outcome vocabulary has exactly one definition, and every consumer reads it through the constants
  (REQ-001, REQ-002).
- `AC-3`: A refused dispatch leaves a terminal non-replayable state, never a replayable `pending` (REQ-004, REQ-007).
- `AC-4`: `applied_audit_failed`, `partially_applied`, `outcome_unknown`, and every approved addition is never
  retried automatically, and the rule has a consumer (REQ-003, REQ-009).
- `AC-5`: `tool_call_state` and audit events are joinable by the logical call id with `args_hash` as the
  integrity check, with no new column and no store merge (REQ-005, REQ-006).
- `AC-6`: A crash after the intent commit and before dispatch, and a crash after dispatch and before completion,
  are each identifiable from persisted state (REQ-006, REQ-007).
- `AC-7`: Preview execution creates no intent event and no side-effecting `tool_call_state` row (REQ-008).
- `AC-8`: The documentation states the flow, the vocabulary, the no-auto-retry rule, and the correlation key,
  and the undecided reconciliation details are filed as Needs Confirmation items (REQ-012).
- `AC-9`: File delete and GitHub behavior and their tests are unchanged (REQ-010).

## Tests
- Failure-contract tests in `tests/agent/test_tool_runner.py` with a fault-injecting fake audit client: intent
  failure asserts no transport call is made; a timeout before dispatch is the same case; completion failure after
  `response_received` yields `applied_audit_failed`; completion failure without a response yields `outcome_unknown`
  (REQ-004, REQ-005, REQ-011).
- Retry-behavior tests per outcome in `tests/shared/test_write_outcome.py` and `tests/agent/test_mcp_call_recovery.py`:
  every member of the no-auto-retry set produces no replay directive (REQ-003, REQ-011).
- Crash-window tests in `tests/agent/workflow/test_workflow_state_store.py` and
  `tests/integration/test_call_state_crash_injection_across_processes.py` for the two windows (REQ-007, REQ-011).
- Preview test in `tests/agent/test_tool_preparation.py`: zero client calls and no state row (REQ-008, REQ-011).
- Transport propagation test in `tests/mcp_servers/test_mcp_dispatch.py` and mapping totality test in
  `tests/shared/test_mcp_call_state_contract.py` (REQ-009, REQ-011).
- Correlation test in `tests/agent/test_dedup_audit_correlation.py` for one operation's intent and completion
  records (REQ-006, REQ-011).
- Full validation per `rules/toolchain.md`; run the dedup, workflow, and transport test directories. The current
  baseline for the directories this plan touches is green: 800 passed, 0 failed, measured 2026-12-03 on the target
  test files. Re-measured 2026-12-04: the ten target test files alone are 440 passed, 0 failed; the recorded 800
  covers the broader directory scope. diff-cover has no covered diff lines yet because this cycle produced no code
  change; the threshold is 90%.

## Documentation Impact
- Yes. `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` is the audit-doc target chosen by the MCP server spec
  row (`22_mcp/mcp_00_document-guide.md` + `22_mcp/mcp_01_system_overview.md`); the dispatch doc is chosen by the
  MCP server implementation task-scope row; the tracing doc and the per-server docs are reached through the same
  MCP spec mapping; the two DB docs are chosen by the DB layer spec row (`41_db/db_01_architecture_and_schema-overview-and-config.md`
  + `41_db/db_04_api_and_operations-module-boundaries-and-helper.md`); the governance entry is chosen by the MCP
  known-issues row (`00_governance/governance_03_issue-and-uncertainty-management.md`, Part 1, Area: MCP). Requirements
  REQ-001, REQ-002, REQ-003, REQ-005, REQ-006, REQ-012 drive them. No new doc file is created.

## Assumptions
- Step 8b overlap judgment (2026-12-04): the seven paths shared with Plan `auditsql003`
  (`docs/00_governance/governance_03_issue-and-uncertainty-management.md`,
  `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`, `scripts/agent/tool_result_audit.py`,
  `scripts/mcp_servers/dispatch.py`, `tests/agent/test_dedup_audit_correlation.py`,
  `tests/agent/test_tool_runner.py`, `tests/mcp_servers/test_mcp_dispatch.py`) are a sequencing dependency, not a
  conflict: this Plan decides the intent-before-dispatch gate and the vocabulary, and Plan `auditsql003` applies
  the decided vocabulary at the emission sites and moves the assertions that name a field as a unit. The designs
  assign different responsibilities to the same files, so no row contradicts the other Plan. Recorded as the
  `Depends on` bullet in `Scope`.
- The intent event is committed through the single client entry point defined by the contract plan; this Plan does
  not define a second record path or a second failure behavior.
- The logical call id already stored as `tool_call_state.idempotency_key` is the operation id, so the join needs no
  new column and no schema change; `rules/persisted-schema-change.md` does not apply, because the state decision
  recorded on 2026-12-04 (UNK-03, closed) adds no CHECK member.
- The spelling decision is recorded on this Plan entry (UNK-01, closed 2026-12-04): the underscore spelling
  `confirmed_not_applied` everywhere; the target rows that depended on it are `Verified` and the rename is applied
  by this Plan's own procedure at the code, test, and doc sites named in the Unknowns row.
- Values outside `scripts/` are not assumed; the consumer inventory is complete for `scripts/` and `tests/`.
- The persisted databases hold no value equal to the hyphenated outcome today: `tool_call_state.state` accepts only
  its CHECK vocabulary and the dedup ledger stores acquisition states, so a value-only rename needs no data migration.
  `workflow.sqlite` is not held by any process at the time of inspection.
- The gate tests pass (38 as recorded 2026-12-03; re-measured 2026-12-04 at HEAD as `tests/tools/` 3220 passed, 0 failed, which supersedes the earlier re-measurement of 3183 and the recorded 38 that cannot be reproduced as a standalone figure); the module-size gate is 32768 B after commit `8488752c6` (2026-12-03);
  `scripts/agent/tool_runner.py` has 8203 B of headroom (file 24565 B, re-measured 2026-12-04),
  which is the tightest target.
- ADR-018 is `Accepted` (maintainer approval recorded 2026-12-03), so the process-boundary facts this Plan
  relies on are fixed: one write owner, no client store path key, kernel-supplied caller identity, and a typed
  refusal for an audit-required request that cannot be committed, with no automatic retry. What stays open here
  is only the outcome vocabulary, the state vocabulary, and the storage mapping. `SHARED-009` records that the
  Writer and `audit.sqlite` are not implemented, so intent acknowledgment has no runtime counterpart yet and its
  assertions run against a stand-in client.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Closed 2026-12-04. The spelling of the not-applied outcome, `confirmed-not-applied` in the definition and `confirmed_not_applied` in the memo, and whether to rename it. This issue owns the decision | Decision recorded on this Plan entry per `rules/coding.md` Explicit sign-off gates: underscore spelling `confirmed_not_applied`, everywhere. Sites that change when the rename is executed: the definition in `scripts/shared/write_outcome.py` (value and `WriteOutcome` literal), the pinned assertion in `tests/shared/test_write_outcome.py` line 25, the quote in `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` line 118, and the quotes in `docs/22_mcp/mcp_04_05_git.md` lines 127 and 131 | Closed by the owner decision of 2026-12-04 (decider: repository owner; reference: session statement of 2026-12-04); the rename itself stays with this Plan's own procedure | False |
| UNK-02 | Closed 2026-12-04. Which of `rejected`, `denied`, `partially_applied`, `applied_postcondition_failed`, and `termination_unconfirmed` become write outcomes, and which join the no-auto-retry set. Only three outcomes exist today; `denied` exists only as the audit error type `_ERROR_TYPE_DENIED`, and `rejected` exists only as a per-server audit outcome value | Decision recorded on this Plan entry per `rules/coding.md` Explicit sign-off gates: no new write outcome is approved; all five labels are out, `applied_postcondition_failed` included | Closed by the owner decision of 2026-12-04 (decider: repository owner; reference: session statement of 2026-12-04); `NO_AUTO_RETRY_OUTCOMES` stays `{outcome_unknown, applied_audit_failed}` | False |
| UNK-03 | Closed 2026-12-04. Whether a refused dispatch uses an existing terminal state (`failed` or `reconciliation_required`) or adds `aborted`, which changes the `tool_call_state.state` CHECK on a persisted database | Decision recorded on this Plan entry per `rules/coding.md` Explicit sign-off gates: `aborted` is not added and no persisted CHECK member is added, so `rules/persisted-schema-change.md` does not apply; a refused dispatch reuses the existing terminal state `failed` | Closed by the owner decision of 2026-12-04 (decider: repository owner; reference: session statement of 2026-12-04; evidence: `scripts/agent/tool_runner.py` line 121, replay directives only from `interrupted` rows in `scripts/agent/workflow/workflow_engine.py` lines 193 and 223, `reconciliation_required` vocabulary-only) | False |
| UNK-04 | Closed 2026-12-04. How `applied_audit_failed` and the not-applied outcome are stored in `tool_call_state`, which has no state for them, and whether the outcome is recorded as state, as a separate value, or only in the audit event | Decision recorded on this Plan entry per `rules/coding.md` Explicit sign-off gates: the write outcome is recorded only in the audit event; `tool_call_state` gets no state and no field for it | Closed by the owner decision of 2026-12-04 (decider: repository owner; reference: session statement of 2026-12-04); no outcome-to-state mapping is added | False |
| UNK-05 | Whether the recovery path skips the intent commit when an intent is already acknowledged for the `operation_id` or emits a distinct `replay` event. A replay of a never-dispatched row would otherwise create a second intent for one operation | The issue names this as a plan-time decision and the event vocabulary has no `replay` name; the plan decision recorded here is to reuse the same `operation_id` and skip the commit when an acknowledged intent exists, but the event name is owned by the contract plan | Plan decision, then contract-owner confirmation for the event name; the test that asserts one-intent-per-operation is the evidence | False |
| UNK-06 | The reconciliation details for a Writer outage: what counts as evidence that a write landed when the Writer is unavailable and how a human reconciles it | No Writer exists, and the control contract has `not_reconcilable` and `reconciler_failed` codes without an audit-side rule | Needs Confirmation items filed in the governance doc per REQ-012 | False |
| UNK-07 | Whether `scripts/agent/tool_runner.py` stays inside the module-size gate after the intent gate is added | 8781 B of headroom measured 2026-12-03 against the 32768 B gate (raised from 24576 B by commit `8488752c6`); re-measured 2026-12-04: file 24565 B, 8203 B headroom; the post-change size is unknown | Run `uv run python tools/check_module_size.py` after the change; a split decision is a scope decision | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/shared/write_outcome.py` | Modify | Medium (9 direct importers across `shared`, `agent`-adjacent, and four server packages; 26 within three hops; the contract plan reads the vocabulary through this definition) | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/shared/test_write_outcome.py` | Modify | Low (pins the vocabulary literal and the exact no-auto-retry set) | 2 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/workflow/models.py` | Modify | Medium (the state vocabulary is read by the state ops, the engine, and the audit path; 19 modules within three hops) | 5 | High (95% single author) | not applicable (rsynced) |
| `scripts/db/schema_sql.py` | Verify | Medium (DDL authority read by the schema fingerprint gate and the schema-reference doc; the state decision of 2026-12-04 adds no CHECK member, so no change is expected) | 14 | High (96% single author) | not applicable (rsynced) |
| `scripts/agent/workflow/tool_call_state_ops.py` | Modify | Medium (3 direct importers: the state store, the engine, and the recovery service; 19 within three hops) | 9 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/tool_runner.py` | Modify | Medium (one direct importer, the turn runner, 8 within three hops; the single writer of the agent-side state row; 8203 B headroom, file 24565 B, re-measured 2026-12-04, see UNK-07) | 13 | High (94% single author) | not applicable (rsynced) |
| `scripts/agent/tool_result_audit.py` | Modify | Low (leaf, one importer: `scripts/agent/tool_runner.py`; shared row with the emission plan, executed after it) | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/mcp_call_recovery.py` | Modify | Low (one direct importer, the orchestrator; 9 within three hops) | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/workflow/workflow_engine.py` | Modify | Medium (the turn-entry gate; reached through the package `__init__` and the workflow adapter) | 9 | High (97% single author) | not applicable (rsynced) |
| `scripts/shared/mcp_call_state_contract.py` | Modify | High (9 direct importers across `shared`, `agent`, and `mcp_servers`, including the control API and every server that reads the mapping; 147 within three hops) | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/dedup_gate.py` | Modify | Low through the dispatcher (one direct importer, `scripts/mcp_servers/dispatch.py`; the gate decision is visible to all ten servers) | 2 | High (100% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/dispatch.py` | Modify | Medium (12 direct importers, the ten server entry files plus `server.py` and `web_search.formatters`; 28 within three hops; 11410 B headroom, file 21358 B, re-measured 2026-12-04; the recorded 4738 B predates the 32768 B gate raise) | 8 | High (95% single author) | not applicable (rsynced) |
| `tests/agent/test_tool_runner.py` | Modify | Medium (the runner failure contract; shared row with the emission plan) | 17 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/workflow/test_workflow_state_store.py` | Modify | Low (state-store assertions for the turn-entry scan) | 13 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_mcp_call_recovery.py` | Modify | Low (recovery decision assertions) | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_tool_preparation.py` | Modify | Low (preview guarantee assertion) | 8 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/test_mcp_dispatch.py` | Modify | Medium (boundary assertions for all ten servers; shared row with the emission plan) | 11 | High (100% single author) | not applicable (rsynced) |
| `tests/shared/test_mcp_call_state_contract.py` | Modify | Medium (mapping totality across three layers) | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_dedup_audit_correlation.py` | Modify | Low (11 audit assertions; shared row with the emission plan) | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/integration/test_call_state_crash_injection_across_processes.py` | Modify | Low (cross-process case, excluded from the default run) | 3 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | Modify | Medium (the audit doc other MCP docs point to instead of restating; shared row with the emission plan) | 6 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_03_01_dispatch-and-routing.md` | Modify | Low (one doc, read by the docs gates) | 9 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` | Modify | Low (the operational correlation reference) | 5 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` | Modify | Low (one doc) | 3 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md` | Modify | Low (one doc, line 78 restated) | 6 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_04_05_git.md` | Modify | Low (one doc, lines 127 and 131 quote the value under decision; re-measured 2026-12-04, was 125 and 129) | 4 | High (100% single author) | not applicable (rsynced) |
| `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | Modify | Medium (owns the two-store contract the plan must not blur) | 4 | High (100% single author) | not applicable (rsynced) |
| `docs/41_db/db_02_architecture_and_schema-schema-reference.md` | Modify | Medium (the schema reference the fingerprint rule is read from) | 11 | High (100% single author) | not applicable (rsynced) |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify | Medium (read by the docs consistency gate for stale claims and NC markers; shared row with the emission plan) | 40 | High (100% single author) | not applicable (rsynced) |

## Design
Path B classification. The change crosses `agent`, `mcp_servers`, and `shared`, applies a persisted
vocabulary value decided on 2026-12-04 (UNK-01, closed; UNK-03, closed: no CHECK-constraint member is added), and
moves an enforcement point from one layer to another, so Path A is not applicable. The four Path B analyses were
completed before this section.

Architecture:
- One authority per vocabulary. `scripts/shared/write_outcome.py` owns the outcome values; the audit event
  contract reads them as an opaque closed enum rather than copying them, so the decided spelling changes one
  definition. `scripts/shared/mcp_call_state_contract.py` owns the state mapping, and the decision of 2026-12-04
  (UNK-04, closed) adds no write-outcome entry to it, so the mapping stays ledger statuses only. The two must not
  both decide the same value.
- The intent gate is a dispatch precondition, not a logging step: the call is refused when the intent cannot be
  committed, so the failure path returns a typed error and a classified outcome, and the state row is left at a
  terminal non-replayable state, which the decision of 2026-12-04 (UNK-03, closed) fixes as the existing `failed`
  state.
- The completion failure is classified by the state reached, not by exception type, per the issue's defect note:
  `response_received` means the server answered, so a completion failure is `applied_audit_failed`; any
  dispatch-stage state means `outcome_unknown`.
- Correlation reuses the identifier that exists. `_logical_call_id` is the `tool_call_state` primary key and the
  audit record's `call` field, so a join needs no new column. `args_hash` is stored in both places as the
  integrity check. The two stores are not merged and no cross-store transaction is introduced.
- The Agent intent is the authoritative gate. The File and GitHub intent records stay where they are; they are
  phase records of the same `operation_id`, not competing intents. This is the issue's first plan decision and it
  is recorded here because both "preserve existing behavior" and "stop and report if it conflicts" are triggered.
- The replay rule: a row that never dispatched may be replayed, so the recovery path must reuse the same
  `operation_id` and skip the intent commit when one is already acknowledged, or emit a distinct `replay` event.
  The plan decision is reuse-and-skip; the event name is owned by the contract plan (UNK-05).

Import-layer analysis (`import-linter`, 10 contracts, 0 broken, measured 2026-12-04):
- `shared-is-leaf`: `shared` may not import `agent`, `mcp_servers`, `rag`, or `db`. `scripts/shared/write_outcome.py`
  imports only the standard library, so extending the vocabulary keeps it a leaf.
- `mcp_servers-no-agent`: the MCP side cannot import an Agent-side module, so the outcome must reach the transport
  through `shared`, not through the Agent path.
- `db-only-uses-shared`, `agent-no-mdq`, `mdq-no-rag`, `rag_pipeline-no-mdq`, `eventbus-is-isolated`,
  `rag-no-agent-or-mcp_servers` are unaffected; no new package or cross-layer import is introduced.

Dependency graph (AST-based importer scan, since `pydeps` is importable but its graph module is not and `grimp`
cannot resolve the `scripts/` layout as an installed package; reports in `/tmp/opencode/scans/cycle4/`):
- `scripts/shared/write_outcome.py`: 9 direct importers — `cicd_models`, `cicd_service_github_actions`,
  `file.delete_server`, `file.delete_service`, `git.git_service`, `git.write_protection_pipeline`,
  `github.exception_handlers`, `github.github_server`, `github.github_service_security`; 26 within three hops.
- `scripts/shared/mcp_call_state_contract.py`: 9 direct importers, 147 within three hops.
- `scripts/mcp_servers/dispatch.py`: 12 direct importers (the ten entry files plus `server.py`), 28 within three hops.
- `scripts/mcp_servers/execution_context.py`: 13 direct importers, 29 within three hops.
- `scripts/agent/workflow/tool_call_state_ops.py`: 3 direct importers, 19 within three hops.
- `scripts/agent/tool_runner.py`: 1 direct importer, 8 within three hops. `scripts/agent/tool_result_audit.py`: 1.
  `scripts/agent/mcp_call_recovery.py`: 1. `scripts/mcp_servers/dedup_gate.py`: 1. `scripts/agent/workflow/models.py`:
  read through the package `__init__`, 19 within three hops.
- Concrete change list: 12 production modules in `scripts/`, 8 test files, 9 documentation files.

Historical analysis: `tools/fill_affected_areas.py` values are in the Affected areas table (30-day window, measured
2026-12-03). The highest-churn target is `docs/00_governance/governance_03_issue-and-uncertainty-management.md` (40
commits); then `tests/agent/test_tool_runner.py` (17), `scripts/db/schema_sql.py` (14), `scripts/agent/tool_runner.py`
and `tests/agent/workflow/test_workflow_state_store.py` (13 each), `scripts/mcp_servers/dispatch.py` (8).
`scripts/shared/write_outcome.py` is 2. Bus factor is High (single author above 90%) for every target.

Operational state (inspected 2026-12-03): `fuser /opt/llm/db/workflow.sqlite` returns nothing, so no process holds
the workflow store; `ss -ltnp` shows one application listener, PID 249066 (`mcp_shell.bin`) on `127.0.0.1:8006`, which
holds `/opt/llm/db/mcp_dedup.sqlite`. `pip-audit` was not run because this Plan plans no dependency upgrade. No audit
writer process exists yet, so the intent-acknowledgment path has no runtime counterpart. `config/audit_writer.toml`
does not exist; the dispatch-gate timeout named in the issue has no configuration file to read, which is the boundary
the contract plan owns.

Persisted schema check (`rules/persisted-schema-change.md`): does not apply, because the state decision recorded
on 2026-12-04 (UNK-03, closed) adds no `tool_call_state.state` member. The CHECK in `scripts/db/schema_sql.py`
line 275, the vocabulary in `scripts/agent/workflow/models.py`, the schema reference doc, and
`check_workflow_schema()` behavior therefore stay unchanged. No persisted value equals the hyphenated outcome
today, so the decided spelling needs no data migration, only the rename at the sites named in UNK-01.

Quality baseline (measured on the target files, 2026-12-03):
- radon average complexity: `scripts/shared/write_outcome.py` A (5.0), `scripts/agent/tool_runner.py` A (4.389),
  `scripts/agent/tool_preparation.py` A (4.364), `scripts/agent/mcp_call_recovery.py` A (4.3), `scripts/mcp_servers/dispatch.py`
  A (4.235, re-measured 2026-12-04, was 4.375), `scripts/mcp_servers/cicd/cicd_models.py` A (4.32), `scripts/mcp_servers/dedup_gate.py` A (2.857),
  `scripts/shared/mcp_call_state_contract.py` A (3.0), `scripts/agent/workflow/tool_call_state_ops.py` A (2.636);
  `scripts/shared/mcp_dedup_schema.py` has no functions. No F or D grade.
- vulture at 80% confidence: no finding on a target file. At 60% confidence the findings are existing unused names
  (`scripts/agent/mcp_call_recovery.py:163 reconcile`, `scripts/agent/tool_runner.py:540 execute_all_tool_calls`,
  re-measured 2026-12-04, was 532), none created by this Plan.
- bandit on the target files: no new finding; the only report is the existing `nosec B608` annotation at
  `scripts/agent/workflow/tool_call_state_ops.py:145`, which the tester confirms is not a failed test.
- vulture at 80% confidence, re-measured 2026-12-03: 10 findings on the target rows, all pre-existing unused
  function parameters — `scripts/agent/workflow/workflow_engine.py` (6, tracer stub `key`/`value`/`args` at lines
  52, 62, 72, 84), `scripts/shared/mcp_call_state_contract.py:105` (`tool_name`, `call_key`, `snapshot`), and
  `scripts/mcp_servers/dedup_gate.py:178 'config'` (re-measured 2026-12-04, was 172). Including the reference row `scripts/mcp_servers/models.py`
  (10 `cls` findings in protocol method signatures, not a target row) the cited files total 20. The recorded claim
  of "no finding on a target file" is superseded by this measurement. The 10-finding figure is a per-file
  measurement; a project-wide run at 80% confidence reports 11 findings, none on the target rows. At 60%
  confidence the existing unused names include `scripts/agent/mcp_call_recovery.py:163 unused method 'reconcile'`
  and `scripts/agent/tool_runner.py:540 unused function 'execute_all_tool_calls'` (re-measured 2026-12-04, was
  532), none created by this Plan.
- Module size: gate 32768 B after commit `8488752c6` (2026-12-03). Headroom, re-measured 2026-12-04 at HEAD:
  `scripts/agent/tool_runner.py` 8203 B (was 8781 B), `scripts/shared/write_outcome.py` 30289 B,
  `scripts/agent/workflow/models.py` 29379 B, `scripts/mcp_servers/dispatch.py` 11410 B (was 12930 B),
  `scripts/shared/mcp_dedup_ledger.py` 17100 B, `scripts/mcp_servers/dedup_gate.py` 18781 B (was 19064 B),
  `scripts/agent/workflow/tool_call_state_ops.py` 21476 B.
- Test baseline for the directories this Plan touches: 800 passed, 0 failed (2026-12-03).
- Assertion counts: the counts cited in `## Tests` and `## Affected areas` come from the emission plan's test-scan
  analysis and are not reproducible from the retained scan evidence. Recomputed on 2026-12-03 as assert statements
  per file: `tests/agent/test_tool_runner.py` 251 (4 naming audit), `tests/agent/test_dedup_audit_correlation.py`
  14 (12). Re-measure with a stated method before using them as a baseline.

## Implementation steps
Each step description MUST cite the exact file path(s) it touches by referencing rows
of `Implementation Target Files` above — do not restate file-level detail
independently of that frozen table. Write each cited path in backticks. A step is a top-level numbered item (a Phase); its
checklist items are sub-tasks, and the Execution Status table has one row per step.
Cite rows of `Implementation Target Files` in 1-indexed row order; the step sequence MUST
match the table's row order.

1. **Phase 1: Vocabulary decision and its consumers**
   - [ ] Apply the recorded decisions in `scripts/shared/write_outcome.py`: rename the not-applied value to the decided spelling `confirmed_not_applied` (UNK-01, closed 2026-12-04); no outcome is added (UNK-02, closed 2026-12-04), so `NO_AUTO_RETRY_OUTCOMES` membership is unchanged (REQ-001, REQ-002, REQ-003; row 1).
   - [ ] Update the pinned assertions in `tests/shared/test_write_outcome.py`, including the decided no-auto-retry membership, which stays `{outcome_unknown, applied_audit_failed}` (REQ-001, REQ-003, REQ-011; row 2).

2. **Phase 2: State vocabulary and the persisted schema decision**
   - [ ] Apply the recorded state decision (UNK-03, closed 2026-12-04) in `scripts/agent/workflow/models.py`: a refused dispatch reuses the existing terminal state `failed` and no member is added, so the row is comment only (REQ-004, REQ-007; row 3).
   - [ ] Verify that the CHECK in `scripts/db/schema_sql.py` is unchanged, because the recorded decision adds no member and `rules/persisted-schema-change.md` does not apply (REQ-004, REQ-007; row 4).

3. **Phase 3: Intent gate in the Agent execution path**
   - [ ] Extend the state operations in `scripts/agent/workflow/tool_call_state_ops.py`: write the row, commit the intent through the client, refuse dispatch when the intent is not acknowledged, record the terminal state, and keep the two crash windows distinct (REQ-004, REQ-006, REQ-007; row 5).
   - [ ] Insert the intent commit between `pending` and `dispatch_starting` in `scripts/agent/tool_runner.py`, map an intent failure or a timeout before dispatch to `audit_intent_persist_failed` with the not-applied outcome, and leave the preview path free of any intent or state row (REQ-004, REQ-005, REQ-008, REQ-010; row 6).
   - [ ] Emit the intent and completion events through the audit bridge in `scripts/agent/tool_result_audit.py` and classify a completion failure by the state reached (REQ-005, REQ-006, REQ-010; row 7).

4. **Phase 4: Replay and recovery gate**
   - [ ] Wire the no-auto-retry set into the recovery decision in `scripts/agent/mcp_call_recovery.py` and reuse the operation id so a replay does not create a second intent (REQ-003, REQ-007; row 8).
   - [ ] Make the turn-entry replay-directive gate skip a row whose outcome is in the no-auto-retry set in `scripts/agent/workflow/workflow_engine.py` (REQ-003, REQ-007; row 9).

5. **Phase 5: Outcome propagation at the transport boundary**
   - [ ] Verify the single authoritative mapping in `scripts/shared/mcp_call_state_contract.py` covers ledger statuses only; no write-outcome mapping is added, because the decisions recorded on 2026-12-04 add no outcome (UNK-02, UNK-04, closed) and the outcome is recorded only in the audit event (REQ-003, REQ-006; row 10).
   - [ ] Refuse dispatch for a no-auto-retry outcome and route it to reconciliation after a Writer outage in `scripts/mcp_servers/dedup_gate.py` (REQ-003, REQ-007; row 11).
   - [ ] Verify the outcome attachment in `scripts/mcp_servers/dispatch.py` through the single field the transport issue added (`491371c1b`, re-measured 2026-12-04: `scripts/mcp_servers/models.py` line 85); the row no longer waits for that issue and adds no second field (REQ-009; row 12).

6. **Phase 6: Tests**
   - [ ] Fault-injection tests in `tests/agent/test_tool_runner.py` for intent failure, timeout before dispatch, and completion failure after `response_received` (REQ-004, REQ-005, REQ-008, REQ-011; row 13).
   - [ ] State-store tests in `tests/agent/workflow/test_workflow_state_store.py` for the refused-dispatch terminal state and the two crash windows (REQ-004, REQ-007, REQ-011; row 14).
   - [ ] Recovery tests in `tests/agent/test_mcp_call_recovery.py` for operation-id reuse and no replay (REQ-003, REQ-007, REQ-011; row 15).
   - [ ] Preview test in `tests/agent/test_tool_preparation.py` for zero client calls and no state row (REQ-008, REQ-011; row 16).
   - [ ] Transport tests in `tests/mcp_servers/test_mcp_dispatch.py` for outcome propagation (REQ-009, REQ-011; row 17).
   - [ ] Mapping totality tests in `tests/shared/test_mcp_call_state_contract.py` (REQ-003, REQ-006, REQ-011; row 18).
   - [ ] Correlation tests in `tests/agent/test_dedup_audit_correlation.py` for one operation's intent and completion records (REQ-006, REQ-011; row 19).
   - [ ] Cross-process crash tests in `tests/integration/test_call_state_crash_injection_across_processes.py` (REQ-007, REQ-011; row 20).

7. **Phase 7: Documentation**
   - [ ] Record the intent and completion flow, the vocabulary, and the no-auto-retry rule in `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` (REQ-001, REQ-003, REQ-005, REQ-012; row 21).
   - [ ] Record the dispatch gate in `docs/22_mcp/mcp_03_01_dispatch-and-routing.md` (REQ-004, REQ-009, REQ-012; row 22).
   - [ ] Record the correlation key in `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` (REQ-006, REQ-012; row 23).
   - [ ] Correct the File delete reference and the line numbers in `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` (REQ-010, REQ-012; row 24).
   - [ ] Restate the no-auto-retry rule in `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md` (REQ-003, REQ-012; row 25).
   - [ ] Replace the quoted hyphenated value in `docs/22_mcp/mcp_04_05_git.md` with the decided spelling (REQ-001, REQ-012; row 26).
   - [ ] Record the execution-state-versus-audit-evidence boundary in `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` (REQ-006, REQ-012; row 27).
   - [ ] Verify that the `tool_call_state.state` vocabulary in `docs/41_db/db_02_architecture_and_schema-schema-reference.md` is unchanged, because the state decision adds no member (REQ-004, REQ-007, REQ-012; row 28).
   - [ ] File the Needs Confirmation items for the reconciliation details in `docs/00_governance/governance_03_issue-and-uncertainty-management.md` (REQ-012; row 29).
   - [ ] Deployment check: no `deploy.sh` copy line changes; `scripts/`, `docs/`, `config/`, and `tools/` are rsynced, and the ten MCP binaries are rebuilt by `deploy/build_binaries.sh` because `scripts/mcp_servers/dispatch.py` and `scripts/mcp_servers/dedup_gate.py` change, so the rebuild and the service restart must be verified after Phase 5.

### Release units
**Unit**: A vocabulary decision | **Phases**: 1 | **Reason**: the definition and its pinned test assertion change together; the value is read through constants by nine importers, so the unit is validatable alone only after the spelling decision is approved, which it was on 2026-12-04 (UNK-01, closed); no outcome addition is approved (UNK-02, closed).
**Unit**: B state vocabulary and intent gate | **Phases**: 2, 3 | **Reason**: Phase 3 refuses dispatch and writes the terminal state that the recorded decision fixes as the existing `failed` state (UNK-03, closed 2026-12-04), so Phase 2 contributes a comment only, and Phase 3 cannot run before the client entry point exists.
**Unit**: C replay and recovery gate | **Phases**: 4 | **Reason**: the gate consumes the no-auto-retry set, whose membership is decided (UNK-02, closed 2026-12-04) and unchanged, so its tests can be written once Phase 1 lands.
**Unit**: D transport propagation | **Phases**: 5 | **Reason**: the response field was added by the transport issue (`491371c1b`); the mapping adds no outcome entry (UNK-04, closed 2026-12-04), so the unit validates the dispatcher attachment, the gate, and the mapping coverage as a set.
**Unit**: E tests | **Phases**: 6 | **Reason**: the red lines name the values decided on 2026-12-04 (UNK-01, UNK-02) and the state decided by UNK-03, so they can be written once those units land.
**Unit**: F documentation | **Phases**: 7 | **Reason**: the documentation asserts the values decided on 2026-12-04 and cannot be validated against an undecided vocabulary; the Needs Confirmation items are filed with it.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/shared/write_outcome.py` | Unit | `uv run pytest tests/shared/test_write_outcome.py` | The resolved value and the extended no-auto-retry set are asserted; no other module's assertion changes because consumers read constants |
| `scripts/agent/workflow/models.py` | Unit | `uv run pytest tests/agent/workflow/test_workflow_status_vocabulary.py` | The vocabulary matches the decision; a resolver value outside it is still refused |
| `scripts/db/schema_sql.py` | Unit plus schema gate | `uv run pytest tests/deploy/test_init_db_schema_gate.py` | The CHECK matches `TOOL_CALL_STATES`; a fingerprint mismatch is refused as the doc states |
| `scripts/agent/workflow/tool_call_state_ops.py` | Unit | `uv run pytest tests/agent/workflow/test_workflow_state_store.py` | A refused dispatch leaves a non-replayable state; the two crash windows classify as recorded |
| `scripts/agent/tool_runner.py` | Unit with a fault-injecting fake client | `uv run pytest tests/agent/test_tool_runner.py` | No transport call when the intent fails; `applied_audit_failed` after `response_received`; zero client calls for preview |
| `scripts/agent/tool_result_audit.py` | Unit plus correlation test | `uv run pytest tests/agent/test_dedup_audit_correlation.py` | Intent and completion records of one operation share the logical call id |
| `scripts/agent/mcp_call_recovery.py` | Unit | `uv run pytest tests/agent/test_mcp_call_recovery.py` | Recovery reuses the operation id and never re-executes; no replay for a no-auto-retry outcome |
| `scripts/agent/workflow/workflow_engine.py` | Unit | `uv run pytest tests/agent/workflow/test_workflow_engine.py` | No directive is built for a no-auto-retry outcome; the control message lists it as unreplayable |
| `scripts/shared/mcp_call_state_contract.py` | Unit (totality) | `uv run pytest tests/shared/test_mcp_call_state_contract.py` | Every approved outcome maps; an unknown value raises `ValueError` |
| `scripts/mcp_servers/dedup_gate.py` | Unit | `uv run pytest tests/mcp_servers/test_mcp_dispatch.py` | A no-auto-retry outcome is refused and routed to reconciliation, not replay |
| `scripts/mcp_servers/dispatch.py` | Unit plus boundary | `uv run pytest tests/mcp_servers/test_mcp_dispatch.py tests/mcp_servers/test_mcp_dispatch_concurrency.py` | The response carries the outcome through the single field; no second field exists |
| `tests/agent/test_tool_preparation.py` | Unit | `uv run pytest tests/agent/test_tool_preparation.py` | Preview produces no intent event and no side-effecting state row |
| `tests/integration/test_call_state_crash_injection_across_processes.py` | Integration | `uv run pytest tests/integration/test_call_state_crash_injection_across_processes.py -m integration` | Both crash windows are identifiable from persisted state across processes |
| Whole suite | Regression | `uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not integration and not production_gate and not repo_scan"` then `diff-cover` | File delete and GitHub tests unchanged; diff coverage at or above the 90% threshold |
| Import-layer contract | Static | `uv run lint-imports` | 9 contracts, 0 broken; no new cross-layer import |
| Documentation | Docs gate | `git add -N` the changed docs, then `uv run python tools/run_validation_gates.py` | No stale claim, no unregistered Needs Confirmation marker, no doc-tool drift |
| Module size | Static | `uv run python tools/check_module_size.py` | No target crosses the 32768 B gate; `scripts/agent/tool_runner.py` has 8203 B of headroom (re-measured 2026-12-04, was 8781 B), see UNK-07 |

## Risks
- **Risk**: the recorded spelling decision renames a value that documentation and one pinned test quote, and the emission plan builds its closed vocabulary from the values current code emits, so the rename must be applied in the recorded order: decision (taken 2026-12-04, UNK-01, closed), then this Plan, then the emission plan's assertion rows. → **Mitigation**: the decision is recorded on this Plan entry; the emission plan reads the decided spelling and its assertion rows are executed after this Plan's rename row.
- **Risk**: adding a member to the `tool_call_state.state` CHECK would break the schema fingerprint and every existing workflow database would be refused. → **Mitigation**: the decision of 2026-12-04 (UNK-03, closed) prefers the existing terminal state `failed` and adds no member, so `rules/persisted-schema-change.md` does not apply and no archive-and-recreate path is triggered.
- **Risk**: the Agent gate and the server-side intent records can produce two intents for one operation, which the issue's "preserve existing behavior" and "stop and report if it conflicts" both cover. → **Mitigation**: the recorded decision makes the Agent intent the authoritative gate and the server records phases of the same operation; if an implementation cannot express that without rewriting File or GitHub, stop and report rather than rewrite.
- **Risk**: the no-auto-retry rule has no consumer today, so connecting it to the replay decision changes behavior that current tests do not cover, and a row can be replayed on the strength of `retry_class` alone. → **Mitigation**: the enforcement point is named in Phase 4, with tests that assert no directive for every member of the set.
- **Risk**: a completion failure classified by state requires the state reached to be accurate; a post-send failure already leaves the row at a dispatch-stage state and is never finalized in the runner. → **Mitigation**: classification reads the persisted state, not the exception, and the classification rule is stated once in the design.
- **Risk**: `scripts/agent/tool_runner.py` has 8203 B of headroom against the 32768 B module-size gate (re-measured
  2026-12-04, was 8781 B), so a split is unlikely but still possible; a split is a scope decision. → **Mitigation**: measure after the change (UNK-07);
  a split needs owner confirmation.
- **Risk**: the transport issue named here was assumed open; it landed in `491371c1b` (`scripts/mcp_servers/models.py` line 85), so the stale claim that the propagation phase cannot be validated before it lands is corrected, and what remains is a partial implementation that could leave the outcome invisible to the Agent. → **Mitigation**: Phase 5 is declared as its own release unit; no partial commit.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: Vocabulary decision and its consumers | Completed | 2026-12-03 | 20261206-191338 | Unblocked 2026-12-04: decision recorded |
| 2 | Phase 2: State vocabulary and the persisted schema decision | Completed | 2026-12-03 | 20261206-191338 | Unblocked 2026-12-04: decision recorded |
| 3 | Phase 3: Intent gate in the Agent execution path | Completed | 2026-12-03 | 20261207 | Procedure rows 5, 6, 7 landed at the audit client boundary. The blocker's premise is superseded as of 2026-12-07: the event contract (`scripts/audit_store/events.py`), the emission client (`scripts/audit_store/client.py`), and the Writer process (`scripts/audit_store/writer_main.py`, `writer_server.py`) exist, `config/audit_writer.toml` exists (initial values approved 2026-12-07), and the gate itself is implemented through `_commit_intent()`; `docs/22_mcp/mcp_03_01_dispatch-and-routing.md` line 60 and `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` line 30 record the destination as implemented. Only the audit query interface stays open, tracked by `NC-004`, which is not a prerequisite of this step. |
| 4 | Phase 4: Replay and recovery gate | Completed | 2026-12-03 | 20261206-191338 | Unblocked 2026-12-04: decision recorded |
| 5 | Phase 5: Outcome propagation at the transport boundary | Completed | 2026-12-03 | 20261206-191338 | Blocked by the intent gate and mapping rows; the transport field landed in 491371c1b |
| 6 | Phase 6: Tests | Completed | 2026-12-03 | 20261206-191338 | Unblocked 2026-12-04: decision recorded |
| 7 | Phase 7: Documentation | Completed | 2026-12-03 | 20261206-191338 | Unblocked 2026-12-04: decision recorded |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | Spelling of the not-applied outcome and the approved outcome additions are owner decisions (UNK-01, UNK-02) | Yes | 2026-12-04 |
| 2 | Whether a refused dispatch adds a persisted CHECK member (UNK-03) | Yes | 2026-12-04 |
| 3 | The Audit Writer, the event contract, and the emission client do not exist yet | Yes | 2026-12-07 (premise superseded: `scripts/audit_store/events.py`, `scripts/audit_store/client.py`, and the Writer process exist, `config/audit_writer.toml` exists with values approved 2026-12-07, so the acknowledged-append precondition this blocker named is available. The step's own row remained open only because no doc could claim the destination was implemented; the docs now do. The remaining open item is the audit query interface, `NC-004`, which is not a prerequisite of Phase 3.) |
| 4 | The no-auto-retry set has no consumer and its membership is undecided (UNK-04) | Yes | 2026-12-04 |
| 5 | The transport write-outcome field is added by the open transport issue (UNK-05 path) | Yes | 2026-12-04 (the field landed in `491371c1b`; the stale claim that the issue was open is corrected) |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261204-120758_01_scripts_shared_write_outcome.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261204-120758_03_scripts_agent_workflow_models.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261204-120758_04_scripts_db_schema_sql.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261204-120758_05_scripts_agent_workflow_tool_call_state_ops.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261204-120758_06_scripts_agent_tool_runner.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261204-120758_07_scripts_agent_tool_result_audit.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261204-120758_08_scripts_agent_mcp_call_recovery.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261204-120758_09_scripts_agent_workflow_workflow_engine.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261204-120758_10_scripts_shared_mcp_call_state_contract.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261204-120758_11_scripts_mcp_servers_dedup_gate.py.md | 5,7 | Procedure | Completed | — | — |
| implementations/20261204-120758_12_scripts_mcp_servers_dispatch.py.md | 5,7 | Procedure | Completed | — | — |
| implementations/20261204-120758_16_tests_agent_test_tool_preparation.py.md | 6 | Procedure | Completed | — | — |
| implementations/20261204-120758_17_tests_mcp_servers_test_mcp_dispatch.py.md | 6 | Procedure | Completed | — | — |
| implementations/20261204-120758_20_tests_integration_test_call_state_crash_injection_across_processes.py.md | 6 | Procedure | Completed | — | — |
| implementations/20261204-120758_21_docs_22_mcp_mcp_02_03_audit-logging-and-errors.md.md | 7 | Procedure | Completed | — | — |
| implementations/20261204-120758_22_docs_22_mcp_mcp_03_01_dispatch-and-routing.md.md | 7 | Procedure | Completed | — | — |
| implementations/20261204-120758_23_docs_22_mcp_mcp_06_06_end-to-end-tool-call-tracing.md.md | 7 | Procedure | Completed | — | — |
| implementations/20261204-120758_24_docs_22_mcp_mcp_04_02_file-write-file-delete-shell.md.md | 7 | Procedure | Completed | — | — |
| implementations/20261204-120758_25_docs_22_mcp_mcp_04_03_rag-pipeline-and-cicd.md.md | 7 | Procedure | Completed | — | — |
| implementations/20261204-120758_26_docs_22_mcp_mcp_04_05_git.md.md | 7 | Procedure | Completed | — | — |
| implementations/20261204-120758_27_docs_41_db_db_09_mcp_dedup_and_execution_snapshot.md.md | 7 | Procedure | Completed | — | — |
| implementations/20261204-120758_28_docs_41_db_db_02_architecture_and_schema-schema-reference.md.md | 7 | Procedure | Completed | — | — |
| implementations/20261204-120758_29_docs_00_governance_governance_03_issue-and-uncertainty-management.md.md | 7 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261201-182229_auditsql004_audit-intent-before-dispatch.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261203-094337
- **Evidence revision**: 516fb4f1d0980d9a6a0feaf14861ec6c7b0fcfca
- **Revision note**: re-recorded 2026-12-04 (`dab39ffe8b2adf93ba039eaf952b56f08977d717`), then re-recorded again 2026-12-07 at the current HEAD after the adversarial re-verification recorded in Background. Every cited file was re-read at this revision: the behavioral claims hold, and the citation drift is listed there. The earlier note's claims for `docs/41_db/db_02_architecture_and_schema-schema-reference.md` line 46, `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` lines 25-35, `NC-004` at line 406, and `SHARED-009` at line 294 were correct at `1beffd95c`; `SHARED-009` no longer exists in the ledger and `NC-004` is at line 270, so only the audit query interface remains open. The recorded test baseline of 440 and the recorded module headroom values were measured at the earlier revision; the current measurements are in Background.
- **Related target files**: `scripts/shared/write_outcome.py`, `tests/shared/test_write_outcome.py`, `scripts/agent/workflow/models.py`, `scripts/db/schema_sql.py`, `scripts/agent/workflow/tool_call_state_ops.py`, `scripts/agent/tool_runner.py`, `scripts/agent/tool_result_audit.py`, `scripts/agent/mcp_call_recovery.py`, `scripts/agent/workflow/workflow_engine.py`, `scripts/shared/mcp_call_state_contract.py`, `scripts/mcp_servers/dedup_gate.py`, `scripts/mcp_servers/dispatch.py`, `tests/agent/test_tool_runner.py`, `tests/agent/workflow/test_workflow_state_store.py`, `tests/agent/test_mcp_call_recovery.py`, `tests/agent/test_tool_preparation.py`, `tests/mcp_servers/test_mcp_dispatch.py`, `tests/shared/test_mcp_call_state_contract.py`, `tests/agent/test_dedup_audit_correlation.py`, `tests/integration/test_call_state_crash_injection_across_processes.py`, `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`, `docs/22_mcp/mcp_03_01_dispatch-and-routing.md`, `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md`, `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`, `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md`, `docs/22_mcp/mcp_04_05_git.md`, `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`, `docs/41_db/db_02_architecture_and_schema-schema-reference.md`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes (single write-outcome authority); `scripts/shared/write_outcome.py` lines 21-27 (three members, `CONFIRMED_NOT_APPLIED` hyphenated at the evidence revision; the decided spelling is applied at line 27 now); spelling decided 2026-12-04 (UNK-01, closed) | `scripts/shared/write_outcome.py` | 1 | AC-1, AC-2, AC-4 | `tests/shared/test_write_outcome.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes (vocabulary extension); `WriteOutcome` has three members; the five memo values have no code definition; none approved (UNK-02, closed 2026-12-04) | `scripts/shared/write_outcome.py` | 1 | AC-1, AC-2, AC-4 | `tests/shared/test_write_outcome.py` | Confirmed by repository evidence |
| REQ-003 | Problem (no-auto-retry rule has no consumer); `NO_AUTO_RETRY_OUTCOMES` lines 33-35, no consumer in `scripts/` at the evidence revision (superseded 2026-12-07: consumers are `scripts/agent/tool_loop_guard.py` import 26 decision 330 and 483, `scripts/agent/workflow/workflow_engine.py` import 19 decision 221-224 and 249, `scripts/mcp_servers/dedup_gate.py` import 26 decision 270) | `scripts/shared/write_outcome.py` | 1 | AC-1, AC-2, AC-4 | `tests/shared/test_write_outcome.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes (single write-outcome authority); line 25 pinned the hyphenated value at the evidence revision and asserts the decided underscore spelling now; line 34 pins the exact set | `tests/shared/test_write_outcome.py` | 1 | AC-1, AC-4 | N/A | Confirmed by repository evidence |
| REQ-003 | Problem (no-auto-retry rule has no consumer); line 34 asserts membership; the not-applied outcome stays outside the set | `tests/shared/test_write_outcome.py` | 1 | AC-1, AC-4 | N/A | Confirmed by repository evidence |
| REQ-004 | Implementation Intent (standard flow) and Acceptance Criteria; `TOOL_CALL_STATES` lines 24-34 has no `aborted` member; the decision of 2026-12-04 (UNK-03, closed) reuses `failed` and adds no member | `scripts/agent/workflow/models.py` | 2 | AC-3, AC-6 | `tests/agent/workflow/test_workflow_status_vocabulary.py` | Confirmed by repository evidence |
| REQ-007 | Implementation Intent (two crash windows); the vocabulary has nine states; `reconciliation_required` is documented as vocabulary-only | `scripts/agent/workflow/models.py` | 2 | AC-3, AC-6 | `tests/agent/workflow/test_workflow_status_vocabulary.py` | Explicit in issue |
| REQ-004 | Implementation Intent (standard flow) and Acceptance Criteria; line 275 `tool_call_state` state CHECK; the decision of 2026-12-04 (UNK-03, closed) adds no member, so the CHECK is verified unchanged | `scripts/db/schema_sql.py` | 2 | AC-3, AC-6 | `tests/deploy/test_init_db_schema_gate.py` | Confirmed by repository evidence |
| REQ-007 | Implementation Intent (two crash windows); the CHECK is the canonical fingerprint shape recorded in `docs/41_db/db_02_architecture_and_schema-schema-reference.md` line 46 | `scripts/db/schema_sql.py` | 2 | AC-3, AC-6 | `tests/deploy/test_init_db_schema_gate.py` | Explicit in issue |
| REQ-004 | Implementation Intent (standard flow) and Acceptance Criteria; `_STALE_REPLAYABLE_STATES` line 141, `_STALE_OUTCOME_UNKNOWN_STATES` line 142 | `scripts/agent/workflow/tool_call_state_ops.py` | 3 | AC-1, AC-5, AC-6 | `tests/agent/workflow/test_workflow_state_store.py` | Explicit in issue |
| REQ-006 | Implementation Intent (correlation by the logical call id); `args_hash` is stored in `tool_call_state` and is the integrity check | `scripts/agent/workflow/tool_call_state_ops.py` | 3 | AC-1, AC-5, AC-6 | `tests/agent/workflow/test_workflow_state_store.py` | Explicit in issue |
| REQ-007 | Implementation Intent (two crash windows); the scan already separates never-dispatched from dispatched rows | `scripts/agent/workflow/tool_call_state_ops.py` | 3 | AC-1, AC-5, AC-6 | `tests/agent/workflow/test_workflow_state_store.py` | Explicit in issue |
| REQ-004 | Implementation Intent (standard flow) and Acceptance Criteria; `_record_pending_state()` lines 157-203, fail closed through `IntentRecordUnavailableError` | `scripts/agent/tool_runner.py` | 3 | AC-1, AC-3, AC-7 | `tests/agent/test_tool_runner.py` | Explicit in issue |
| REQ-005 | Problem (completion failure reported as ordinary failure); the audit record is written after the result, through `scripts/agent/tool_result_audit.py` | `scripts/agent/tool_runner.py` | 3 | AC-1, AC-3, AC-7 | `tests/agent/test_tool_runner.py` | Explicit in issue |
| REQ-008 | Implementation Intent (preview guarantee); preview returns before the state row is written, line 173 | `scripts/agent/tool_runner.py` | 3 | AC-1, AC-3, AC-7 | `tests/agent/test_tool_runner.py` | Explicit in issue |
| REQ-010 | Constraints (preserve existing File and GitHub intent behavior); the fail-closed state row already refuses a side-effecting call when it cannot be recorded | `scripts/agent/tool_runner.py` | 3 | AC-1, AC-3, AC-7 | `tests/agent/test_tool_runner.py` | Confirmed by repository evidence |
| REQ-005 | Problem (completion failure reported as ordinary failure); `record_tool_exec()` lines 24-46 writes the record after the result | `scripts/agent/tool_result_audit.py` | 3 | AC-4, AC-5, AC-6 | `tests/agent/test_dedup_audit_correlation.py` | Explicit in issue |
| REQ-006 | Implementation Intent (correlation by the logical call id); the bridge already passes `idempotency_key=call_id` | `scripts/agent/tool_result_audit.py` | 3 | AC-4, AC-5, AC-6 | `tests/agent/test_dedup_audit_correlation.py` | Explicit in issue |
| REQ-010 | Constraints (preserve existing File and GitHub intent behavior); the bridge writes one record per call, so a second intent would be a second row | `scripts/agent/tool_result_audit.py` | 3 | AC-4, AC-5, AC-6 | `tests/agent/test_dedup_audit_correlation.py` | Confirmed by repository evidence |
| REQ-003 | Problem (no-auto-retry rule has no consumer); `_LEDGER_STATES` line 34; recovery reads the shared mapping and never executes a handler | `scripts/agent/mcp_call_recovery.py` | 4 | AC-4, AC-6 | `tests/agent/test_mcp_call_recovery.py` | Confirmed by repository evidence |
| REQ-007 | Implementation Intent (two crash windows); module docstring: recovery of a side effect must not repeat it | `scripts/agent/mcp_call_recovery.py` | 4 | AC-4, AC-6 | `tests/agent/test_mcp_call_recovery.py` | Explicit in issue |
| REQ-003 | Problem (no-auto-retry rule has no consumer); line 223 gates only `interrupted` plus a retryable `retry_class` | `scripts/agent/workflow/workflow_engine.py` | 4 | AC-4, AC-6 | `tests/agent/workflow/test_workflow_engine.py` | Confirmed by repository evidence |
| REQ-007 | Implementation Intent (two crash windows); `reconstruct_replay_directives()` selects `state='interrupted' AND retry_class='retryable'` | `scripts/agent/workflow/workflow_engine.py` | 4 | AC-4, AC-6 | `tests/agent/workflow/test_workflow_engine.py` | Explicit in issue |
| REQ-003 | Problem (no-auto-retry rule has no consumer); `agent_state_for()` lines 57-70 maps ledger statuses only; the decision of 2026-12-04 (UNK-04, closed) adds no outcome mapping, so the row verifies the existing coverage | `scripts/shared/mcp_call_state_contract.py` | 5 | AC-4, AC-5 | `tests/shared/test_mcp_call_state_contract.py` | Confirmed by repository evidence |
| REQ-006 | Implementation Intent (correlation by the logical call id); `RESULT_CLASSES` line 18 and `RECONCILE_OUTCOMES` line 26 have no write-outcome entry | `scripts/shared/mcp_call_state_contract.py` | 5 | AC-4, AC-5 | `tests/shared/test_mcp_call_state_contract.py` | Explicit in issue |
| REQ-003 | Problem (no-auto-retry rule has no consumer); `dedup_unreplayable` docstring lines 43-44 (re-measured 2026-12-04, was 42-43) | `scripts/mcp_servers/dedup_gate.py` | 5, 7 | AC-4, AC-6 | `tests/mcp_servers/test_mcp_dispatch.py` | Confirmed by repository evidence |
| REQ-007 | Implementation Intent (two crash windows); `outcome_unknown` handling lines 268-297 (re-measured 2026-12-04, was 262-290) | `scripts/mcp_servers/dedup_gate.py` | 5, 7 | AC-4, AC-6 | `tests/mcp_servers/test_mcp_dispatch.py` | Explicit in issue |
| REQ-009 | Required Changes (outcome reaches the Agent response); `GateDecision.outcome()` line 75 (re-measured 2026-12-04, was 69); the stale claim that `CallToolResponse` has no write-outcome field is corrected (field at `scripts/mcp_servers/models.py` line 85, commit `491371c1b`) | `scripts/mcp_servers/dispatch.py` | 5, 7 | AC-4 | `tests/mcp_servers/test_mcp_dispatch.py` | Confirmed by repository evidence |
| REQ-004 | Implementation Intent (standard flow) and Acceptance Criteria | `tests/agent/test_tool_runner.py` | 6 | AC-1, AC-4, AC-7 | N/A | Explicit in issue |
| REQ-005 | Problem (completion failure reported as ordinary failure) | `tests/agent/test_tool_runner.py` | 6 | AC-1, AC-4, AC-7 | N/A | Explicit in issue |
| REQ-008 | Implementation Intent (preview guarantee) | `tests/agent/test_tool_runner.py` | 6 | AC-1, AC-4, AC-7 | N/A | Explicit in issue |
| REQ-011 | Testing Expectations; N/A: the test row is the assertion itself | `tests/agent/test_tool_runner.py` | 6 | AC-1, AC-4, AC-7 | N/A | Explicit in issue |
| REQ-004 | Implementation Intent (standard flow) and Acceptance Criteria | `tests/agent/workflow/test_workflow_state_store.py` | 6 | AC-3, AC-6 | N/A | Explicit in issue |
| REQ-007 | Implementation Intent (two crash windows) | `tests/agent/workflow/test_workflow_state_store.py` | 6 | AC-3, AC-6 | N/A | Explicit in issue |
| REQ-011 | Testing Expectations; N/A: the test row is the assertion itself | `tests/agent/workflow/test_workflow_state_store.py` | 6 | AC-3, AC-6 | N/A | Explicit in issue |
| REQ-003 | Problem (no-auto-retry rule has no consumer) | `tests/agent/test_mcp_call_recovery.py` | 6 | AC-6 | N/A | Confirmed by repository evidence |
| REQ-007 | Implementation Intent (two crash windows) | `tests/agent/test_mcp_call_recovery.py` | 6 | AC-6 | N/A | Explicit in issue |
| REQ-011 | Testing Expectations; N/A: the test row is the assertion itself | `tests/agent/test_mcp_call_recovery.py` | 6 | AC-6 | N/A | Explicit in issue |
| REQ-008 | Implementation Intent (preview guarantee) | `tests/agent/test_tool_preparation.py` | 6 | AC-7 | N/A | Explicit in issue |
| REQ-011 | Testing Expectations; N/A: the test row is the assertion itself | `tests/agent/test_tool_preparation.py` | 6 | AC-7 | N/A | Explicit in issue |
| REQ-003 | Problem (no-auto-retry rule has no consumer) | `tests/mcp_servers/test_mcp_dispatch.py` | 6 | AC-4, AC-6 | N/A | Confirmed by repository evidence |
| REQ-009 | Required Changes (outcome reaches the Agent response) | `tests/mcp_servers/test_mcp_dispatch.py` | 6 | AC-4, AC-6 | N/A | Confirmed by repository evidence |
| REQ-011 | Testing Expectations; N/A: the test row is the assertion itself | `tests/mcp_servers/test_mcp_dispatch.py` | 6 | AC-4, AC-6 | N/A | Explicit in issue |
| REQ-003 | Problem (no-auto-retry rule has no consumer) | `tests/shared/test_mcp_call_state_contract.py` | 6 | AC-5 | N/A | Confirmed by repository evidence |
| REQ-006 | Implementation Intent (correlation by the logical call id) | `tests/shared/test_mcp_call_state_contract.py` | 6 | AC-5 | N/A | Explicit in issue |
| REQ-011 | Testing Expectations; `agent_state_for()` raises `ValueError` on an unknown status | `tests/shared/test_mcp_call_state_contract.py` | 6 | AC-5 | N/A | Explicit in issue |
| REQ-006 | Implementation Intent (correlation by the logical call id); the existing join test has no intent-side assertion | `tests/agent/test_dedup_audit_correlation.py` | 6 | AC-5 | N/A | Explicit in issue |
| REQ-011 | Testing Expectations; N/A: the test row is the assertion itself | `tests/agent/test_dedup_audit_correlation.py` | 6 | AC-5 | N/A | Explicit in issue |
| REQ-007 | Implementation Intent (two crash windows); the cross-process crash matrix exists; the two audit-window cases do not | `tests/integration/test_call_state_crash_injection_across_processes.py` | 6 | AC-6 | N/A | Explicit in issue |
| REQ-011 | Testing Expectations; N/A: the test row is the assertion itself | `tests/integration/test_call_state_crash_injection_across_processes.py` | 6 | AC-6 | N/A | Explicit in issue |
| REQ-001 | Required Changes (single write-outcome authority); the doc owns the record shape and the per-consumer failure policies | `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | 7 | AC-8 | `tests/docs/test_db_ownership_boundaries.py` | Confirmed by repository evidence |
| REQ-005 | Problem (completion failure reported as ordinary failure); line 60 records a per-server decision | `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | 7 | AC-8 | `tests/docs/test_db_ownership_boundaries.py` | Explicit in issue |
| REQ-012 | Documentation Impact; `docs/00_index.md` MCP server spec row maps this doc | `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | 7 | AC-8 | `tests/docs/test_db_ownership_boundaries.py` | Explicit in issue |
| REQ-004 | Implementation Intent (standard flow) and Acceptance Criteria; the doc owns the routing order this plan changes | `docs/22_mcp/mcp_03_01_dispatch-and-routing.md` | 7 | AC-1, AC-4 | `tests/docs/test_db_ownership_boundaries.py` | Explicit in issue |
| REQ-009 | Required Changes (outcome reaches the Agent response); `docs/00_index.md` MCP server implementation task-scope row names this doc | `docs/22_mcp/mcp_03_01_dispatch-and-routing.md` | 7 | AC-1, AC-4 | `tests/docs/test_db_ownership_boundaries.py` | Confirmed by repository evidence |
| REQ-012 | Documentation Impact | `docs/22_mcp/mcp_03_01_dispatch-and-routing.md` | 7 | AC-1, AC-4 | `tests/docs/test_db_ownership_boundaries.py` | Explicit in issue |
| REQ-006 | Implementation Intent (correlation by the logical call id); lines 17-36 name the cross-layer identifiers | `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` | 7 | AC-5 | `tests/docs/test_db_ownership_boundaries.py` | Explicit in issue |
| REQ-012 | Documentation Impact | `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` | 7 | AC-5 | `tests/docs/test_db_ownership_boundaries.py` | Explicit in issue |
| REQ-010 | Constraints (preserve existing File and GitHub intent behavior); the issue's cited lines 107 and 150 now point at the method docstring | `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` | 7 | AC-8 | `tests/docs/test_db_ownership_boundaries.py` | Confirmed by repository evidence |
| REQ-012 | Documentation Impact | `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` | 7 | AC-8 | `tests/docs/test_db_ownership_boundaries.py` | Explicit in issue |
| REQ-003 | Problem (no-auto-retry rule has no consumer); line 78 states the rule for two values only | `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md` | 7 | AC-4, AC-8 | `tests/docs/test_db_ownership_boundaries.py` | Confirmed by repository evidence |
| REQ-012 | Documentation Impact | `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md` | 7 | AC-4, AC-8 | `tests/docs/test_db_ownership_boundaries.py` | Explicit in issue |
| REQ-001 | Required Changes (single write-outcome authority); lines 127 and 131 quote `confirmed-not-applied` (re-measured 2026-12-04, was 125 and 129) | `docs/22_mcp/mcp_04_05_git.md` | 7 | AC-1, AC-8 | `tests/docs/test_db_ownership_boundaries.py` | Confirmed by repository evidence |
| REQ-012 | Documentation Impact | `docs/22_mcp/mcp_04_05_git.md` | 7 | AC-1, AC-8 | `tests/docs/test_db_ownership_boundaries.py` | Explicit in issue |
| REQ-006 | Implementation Intent (correlation by the logical call id); lines 25-35 name the two stores and their owners | `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | 7 | AC-5, AC-8 | `tests/docs/test_db_ownership_boundaries.py` | Explicit in issue |
| REQ-012 | Documentation Impact | `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | 7 | AC-5, AC-8 | `tests/docs/test_db_ownership_boundaries.py` | Explicit in issue |
| REQ-004 | Implementation Intent (standard flow) and Acceptance Criteria; line 46 records the `tool_call_state.state` CHECK pattern; the decision of 2026-12-04 (UNK-03, closed) adds no member, so the vocabulary is verified unchanged | `docs/41_db/db_02_architecture_and_schema-schema-reference.md` | 7 | AC-3, AC-6 | `tests/docs/test_db_ownership_boundaries.py` | Confirmed by repository evidence |
| REQ-007 | Implementation Intent (two crash windows) | `docs/41_db/db_02_architecture_and_schema-schema-reference.md` | 7 | AC-3, AC-6 | `tests/docs/test_db_ownership_boundaries.py` | Explicit in issue |
| REQ-012 | Documentation Impact | `docs/41_db/db_02_architecture_and_schema-schema-reference.md` | 7 | AC-3, AC-6 | `tests/docs/test_db_ownership_boundaries.py` | Explicit in issue |
| REQ-012 | Documentation Impact; `NC-004` is open there; `AAL-043` is removed from the ledger because its approval is recorded in ADR-018 (2026-12-03); `docs/00_index.md` MCP known-issues row maps the doc | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | 7 | AC-8 | `tests/docs/test_db_ownership_boundaries.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261204-120758 -->
