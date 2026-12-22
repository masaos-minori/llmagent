## Goal
Make `LLMTurnRunner.run` take the turn boundary as a required parameter, forward it to `execute_all_tool_calls`, and drop its assert (`REQ-002`; `REQ-003`).

## Scope
**Release unit**: explicit-turn-boundary

## Assumptions
- The only caller is `LlmTurnExecutor.handle_llm_turn` (`scripts/agent/llm_turn_executor.py:102`), changed in `seq` 08.
- The assistant-message save and the tool round both use the same parameter.

## Design decisions
- Add required keyword-only `boundary: TurnPersistence` after `control_message`; replace `ctx.turn.persistence_boundary` and the assert with it; pass `boundary=boundary` to `execute_all_tool_calls(...)` (`:166`).

## Alternatives considered
N/A: the Plan records the chosen design and the owner-decision recommendations (UNK-04, UNK-05); no further file-level alternative applies.

## Implementation
### Target file
`scripts/agent/llm_turn_runner.py`

### Procedure
- Edit the `run` signature (`scripts/agent/llm_turn_runner.py:102-110`), delete `:157-158`, and add the keyword to the call at `:166`.

### Method
- Keep `_handle_llm_error` and the guard handling untouched.

### Details
- No other module-level reads of the field exist in this file.

### Companion test files
- `tests/agent/test_llm_turn_runner.py`
  - Procedure: Replace the fixture assignment and the assertions through the field (`:73` `:82` `:552` `:897`) by the `boundary=` argument of `run`.
  - Validation: `uv run pytest tests/agent/test_llm_turn_runner.py tests/agent/test_llm_partial_completion.py -q`.

## Compatibility considerations
N/A: this file is part of the release unit `explicit-turn-boundary` (or the additive Phase 1); callers, fixtures, and the generated reference change together, and no behavior of a successful turn changes.

## Security considerations
N/A: no input, path, or trust boundary changes; the persistence boundary keeps compensation and audit behavior unchanged.

## Rollback considerations
N/A: revert the commit; the release unit lands as one commit.

## Validation plan
- `uv run pytest tests/agent/test_llm_turn_runner.py tests/agent/test_llm_partial_completion.py -q` after `seq` 06 and `seq` 08 land.
- mypy, ruff, fast gates.

## Completion criteria
- `run` requires `boundary`, has no assert, and forwards it; the companion suite passes.

## Out of Scope
- The executor (`seq` 08).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Change `run` to take the boundary, forward it, and drop the assert | Completed | 20261222-164053 | 20261222-164900 | Files: scripts/agent/llm_turn_runner.py. run() gained keyword-only boundary: TurnPersistence after control_message; the ctx.turn.persistence_boundary read and its assert (now :157-158 in the pre-edit file) are gone; boundary=boundary added to the execute_all_tool_calls call. TYPE_CHECKING import added. |
| 2 | Update the companion test | Completed | — | 20261222-164900 | Files: tests/agent/test_llm_turn_runner.py (fixture handle ctx.boundary, 18 run() calls pass boundary=runner._ctx.boundary, the compensation test passes the real boundary=boundary, field assertion at :552 now reads runner._ctx.boundary); tests/agent/test_tool_loop_guard_wiring.py (fixture handle, 2 execute_all_tool_calls and 3 runner.run() calls pass boundary=ctx.boundary, new assertion that the runner forwards its boundary); tests/integration/test_rag_turn_integration.py (fixture handle, 5 runner.run() calls pass boundary=ctx.boundary). The wiring and rag companion suites were listed under seq 06 and are recorded there too: their only persistence_boundary references were runner-side fixture assignments. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-164900 | 20261222-171556 | ruff format/check Pass on the four changed files. Targeted run: 81 passed on tests/agent/test_llm_turn_runner.py, tests/agent/test_llm_partial_completion.py, tests/agent/test_tool_loop_guard_wiring.py, tests/integration/test_rag_turn_integration.py. mypy still reports the caller gap at llm_turn_executor.py:102 (closed by seq 08) plus workflow_engine_adapter.py:359-360 (seq 09). Full validation deferred to the end of the release unit. End of release unit: filtered full suite rc=0, 20419 passed, 12 skipped; mypy clean over 707 source files; coverage diff-cover against origin/master 100% of 25 changed lines (fail-under 90 pass); run_validation_gates fast mode all Pass |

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
- **Requirement ID**: `REQ-002` (explicit parameter), `REQ-003` (no assert)
- **Source issue**: issues/20261221-010541_replrev004_explicit-turn-persistence-boundary.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-101129_replrev004_explicit-turn-persistence-boundary.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-103203
- **Related target files**: `scripts/agent/llm_turn_runner.py`, `tests/agent/test_llm_turn_runner.py`
