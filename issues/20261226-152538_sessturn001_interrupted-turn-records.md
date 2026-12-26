# Keep the record of side effects when a turn is interrupted

## Priority
High

## Summary
Interrupting a turn after a side-effecting tool deletes its record, and an interrupted write can survive compensation.

## Background
`docs/23_agent/agent_04_01_state-and-persistence-state-model.md` keeps a turn that ran a side-effecting tool when it exceeds the context budget, and states that a whole turn commits or not.

## Problem
- Confirmed by reading code: `scripts/agent/orchestrator.py` keeps such a turn only for the budget error; its `except BaseException` branch rolls back without checking `turn_side_effect`, so Ctrl-C removes the call and result of a completed delete or shell command. The boundary rollback was reproduced; the orchestrator path was not run.
- Reproduced with an injected delay: `scripts/agent/turn_persistence.py` sets its committed flag only after the worker thread returns, so a cancel during the first write leaves the row uncompensated.
- Confirmed by reading code: user, tool call, tool result, and final answer commit separately, so a killed process leaves a partial turn, contrary to the all-or-nothing statement.

## Reason for Change
Found by a review of session and long-term memory handling on 2026-12-26 (commit 8cc85d860). The behavior affects data integrity, security, or correctness of what the agent remembers and sends to the model.

## Implementation Intent
Apply one rule to every abort path: keep rows of turns with side effects and mark unanswered calls as outcome unknown. Wait for in-flight writes before compensating.

## Target Files or Areas
- `scripts/agent/orchestrator.py`
- `scripts/agent/turn_persistence.py`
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
- Whether partial turns after a crash should be kept or removed at load: 不明.

## AI Implementation Instruction
Re-verify each claim in Problem against current source before changing anything. Keep the change within the responsibility named here, add a regression test for each fixed behavior, and stop and report when a design decision in Unresolved Questions is not settled.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261226-152538
- **Related target files**: `scripts/agent/orchestrator.py`, `scripts/agent/turn_persistence.py`, `scripts/agent/workflow_engine_adapter.py`
