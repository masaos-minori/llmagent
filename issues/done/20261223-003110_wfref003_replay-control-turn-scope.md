# Make turn-entry replay control able to see calls from earlier turns

## Priority
High

## Summary
Stale tool-call classification and replay directives are scoped to the current task, which is new on every turn, so they never see an interrupted call from a previous turn or process.

## Background
`plans/done/20261125-105505_mcpai004_logical-idempotency-key-replay.md` (REQ-006, AC-005) requires directives to survive a process restart.

Verification 2026-12-23: **Corrected** (the scope defect holds; the document list and the scope options needed correction).
- Each turn creates a new task and both queries filter by that task id; no production caller passes `existing_task_id`. Confirmed. The only rows that can match are those of an earlier execute-stage retry of the same turn that are already older than `pending_timeout_minutes`.
- Documents disagree. `agent_06_01` says the rows "for the task" are read, which matches the code. `agent_04_03`, `db_09` and the control text ("from a previous turn") say the next turn is told. `mcp_03_01` and `mcp_06_06` make no claim about which turn.
- A restarted process starts a new session, so a session-wide scope reports an interrupted row only after `/session load`; `tool_call_state` has no session column (join through `tasks.session_id`).
- Removing replay control would contradict the done requirement above.

## Problem
Each turn `create_task` issues a new task id. `classify_stale_pending` and `reconstruct_replay_directives` filter by task id, their caller `WorkflowEngine.build_turn_control_message` receives the current task's id, and no production caller passes `existing_task_id` (Explicit in code). The execution and approval page, the dispatch pages (`mcp_03_01`, `mcp_06_06`) and the message text itself speak of rows from a previous turn (Documentation only). `tests/integration/test_replay_directive_across_restart.py` reuses one task id, so it passes.

## Reason for Change
The documented safety signal about side effects with unknown outcome never reaches the model, and the recovery-service resolver behind it is effectively inert.

## Implementation Intent
Decide the intended scope and query by it. Session scope (join through `tasks.session_id`) meets the mcpai004 requirement after `/session load`. Restricting replay to resumed tasks requires wfref004 to keep and wire resumption.

## Target Files or Areas
- `scripts/agent/workflow/workflow_engine.py`
- `scripts/agent/workflow/tool_call_state_ops.py`
- `scripts/agent/workflow/state_store.py`
- `scripts/agent/workflow_engine_adapter.py`
- `tests/integration/test_replay_directive_across_restart.py`
- `docs/23_agent/agent_06_01_tool-execution-and-approval-execution.md`
- `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md`
- `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`

## Required Changes
- Record the scope decision.
- Implement the query for that scope, or remove the unreachable path.
- Add a test where the interrupted row belongs to a different task of the same session.

## Constraints
Replay must stay conservative: an unknown outcome is reported, never silently re-executed. With a wider scope, unconsumed `interrupted` retryable rows would produce a directive on every later turn, and a much later intentional identical call would reuse the old idempotency key; the design must bound both.

## Acceptance Criteria
- An interrupted call from the previous turn is reported at the next turn entry, or no document claims that it is.
- Rows of other sessions are not reported.

## Testing Expectations
Cross-task and restart integration tests; existing tool-call state tests.

## Documentation Impact
Align the execution, approval and dispatch pages with the decision.

## Out of Scope
MCP dedup store behavior and tool execution itself.

## Dependencies
Decide before wfref004. `mcpcallref012` (unwired reconcile path) concerns the same recovery feature.

## Unresolved Questions
Intended scope (session, resumed task, or none) and when a reported row stops being reported: Needs confirmation (owner decision).

## AI Implementation Instruction
Do not choose the scope on your own; obtain the decision first.

## Traceability
- **Workflow phase**: `python-code-review`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-003110
- **Related target files**: `scripts/agent/workflow/workflow_engine.py`, `scripts/agent/workflow/state_store.py`, `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md`, `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`, `scripts/agent/workflow/tool_call_state_ops.py`, `scripts/agent/workflow_engine_adapter.py`, `tests/integration/test_replay_directive_across_restart.py`, `docs/23_agent/agent_06_01_tool-execution-and-approval-execution.md`
