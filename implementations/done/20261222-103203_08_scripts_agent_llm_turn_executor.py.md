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
| 1 | Change `handle_llm_turn` to take and forward the boundary | Completed | 20261222-165000 | 20261222-165400 | Files: scripts/agent/llm_turn_executor.py. handle_llm_turn gained keyword-only boundary: TurnPersistence after control_message and passes boundary=boundary to runner.run(); TYPE_CHECKING import and one docstring sentence added. Sole production caller is workflow_engine_adapter.py:413 in the current tree (seq 09). |
| 2 | Update the companion test | Completed | — | 20261222-165400 | Files: tests/agent/test_llm_turn_executor.py. Module-level _BOUNDARY stand-in added; all five handle_llm_turn calls pass boundary=_BOUNDARY; new TestBoundaryForwarding asserts runner.run received the same object (17 passed). |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-165400 | 20261222-171556 | ruff format/check Pass on both files. Targeted run: 17 passed on tests/agent/test_llm_turn_executor.py. mypy still reports the caller gaps at workflow_engine_adapter.py:359-360 and :413 (closed by seq 09); tests/agent/test_orchestrator.py and tests/integration/test_orchestrator_integration.py handle_llm_turn calls are updated by seq 09-10/20. Full validation deferred to the end of the release unit. End of release unit: filtered full suite rc=0, 20419 passed, 12 skipped; mypy clean over 707 source files; coverage diff-cover against origin/master 100% of 25 changed lines (fail-under 90 pass); run_validation_gates fast mode all Pass |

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
