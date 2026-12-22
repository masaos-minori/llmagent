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
| 1 | Pass the boundary to `execute_turn` and drop the assignment | Completed | 20261222-170500 | 20261222-170700 | Files: scripts/agent/orchestrator.py. Step 3a re-verify: the assignment was at :193 and the execute_turn call at :197-203 in the current tree; the assignment is removed and boundary=boundary added. The local boundary declaration (TurnPersistence-or-None) and the except BaseException branch are unchanged, as the procedure records. No persistence_boundary reference remains in the module. |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-170700 | 20261222-171556 | ruff format/check Pass. mypy over scripts/, tests/eventbus and tools now reports Success with no issues in 707 source files, so the whole production call chain compiles with the boundary as a parameter. Companion suites tests/agent/test_orchestrator.py and tests/agent/workflow/test_adapter_guards.py are updated by seq 20 and seq 25; the full suite and diff-cover run at the end of the release unit. End of release unit: filtered full suite rc=0, 20419 passed, 12 skipped; mypy clean over 707 source files; coverage diff-cover against origin/master 100% of 25 changed lines (fail-under 90 pass); run_validation_gates fast mode all Pass |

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
