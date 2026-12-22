## Goal
Carry the turn boundary through `LlmTurnExecutor.handle_llm_turn` to `runner.run` (`REQ-002`: explicit parameter).

## Scope
**Release unit**: explicit-turn-boundary

## Assumptions
- The only caller is `WorkflowEngineAdapter._run_execute_attempt` (`scripts/agent/workflow_engine_adapter.py:401`), changed in `seq` 09.

## Design decisions
- Add required keyword-only `boundary: TurnPersistence` after `control_message`; pass `boundary=boundary` to `runner.run(...)`.

## Alternatives considered
N/A: the Plan records the chosen design and the owner-decision recommendations (UNK-04, UNK-05); no further file-level alternative applies.

## Implementation
### Target file
`scripts/agent/llm_turn_executor.py`

### Procedure
- Edit `handle_llm_turn` (`scripts/agent/llm_turn_executor.py:76-96`) and the `runner.run` call (`:102`); add the `TYPE_CHECKING` import.

### Method
- The guard construction and error callbacks are untouched.

### Details
- Update the docstring with one sentence naming the parameter.

### Companion test files
- `tests/agent/test_llm_turn_executor.py`
  - Procedure: Pass `boundary=` to every `handle_llm_turn` call (`:44` `:81` and the others) and assert it reaches `runner.run`.
  - Validation: `uv run pytest tests/agent/test_llm_turn_executor.py -q`.

## Compatibility considerations
N/A: this file is part of the release unit `explicit-turn-boundary` (or the additive Phase 1); callers, fixtures, and the generated reference change together, and no behavior of a successful turn changes.

## Security considerations
N/A: no input, path, or trust boundary changes; the persistence boundary keeps compensation and audit behavior unchanged.

## Rollback considerations
N/A: revert the commit; the release unit lands as one commit.

## Validation plan
- `uv run pytest tests/agent/test_llm_turn_executor.py -q` after `seq` 07 lands.
- mypy, ruff, fast gates.

## Completion criteria
- `handle_llm_turn` requires `boundary` and forwards it; the companion suite asserts the forwarding.

## Out of Scope
- The adapter (`seq` 09).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Change `handle_llm_turn` to take and forward the boundary | Pending | — | — | |
| 2 | Update the companion test | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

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
- **Requirement ID**: `REQ-002` (explicit parameter)
- **Source issue**: issues/20261221-010541_replrev004_explicit-turn-persistence-boundary.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-101129_replrev004_explicit-turn-persistence-boundary.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-103203
- **Related target files**: `scripts/agent/llm_turn_executor.py`, `tests/agent/test_llm_turn_executor.py`
