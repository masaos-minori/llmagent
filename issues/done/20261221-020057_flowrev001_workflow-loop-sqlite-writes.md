# Decide whether workflow turn-path SQLite writes leave the event loop

## Priority
Medium

## Summary
Workflow task-status, attempt, artifact, and tool-call-state writes run synchronously on the event loop during every turn, against the documented DB threading boundary. `StateStore` holds one long-lived connection opened once. The same posture question extends to the tool loop's audit appends (`record_tool_intent`, `record_tool_exec`, the round record), which block on the audit Writer socket on the loop with a 5 s timeout. Make an explicit, recorded decision: offload the turn-path `StateStore` and audit-append calls, or record them as authorized event-loop exceptions with their justifications.

## Background
`docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md` "Threading boundary" states "The event loop never executes turn-path SQLite calls." The workflow path does: `WorkflowEngine.run` and `_run_stage` are `async def` and call `StateStore.update_task_status`, `begin_stage_if_new`, `finish_attempt`, and `record_artifact` synchronously; `WorkflowEngineAdapter._init_workflow_task`, `_record_exit_status`, and `_run_turn_entry` do the same; `tool_runner._record_pending_state` and `_finalize_state` call `recorder.record_tool_call` (the `StateStore`) synchronously on the loop. Sibling turn-path modules honor the boundary: `turn_persistence.py`, `tool_run_recorder.py`, `llm_turn_runner.py`, `tool_loop_guard.py` offload via `asyncio.to_thread`; `tool_result_audit.py` offloads only its transport-failure diagnostics write (`record_transport_failure`) — its audit appends `record_tool_intent` and `record_tool_exec`, and `tool_runner`'s `_record_round_exec` round record, are synchronous `def` called without `await` from the async tool loop. Those reach `tool_audit.append_event` → the `AuditClient`'s `SocketWriter`, whose `_send_receive` blocks on `sendall` plus `recv_frame` with `DEFAULT_REQUEST_TIMEOUT_SECONDS = 5.0`. `config/agent.toml` sets `sqlite_busy_timeout_ms = 30000` and `scripts/db/helper.py` applies `PRAGMA busy_timeout` on every open, so a contended `workflow.sqlite` write can stall the loop up to 30 s and a slow audit Writer up to 5 s per append. `StateStore` holds one `SQLiteHelper` opened once in its constructor with default `check_same_thread=True`, so a naive `to_thread` offload of its calls would raise `sqlite3.ProgrammingError`. `issues/done/20260930-161945_async001_startup_validation_blocking_sync_io_in_async_context.md` fixed only the startup path; no issue or plan targets the workflow engine/adapter or tool-loop append path.

## Problem
A contended `workflow.sqlite` write freezes the REPL, background tasks, health checks, and shutdown handling for up to the busy timeout, and a slow or congested audit Writer stalls the loop up to 5 s per append — up to 2N+1 blocking round-trips per tool round (intent, completion, and round records). The shipped code contradicts the threading contract an operator or maintainer models from db_04. Whether this is drift or an unstated exception is currently undecidable from the repository.

## Reason for Change
The boundary is a documented repository rule, the deviation covers every workflow turn, and the fix route has two very different shapes (thread offload with connection redesign vs a documented exception); the decision must be recorded before any implementation.

## Implementation Intent
A decision first, recorded in db_04 (and cited from `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md`), covering both loop-blocking turn-path I/O families named in Background: (A) offload — turn-path `StateStore` calls and tool-loop audit appends execute via `asyncio.to_thread`, which requires the `StateStore` connection shape to change (per-call short-lived connections per the db_04 default rule, or `check_same_thread=False` with sequential-only use per the db_04 exception rule) and a stated socket-connection model for `SocketWriter` (its `_send_receive` serializes send/recv on one held socket); or (B) exception — record `workflow.sqlite` writes and the audit appends as authorized event-loop exceptions with their justifications (single process, single writer, short transactions / fail-closed audit ordering), and state the risk accepted. Then execute the chosen route end to end for the cited call sites.

## Target Files or Areas
- `scripts/agent/workflow/state_store.py` (connection shape)
- `scripts/agent/workflow/workflow_engine.py`, `scripts/agent/workflow_engine_adapter.py`, `scripts/agent/tool_runner.py` (`_record_pending_state`, `_finalize_state`, `_record_round_exec`, caller side)
- `scripts/agent/tool_result_audit.py` (`record_tool_intent`, `record_tool_exec`), `scripts/agent/tool_audit.py` (`append_event`), `scripts/audit_store/socket_writer.py` (connection model under route A)
- `docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md` (boundary record)
- `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` (citation)

## Required Changes
- A recorded decision naming route A or B with its justification, for both the `StateStore` writes and the tool-loop audit appends.
- Route A: turn-path `StateStore` writes off the loop with the connection shape the db_04 rule permits; within-turn write ordering preserved (sequential awaits); audit appends offloaded with a stated `SocketWriter` connection model.
- Route B: db_04 states the authorized exceptions and their conditions; the workflow docs cite them; the code keeps its current shape knowingly.

## Constraints
- No cross-thread reuse of a `check_same_thread=True` connection under any route.
- `StateStore.interrupt_when` and recovery paths must stay consistent with the chosen connection shape.
- Ordering guarantees the adapter relies on (`_record_exit_status` after engine completion) must not invert.

## Acceptance Criteria
- db_04 and the shipped workflow path agree: either the loop makes no turn-path workflow SQLite calls, or the exception is recorded with its conditions.
- Under route A, a targeted test (or a probe) shows the event loop keeps running while a `workflow.sqlite` write is held busy.
- Targeted workflow tests (`tests/agent/workflow`) pass.

## Testing Expectations
Targeted pytest on `tests/agent/workflow` plus the adapter tests; for route A, add a contention probe test asserting loop responsiveness during a held write. No full-suite run in this issue.

## Documentation Impact
Required: db_04's Threading boundary section is updated to match the decision, and `agent_03_03` cites it. Follow `skills/DESIGN.md` Docs content policy: state the rule and its exception conditions, not per-call plumbing.

## Out of Scope
MCP-server-side SQLite threading; the session/turn persistence boundary already offloaded; SQLite busy-timeout value tuning.

## Dependencies
- `issues/done/20260930-161945_async001_startup_validation_blocking_sync_io_in_async_context.md` (landed) — the nearest precedent, startup-only.
- `docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md` — the contract being violated or amended.

## Unresolved Questions
- Whether real `workflow.sqlite` contention exists in this deployment (single-process owner assumption) — decides the risk weight of route B (`Needs confirmation`, owner decision).
- `SocketWriter` holds one socket and serializes send/recv in `_send_receive`; if route A offloads audit appends via `asyncio.to_thread`, whether worker threads may share that socket or the client needs a per-call connection model (`Needs confirmation`, design decision under ADR-018's Writer boundary).
- `state_store.py`'s package-internal import style (`from agent.workflow import attempt_ops` while `__init__` imports `state_store`): treated as intentional unless the owner wants direct submodule imports.

## AI Implementation Instruction
Write the decision record first and stop for owner confirmation before code changes. Do not mix routes: if route A is chosen, convert every cited call site; if route B, change no production code beyond what the recorded exception requires.

## Traceability
- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-020057
- **Related target files**: `scripts/agent/workflow/state_store.py`, `scripts/agent/workflow/workflow_engine.py`, `scripts/agent/workflow_engine_adapter.py`, `scripts/agent/tool_runner.py`, `scripts/agent/tool_result_audit.py`, `scripts/agent/tool_audit.py`, `docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md`
