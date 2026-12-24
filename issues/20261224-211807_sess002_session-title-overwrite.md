# Do not overwrite an existing session title on the first turn after load or clear

## Priority
High

## Summary
Automatic title generation must run only for a session that has no title.

## Background
Found in a review of the session and long-term memory implementation at HEAD `fb87250b3`.

- `Explicit in code`: the title task starts whenever `stat_turns == 1` (`scripts/agent/conversation_state_manager.py:95`).
- `Explicit in code`: session transitions reset the counters (`scripts/agent/session_lifecycle.py:23`), and `set_title` writes unconditionally (`scripts/agent/session.py:274`).

## Problem
After `/session load` or `/clear`, the next user message is treated as the first turn and replaces the stored title, including one the user set with rename.

## Reason for Change
User-entered data is lost without any notice.

## Implementation Intent
Base the decision on the persisted title, not on the in-memory turn counter.

## Target Files or Areas
- `scripts/agent/conversation_state_manager.py`
- `scripts/agent/session.py`
- `scripts/agent/session_store_repo.py`
- `scripts/agent/services/session_title.py`

## Required Changes
- Generate a title only when the stored title is empty.
- Decide how the `(New Session)` placeholder written by the conversation service is treated, and pin it by test.

## Constraints
N/A: none beyond the existing architecture boundaries.

## Acceptance Criteria
- Loading a titled session and sending a message keeps its title.
- A renamed title survives load.
- A new untitled session still receives a generated title.

## Testing Expectations
A regression test that fails before the change and passes after it, against a temporary database; ruff, mypy, and the affected test packages pass.

## Documentation Impact
Update the session command documentation if it describes title generation.

## Out of Scope
The title prompt and generation model.

## Dependencies
N/A: none

## Unresolved Questions
Needs confirmation: whether the `(New Session)` placeholder should be replaced by a generated title.

## AI Implementation Instruction
Do not change rename behaviour. Keep the change to the decision of when to generate.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-211807
- **Related target files**: `scripts/agent/conversation_state_manager.py`, `scripts/agent/session.py`, `scripts/agent/session_store_repo.py`, `scripts/agent/services/session_title.py`
