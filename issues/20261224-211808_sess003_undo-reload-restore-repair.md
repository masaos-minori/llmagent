# Apply session-restore repair when undo reloads history from the database

## Priority
High

## Summary
The `/undo` fallback reload must produce the same history that loading the session would produce.

## Background
Found in a review of the session and long-term memory implementation at HEAD `fb87250b3`.

- `Explicit in code`: when the deleted rows cannot be matched, undo calls `replace_history` with the raw rows from `fetch_messages` (`scripts/agent/services/undo_service.py:124`).
- `Explicit in code`: loading goes through `restore_session`, which adds the system prompt, repairs orphan tool calls, and computes the undo floor (`scripts/agent/services/session_restore.py:194`).
- `Operationally observed` (throwaway script): undo across an interrupted tool call reverted to raw rows with unpaired `tool_calls` and no system prompt.

## Problem
The reload path bypasses every restore step, and `undo_floor` is not recomputed.

## Reason for Change
Unpaired tool calls can make the next LLM request invalid (`Needs confirmation`), and the system prompt is lost.

## Implementation Intent
Reuse the restore path for the reload instead of a second, partial reconstruction.

## Target Files or Areas
- `scripts/agent/services/undo_service.py`
- `scripts/agent/services/session_restore.py`

## Required Changes
- Route the fallback reload through the restore logic without resetting unrelated runtime state.
- Add a test with an interrupted tool call in the loaded session.

## Constraints
N/A: none beyond the existing architecture boundaries.

## Acceptance Criteria
- After undo, history contains the system prompt and no unpaired tool calls.
- `undo_floor` matches the rebuilt history.

## Testing Expectations
A regression test that fails before the change and passes after it, against a temporary database; ruff, mypy, and the affected test packages pass.

## Documentation Impact
Not required unless the documented undo contract describes the reload.

## Out of Scope
The row-deletion semantics of undo.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Do not duplicate the repair code. Keep the clean-cut path unchanged.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-211808
- **Related target files**: `scripts/agent/services/undo_service.py`, `scripts/agent/services/session_restore.py`
