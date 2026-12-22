## Goal
Add the shared commit helper `commit_compressed_history` (new) and word AC-001 so it names the `/compact` command path (`REQ-001`: one commit helper; `REQ-003`: AC-001 wording).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Plan UNK-05 recommendation applies: a module-level function over `boundary.replace_messages`, not a boundary method, so existing stand-in boundaries keep working.
- The undo floor stays `len(history)` after the commit (`REQ-006`); the repository still owns `sessions.undo_floor_message_id`.

## Design decisions
- The helper does only two things in order: await `boundary.replace_messages(history)` and set `conv.undo_floor = len(history)`; it never swaps history and never catches the boundary's `ConversationPersistenceError`.
- The boundary's own compensation, image restore, and degradation (`_fail_from_error`) are reused unchanged (`REQ-005`).

## Alternatives considered
N/A: the Plan records the chosen design and the owner-decision recommendations (UNK-03, UNK-04, UNK-05); no further file-level alternative applies.

## Implementation
### Target file
`scripts/agent/turn_persistence.py`

### Procedure
- Add `async def commit_compressed_history(boundary: TurnPersistence, conv: ConversationState, history: list[LLMMessage]) -> None:` (new) with a one-line docstring `Persist a compressed history snapshot through the boundary, then set the memory undo floor.`
- Reword the module docstring sentence at `:16-17`: no turn-path component, and no `/compact` command path, may call `ctx.session.save*` or the session's `replace_messages` directly (AC-001); the command reaches the boundary through `AgentSession.turn_boundary` and `commit_compressed_history` (new).

### Method
- Edit the module docstring (`scripts/agent/turn_persistence.py:12-17`) and add the function at module level after the classes; `ConversationState` and `LLMMessage` are already imported for typing.

### Details
- If the module defines `__all__`, add the new name.
- The module is 15246 B against the 32768 B gate.

### Companion test files
- `tests/agent/test_turn_persistence.py`
  - Procedure: Add `test_commit_compressed_history_sets_undo_floor_after_write` (new): with the module's real-session boundary helper, call the function and assert `conv.undo_floor == len(history)` and the stored `sessions.undo_floor_message_id` follows. Add `test_commit_compressed_history_keeps_the_floor_when_the_write_fails` (new): patch `SessionMessageRepository.replace_messages` to raise `sqlite3.OperationalError`, expect `ConversationPersistenceError`, and assert `conv.undo_floor` equals its pre-call value and `conv.history` equals the boundary snapshot.
  - Validation: `uv run pytest tests/agent/test_turn_persistence.py -q`.

## Compatibility considerations
N/A: no behavior of a successful turn or a successful `/compact` changes; only `/compact` failure handling and its in-memory swap change, as recorded in the Plan.

## Security considerations
N/A: no input, path, or trust boundary changes; compensation and audit behavior of the boundary stay unchanged.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_turn_persistence.py -q`
- `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `uv run ruff check scripts/agent/turn_persistence.py`, fast gates; diff-scoped coverage `--fail-under=90`.

## Completion criteria
- `commit_compressed_history` (new) exists with the stated behavior and tests; AC-001 names the command path.

## Out of Scope
- The two callers (`seq` 06, 07); regenerating the reference (`seq` 03, 04).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the helper and the AC-001 wording | Completed | 20261222-165423 | 20261222-165423 |  |
| 2 | Add the helper tests | Completed | 20261222-165423 | 20261222-165423 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-165423 | 20261222-165423 | gates pass; mypy clean; lint-imports 10 kept; tests/agent 5969 passed; diff-cover 100% on changed scripts |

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
- **Requirement ID**: `REQ-001` (one helper), `REQ-002` (failure keeps the floor), `REQ-003` (AC-001 wording)
- **Source issue**: issues/20261221-010542_replrev005_compressed-history-owner-split.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-101918_replrev005_compressed-history-owner-split.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-104159
- **Related target files**: `scripts/agent/turn_persistence.py`, `tests/agent/test_turn_persistence.py`
