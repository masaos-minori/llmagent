## Goal
Make `WorkflowEngineAdapter.execute_turn` take the turn boundary, thread it through the private turn helpers to the manager calls, the executor, and the final save, and retire `TurnBoundaryMissingError` (`REQ-002`; `REQ-003`).

## Scope
**Release unit**: explicit-turn-boundary

## Assumptions
- Depends on `seq` 04, 07, and 08 for the callee signatures; the caller is the orchestrator (`seq` 10).
- `engine.run` invokes closures (`execute_fn`), so the boundary reaches `_run_execute_attempt` by closure capture of the `execute_turn` parameter.
- Overlap (Plan Assumptions): flowrev001 and flowrev002 edit `execute_turn` and `_run_turn_entry`; later edits use the `boundary` keyword.

## Design decisions
- `execute_turn(self, line, turn_started_at, session_id, existing_task_id=None, *, boundary)`; the three private helpers take `*, boundary` too.
- The `boundary is None` check and the exception disappear because the parameter is required; `session.turn_boundary()` raising on a degraded session is the single remaining turn-entry failure.

## Alternatives considered
N/A: the Plan records the chosen design and the owner-decision recommendations (UNK-04, UNK-05); no further file-level alternative applies.

## Implementation
### Target file
`scripts/agent/workflow_engine_adapter.py`

### Procedure
- Add the `boundary` parameter to `execute_turn` (`:116-121`), `_run_turn_entry` (`:206`), `_prepare_turn_input` (`:334`), and `_run_execute_attempt` (`:350`), and pass it at their call sites (`:153` `:176` `:224`).
- In `_prepare_turn_input` pass `boundary=boundary` to `append_user_message` and `handle_history_compression` (`:347-348`); in `_run_execute_attempt` pass it to `handle_llm_turn` (`:401`) and use it for `boundary.save("assistant", answer)` in place of the field read at `:423`.
- Delete the `if boundary is None` block and the class `TurnBoundaryMissingError` (`:50`).

### Method
- Edit `scripts/agent/workflow_engine_adapter.py` at the lines above; remove any now-unused import.

### Details
- `TurnPersistence` is imported under `TYPE_CHECKING`; nothing else reads `ctx.turn.persistence_boundary` in this file afterwards.

### Companion test files
- `tests/agent/workflow/test_no_workflow_bypass.py`
  - Procedure: Pass `boundary=` in the two `execute_turn` calls (`:149` `:162`), add the keyword to the stub manager methods (`:90` `:93`), and re-run the ADR-001 INV-02 scan at `:31` (the `handle_llm_turn` allow-list entry stays valid).
  - Validation: `uv run pytest tests/agent/workflow/test_no_workflow_bypass.py -q`.
- `tests/integration/test_orchestrator_integration.py`
  - Procedure: Replace the fixture assignment and the field-through assertions (`:75` `:252` `:468` `:484`) with the parameter shape and pass `boundary=` to the `_prepare_turn_input` calls (`:703` `:711`).
  - Validation: `uv run pytest tests/integration/test_orchestrator_integration.py -q`.

## Compatibility considerations
N/A: this file is part of the release unit `explicit-turn-boundary` (or the additive Phase 1); callers, fixtures, and the generated reference change together, and no behavior of a successful turn changes.

## Security considerations
N/A: no input, path, or trust boundary changes; the persistence boundary keeps compensation and audit behavior unchanged.

## Rollback considerations
N/A: revert the commit; the release unit lands as one commit.

## Validation plan
- `uv run pytest tests/agent/workflow/ tests/integration/test_orchestrator_integration.py -q` after `seq` 10 lands.
- `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, ruff, fast gates; `uv run python tools/check_module_size.py`.

## Completion criteria
- `TurnBoundaryMissingError` is gone from the module; the boundary arrives only through parameters; the ADR-001 INV-02 gate stays green.

## Out of Scope
- The orchestrator (`seq` 10); flowrev001 and flowrev002 changes; the adapter's guard and audit tests (`seq` 25).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Thread the boundary and retire the exception | Completed | 20261222-165500 | 20261222-170400 | Files: scripts/agent/workflow_engine_adapter.py. Step 3a re-verify: flowrev001/002 landed, so the current tree is execute_turn(:114), _run_turn_entry(:227), _prepare_turn_input(:359), _run_execute_attempt(:377) and a fourth helper _run_execute_stage(:412) that the procedure predated; all four take *, boundary: TurnPersistence and pass it at their call sites (:168 execute_fn closure, :194, :247, :399). handle_llm_turn and boundary.save("assistant", answer) now use the parameter; the boundary-is-None block and TurnBoundaryMissingError are deleted (manifest entry seq 13, docs row seq 14, guard test seq 25). |
| 2 | Update the two companion tests | Completed | — | 20261222-170400 | Files: tests/agent/workflow/test_no_workflow_bypass.py (module-level _BOUNDARY AsyncMock stand-in, both execute_turn calls pass boundary=, the two stub manager methods take *, boundary; the INV-02 scan still passes) and tests/integration/test_orchestrator_integration.py (fixture now exposes one handle ctx.boundary that session.turn_boundary() also returns, the three field-through assertions read ctx.boundary, and boundary=ctx.boundary was added to the 2 handle_history_compression, 4 handle_llm_turn, 2 _prepare_turn_input, 2 _run_execute_stage and 2 execute_turn calls). |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-170400 | 20261222-171556 | ruff format/check Pass on the adapter and both companion tests. Targeted run: 3 passed on tests/agent/workflow/test_no_workflow_bypass.py; tests/integration/test_orchestrator_integration.py stays red until seq 10 lands (orchestrator.py:198 is the only remaining mypy error: Missing named argument "boundary" for execute_turn). check_module_size Pass. Full validation (mypy clean, gates, full suite, diff-cover) deferred to the end of the release unit. End of release unit: filtered full suite rc=0, 20419 passed, 12 skipped; mypy clean over 707 source files; coverage diff-cover against origin/master 100% of 25 changed lines (fail-under 90 pass); run_validation_gates fast mode all Pass |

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
- **Requirement ID**: `REQ-002` (explicit parameter), `REQ-003` (retire the exception), `REQ-006` (companion suites)
- **Source issue**: issues/20261221-010541_replrev004_explicit-turn-persistence-boundary.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-101129_replrev004_explicit-turn-persistence-boundary.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-103203
- **Related target files**: `scripts/agent/workflow_engine_adapter.py`, `tests/agent/workflow/test_no_workflow_bypass.py`, `tests/integration/test_orchestrator_integration.py`
