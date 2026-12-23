# Reset the in-memory undo floor when `/clear` truncates the history

## Priority
Medium

## Summary
`/clear` truncates the history but keeps `ctx.conv.undo_floor`, so `/undo` refuses new turns after a compression followed by `/clear`.

## Background
`docs/23_agent/agent_04_02_state-and-persistence-history-compression.md` states that `/clear` resets the in-memory undo floor to zero while the persisted boundary is unchanged. `plans/done/20261014-214826_plan.md` (REQ-003) required it and marked it completed.

Verification 2026-12-23: **Confirmed**.
- `clear_conversation()` has no `undo_floor` assignment, and `git log -S"undo_floor"` on that file is empty: REQ-003 of the plan was marked completed but this half was never implemented. `/clear new` is correct (`SessionTransitionService._commit_clear` sets 0).
- `undo_service.undo_last_turn` searches `range(len(history) - 1, undo_floor - 1, -1)`, so turns below a stale floor are invisible.
- Matching after the fix is safe: rows written after `/clear` have `message_id` above the persisted `sessions.undo_floor_message_id`, so the DB delete returns only the new turn and it matches the memory tail. With no new turn the history holds only the system message and `/undo` stays blocked.
- Priority lowered to Medium: a recoverable availability defect of `/undo`, no data loss.

## Problem
`clear_conversation()` in `scripts/agent/services/conversation_service.py` truncates `ctx.conv.history` to the system message and resets statistics only (Explicit in code). `undo_floor` is an index into the history; compression sets it to the compressed history length, and `undo_service` only searches indexes from the floor upward. After `/clear`, new turns sit below the stale floor and `/undo` reports that nothing can be undone.

## Reason for Change
Documented behavior is not implemented and `/undo` fails for legitimate new turns.

## Implementation Intent
Reset the in-memory floor together with the history truncation.

## Target Files or Areas
- `scripts/agent/services/conversation_service.py`
- `tests/agent/services/test_conversation_service.py`

## Required Changes
- Set `ctx.conv.undo_floor` to zero in the non-`new_session` path of `clear_conversation()`.
- Add a test: non-zero floor, `/clear`, append a turn, `/undo` succeeds.

## Constraints
The persisted `sessions.undo_floor_message_id` and stored rows must not change (documented behavior).

## Acceptance Criteria
- After `/clear`, `ctx.conv.undo_floor` is zero.
- A turn added after `/clear` can be undone.
- Persisted boundary and rows are unchanged.

## Testing Expectations
Unit test in the conversation service tests plus the existing undo parity tests.

## Documentation Impact
None expected; `agent_04_02` already states the intended behavior.

## Out of Scope
Compression, `/session load`, and database deletion behavior.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Make the one-line state reset and prove the end-to-end `/undo` case with a test.

## Traceability
- **Workflow phase**: `python-code-review`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-003101
- **Related target files**: `scripts/agent/services/conversation_service.py`, `tests/agent/services/test_conversation_service.py`
