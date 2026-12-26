# Keep the record of side effects when a turn is interrupted

## Priority
High

## Summary
Interrupting a turn after a side-effecting tool deletes its record, and an interrupted write can survive compensation.

## Background
`docs/23_agent/agent_04_01_state-and-persistence-state-model.md` keeps a turn that ran a side-effecting tool when it exceeds the context budget, and states that a whole turn commits or not.

## Problem
- Confirmed by reading code: `Orchestrator._execute_turn` in `scripts/agent/orchestrator.py` keeps a side-effecting turn only for the context-budget error. Its `except BaseException` branch calls `rollback_partial_turn` without checking the side-effect flag, so Ctrl-C removes the call and result of a completed delete or shell command.
- Confirmed by reading code: `turn_side_effect` is updated in `scripts/agent/workflow_engine_adapter.py` only after the execute stage returns. When the stage raises (cancel included), only `attempt_side_effect` is set, so a check of `turn_side_effect` alone would not work.
- Confirmed by reading code: on `asyncio.CancelledError`, `execute_all_tool_calls` in `scripts/agent/tool_runner.py` skips round completion, so results already collected are not persisted and declared calls stay unanswered in live history. `docs/23_agent/agent_06_01_tool-execution-and-approval-execution.md` documents this exception.
- Confirmed (reproduced on `TurnPersistence` with a delayed repository): `scripts/agent/turn_persistence.py` marks the turn committed only after the worker thread returns, so a cancel during the first write leaves an uncompensated row.
- Confirmed by reading code: user, tool call, tool result, and final answer commit in separate transactions, so a killed process leaves a partial turn, contrary to the all-or-nothing statement in agent_04_01.

## Reason for Change
Found by a review of session and long-term memory handling on 2026-12-26 (commit 8cc85d860). The behavior affects data integrity, security, or correctness of what the agent remembers and sends to the model.

## Implementation Intent
Apply one rule to every abort path: keep rows of turns with side effects and mark unanswered calls as outcome unknown. Wait for in-flight writes before compensating.

## Target Files or Areas
- `scripts/agent/orchestrator.py`
- `scripts/agent/turn_persistence.py`
- `scripts/agent/tool_runner.py`
- `scripts/agent/workflow_engine_adapter.py`

## Required Changes
- Check `turn_side_effect` on the interrupt path.
- Shield the write and compensate after it finishes.
- Either persist turn start and completion markers or narrow the documented guarantee.

## Constraints
History sent to the model must keep call and result pairing valid.

## Acceptance Criteria
- Interrupting after a side-effecting tool keeps its call and result.
- Cancelling during a write leaves no orphan row.

## Testing Expectations
Tests through the orchestrator for cancel at each write point.

## Documentation Impact
agent_04_01 and the tool execution document agent_06_01.

## Out of Scope
Reverting side effects on disk.

## Dependencies
N/A: none

## Unresolved Questions
- Whether partial turns after a crash should be kept or removed at load. The Plan records the recommended option (keep, narrow the documented guarantee).

## AI Implementation Instruction
Re-verify each claim in Problem against current source before changing anything. Keep the change within the responsibility named here, add a regression test for each fixed behavior, and stop and report when a design decision in Unresolved Questions is not settled.

## Verification Results
Verified on 2026-12-26 at commit 20d0bf433.
- All claims hold.
- Added: the side-effect flag is not propagated on a raising stage.
- Added: a cancelled tool round persists no result rows, so keeping the turn also needs round completion on cancel.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261226-152538
- **Related target files**: `scripts/agent/orchestrator.py`, `scripts/agent/turn_persistence.py`, `scripts/agent/workflow_engine_adapter.py`
