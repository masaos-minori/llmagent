# Remove the `save_many` write path that production turns do not use

## Priority
Low

## Summary
`TurnPersistence.save_many` has no production caller, and the only production use of the session-level `save_many` is a call with an empty list.

## Background
Verification 2026-12-23: **Confirmed** (with target and test corrections).
- `rg` over `scripts/`, `deploy/`, `tools/` finds no production caller of `TurnPersistence.save_many`; the only call of the facade is `save_many([])` in `tool_runner.py`, which returns 0 in the repository before any counter, log, strict-mode raise or connection, so removing it changes no behavior.
- No done issue or plan decided to keep the method: `sessrev002` only unified row building, and `cliplc010` only added the row count.
- `docs/23_agent/agent_09_01_data-layer-session-db.md` does not mention `save_many` and is removed from the targets.

## Problem
Turn writers use `save` and `save_phase_grouped` on the turn boundary (Explicit in code). `AgentSession.save_many` and `SessionMessageRepository.save_many` are reached only by `TurnPersistence.save_many` and by `ctx.session.save_many([])` in `scripts/agent/tool_runner.py` (`execute_all_tool_calls`, when there are no tool calls), which writes nothing and bypasses the turn boundary.

## Reason for Change
A third write path with its own failure handling must be maintained and reasoned about although nothing uses it.

## Implementation Intent
Decide whether `save_many` is an intended API; if not, remove it at all three layers and move the tests to the live write methods.

## Target Files or Areas
- `scripts/agent/turn_persistence.py`
- `scripts/agent/session.py`
- `scripts/agent/session_message_repo.py`
- `scripts/agent/tool_runner.py`
- `scripts/agent/tool_round_completion.py`
- `tests/agent/test_session_message_repo.py`
- `tests/agent/test_agent_session.py`
- `tests/agent/test_turn_persistence.py`
- `tests/agent/test_undo_db_memory_parity.py`
- `tests/agent/test_regression_undo_artifact.py`
- `tests/agent/test_tool_runner.py`
- `tests/agent/test_tool_round_completion.py`
- `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`

## Required Changes
- Remove the no-op `save_many([])` call.
- Remove `save_many` from the boundary, facade and repository, or record why it is kept.
- Port coverage that exercises shared behavior (role guard, ephemeral filter, transaction) to the remaining methods.
- Update docstrings and docs that describe `save_many`.

- Update `test_no_tool_calls_does_nothing` (`test_tool_runner.py`), which asserts `save_many([])` is called, and `test_no_standalone_save_many_commit` (`test_tool_round_completion.py`), whose `assert_not_called` would pass vacuously after removal.
- Fix the `save_many()` wording in the `tool_round_completion.py` module docstring, the `tool_runner.py` docstring near line 454 and the `replace_messages`/`save_phase_grouped` docstrings of the repository; remove the unused `boundary.save_many` mocks in tests.

## Constraints
The role guard and row construction must keep a single owner in `SessionMessageRepository` (`sessrev002`, done).

## Acceptance Criteria
- `rg -n "save_many" scripts tests docs/23_agent` returns no match (except historical text), or a recorded keep decision exists.
- Role-guard, ephemeral-filter, strict-mode and no-session coverage is not reduced.

## Testing Expectations
Session repository, turn persistence, undo parity and session tests (many of them call `save_many` directly).

## Documentation Impact
Remove or update the `save_many` statements.

## Out of Scope
Tool execution behavior; `save` and `save_phase_grouped`.

## Dependencies
N/A: none. Shares `session.py` with sessref001 and `session_message_repo.py` with sessref004; no required order.

## Unresolved Questions
Whether a bulk write API is wanted for future use: owner decision.

## AI Implementation Instruction
Re-run the call-site search across scripts and tests before deleting. Do not drop a test without moving what it verifies.

## Traceability
- **Workflow phase**: `python-code-review`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-003102
- **Related target files**: `scripts/agent/turn_persistence.py`, `scripts/agent/session.py`, `scripts/agent/session_message_repo.py`, `scripts/agent/tool_runner.py`, `scripts/agent/tool_round_completion.py`, `tests/agent/test_session_message_repo.py`, `tests/agent/test_agent_session.py`, `tests/agent/test_turn_persistence.py`, `tests/agent/test_undo_db_memory_parity.py`, `tests/agent/test_regression_undo_artifact.py`, `tests/agent/test_tool_runner.py`, `tests/agent/test_tool_round_completion.py`, `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`
