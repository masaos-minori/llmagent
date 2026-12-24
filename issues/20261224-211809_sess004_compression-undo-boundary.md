# Keep the undo boundary correct after history compression

## Priority
Medium

## Summary
Compression must not make turns that are still stored un-undoable.

## Background
Found in a review of the session and long-term memory implementation at HEAD `fb87250b3`.

- `Explicit in code`: the floor is set to `len(history)` after a rewrite (`scripts/agent/turn_persistence.py:346`), which counts ephemeral messages.
- `Explicit in code`: compression runs after the user message of the current turn is appended (`scripts/agent/workflow_engine_adapter.py:404`).
- `Operationally observed` (throwaway script): with two ephemeral messages, the turn after compression could not be undone.

## Problem
Ephemeral messages removed on the next turn shift the floor, and the running turn itself is inside the compressed snapshot, so neither can be undone.

## Reason for Change
`/undo` reports that nothing is undoable for turns the database still holds separately.

## Implementation Intent
Compute the floor from persisted messages only, and decide whether compression should run before the current user message is appended.

## Target Files or Areas
- `scripts/agent/turn_persistence.py`
- `scripts/agent/workflow_engine_adapter.py`
- `scripts/agent/conversation_state_manager.py`

## Required Changes
- Exclude ephemeral messages from the floor.
- Keep the current turn undoable after automatic compression, or document that it is not.

## Constraints
N/A: none beyond the existing architecture boundaries.

## Acceptance Criteria
- The turn following a compression can be undone when ephemeral messages were present.
- The behaviour for the turn that triggered compression is pinned by a test.

## Testing Expectations
A regression test that fails before the change and passes after it, against a temporary database; ruff, mypy, and the affected test packages pass.

## Documentation Impact
Update the undo boundary description in the agent data-layer documentation if behaviour changes.

## Out of Scope
Selection policy of which turns are compressed.

## Dependencies
N/A: none

## Unresolved Questions
Needs confirmation: whether the turn that triggers compression is meant to be undoable.

## AI Implementation Instruction
Verify the documented boundary rule before changing the order of operations.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-211809
- **Related target files**: `scripts/agent/turn_persistence.py`, `scripts/agent/workflow_engine_adapter.py`, `scripts/agent/conversation_state_manager.py`
