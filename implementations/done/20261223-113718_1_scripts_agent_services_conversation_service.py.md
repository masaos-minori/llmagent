## Goal
`clear_conversation()` without `new_session` resets the in-memory undo floor to zero, so a turn added after `/clear` can be undone (REQ-001, REQ-002, REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: `scripts/agent/services/conversation_service.py`.
- Out of scope: The persisted `sessions.undo_floor_message_id`, stored rows, compression, `/session load`.

## Assumptions
- `undo_last_turn` searches history indexes from `ctx.conv.undo_floor` upward and deletes only rows above the persisted boundary, so a zero in-memory floor cannot delete older rows (`scripts/agent/services/undo_service.py`).
- Plan order: sessref001 is implemented; sessref003 and sessref004 follow and edit `tests/agent/test_undo_db_memory_parity.py`, so the new case seeds rows with `save`, not `save_many`.

## Design decisions
- One assignment next to the history truncation, `ctx.conv.undo_floor = 0`.

## Alternatives considered
Rejected: also reset the persisted boundary (out of scope; REQ-003).

## Implementation
### Target file
`scripts/agent/services/conversation_service.py`

### Procedure
Set `ctx.conv.undo_floor = 0` right after `ctx.conv.history = ctx.conv.history[:1]` in the non-`new_session` path.

### Method
Edit `scripts/agent/services/conversation_service.py`.

### Details
Update the docstring sentence to say the in-memory undo floor is reset too; the persisted boundary is not touched.

### Companion test files
- `tests/agent/services/test_conversation_service.py`
  - Procedure: Add a case in `TestClearConversation` that starts with `ctx.conv.undo_floor = 4` and asserts `0` after `clear_conversation(ctx)`.
  - Validation: `uv run pytest tests/agent/services/test_conversation_service.py`: pass.
- `tests/agent/test_undo_db_memory_parity.py`
  - Procedure: Add an end-to-end case with the real session database: persisted rows and a non-zero floor, `clear_conversation`, a new turn saved and appended to history, `undo_last_turn` succeeds; earlier rows and the persisted boundary are unchanged; `/undo` with no new turn stays blocked.
  - Validation: `uv run pytest tests/agent/test_undo_db_memory_parity.py`: pass.

## Compatibility considerations
Only the in-memory floor after `/clear` changes; `new_session` is unchanged.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/services/test_conversation_service.py tests/agent/test_undo_db_memory_parity.py`: pass.
- `uv run mypy scripts/agent/services/conversation_service.py`: no issue.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-1`: the floor is zero after `/clear`.
- `AC-2`: a turn added after `/clear` can be undone and an empty `/undo` stays blocked.
- `AC-3`: the persisted boundary and rows are unchanged.

## Out of Scope
- The persisted `sessions.undo_floor_message_id`, stored rows, compression, `/session load`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-113906 | 20261223-113906 | Implemented; gates and tests/agent pass |
| 2 | Add or update tests per the companion test files | Completed | 20261223-113906 | 20261223-113906 | Implemented; gates and tests/agent pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-113906 | 20261223-113906 | Implemented; gates and tests/agent pass |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-001
- **Source issue**: issues/20261223-003101_sessref002_clear-resets-undo-floor.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-014510_sessref002_clear-resets-undo-floor.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-113718
- **Related target files**: `scripts/agent/services/conversation_service.py`, `tests/agent/services/test_conversation_service.py`, `tests/agent/test_undo_db_memory_parity.py`
