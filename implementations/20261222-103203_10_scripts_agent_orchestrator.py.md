## Goal
Pass the boundary to `execute_turn` instead of assigning it to the ambient `TurnState` field (`REQ-001`: no ambient hand-off; `REQ-002`: explicit parameter).

## Scope
**Release unit**: explicit-turn-boundary

## Assumptions
- Depends on `seq` 09 for the new `execute_turn` signature.
- `self._ctx.session.turn_boundary(self._ctx.conv)` never returns `None`; a degraded session raises before the boundary exists.

## Design decisions
- Delete `self._ctx.turn.persistence_boundary = boundary` and call `execute_turn(line, turn_started_at, format_session_id(...), boundary=boundary)`.
- The local `boundary: TurnPersistence | None = None` declaration stays, because the `except BaseException` branch tests it before the boundary exists.

## Alternatives considered
N/A: the Plan records the chosen design and the owner-decision recommendations (UNK-04, UNK-05); no further file-level alternative applies.

## Implementation
### Target file
`scripts/agent/orchestrator.py`

### Procedure
- Remove the assignment at `scripts/agent/orchestrator.py:193`.
- Add `boundary=boundary` to the `execute_turn` call (`:198-203`).

### Method
- Edit `Orchestrator._execute_turn` only.

### Details
- The `except BaseException` handling of `rollback_partial_turn` is unchanged.

## Compatibility considerations
N/A: this file is part of the release unit `explicit-turn-boundary` (or the additive Phase 1); callers, fixtures, and the generated reference change together, and no behavior of a successful turn changes.

## Security considerations
N/A: no input, path, or trust boundary changes; the persistence boundary keeps compensation and audit behavior unchanged.

## Rollback considerations
N/A: revert the commit; the release unit lands as one commit.

## Validation plan
- `uv run pytest tests/agent/test_orchestrator.py tests/agent/workflow/test_adapter_guards.py -q` after `seq` 20 and `seq` 25 land.
- mypy, ruff, fast gates.

## Completion criteria
- No assignment to the removed field remains; `execute_turn` receives the boundary.

## Out of Scope
- The test updates (`seq` 20, `seq` 25).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Pass the boundary to `execute_turn` and drop the assignment | Pending | — | — | |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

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
- **Requirement ID**: `REQ-001` (no ambient hand-off), `REQ-002` (explicit parameter)
- **Source issue**: issues/20261221-010541_replrev004_explicit-turn-persistence-boundary.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-101129_replrev004_explicit-turn-persistence-boundary.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-103203
- **Related target files**: `scripts/agent/orchestrator.py`
