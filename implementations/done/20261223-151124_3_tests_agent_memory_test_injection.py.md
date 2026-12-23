## Goal
The injection tests cover the remaining behavior without the removed stage (REQ-001, REQ-002).

## Scope
**Release unit**: stage-removal
- In scope: `tests/agent/memory/test_injection.py`.
- Out of scope: Assertions about behavior that remains.

## Assumptions
- Owner decision option A (delete the dormant stage, document refusal) was adopted under the standing instruction recorded in the Plan Design.
- `InjectionValidationError` stays: `on_user_prompt` still raises it for an empty query.

## Design decisions
- Delete the stage and its pass-through parameters; `REDUCTION_ORDER` stays the single owner of the order.

## Alternatives considered
N/A: the Plan Design recorded option B and why it was rejected.

## Implementation
### Target file
`tests/agent/memory/test_injection.py`

### Procedure
Delete `TestTrimToBudget`, `test_the_facade_forwards_the_budget_inputs_unchanged`, and the `COUNT`-based allowance cases; keep the cap, score, and current-session cases without budget arguments; reword the module docstring.

### Method
Edit the file.

### Details
- Delete the `trim_to_budget` import, and imports left unused (`dataclasses`, `Callable`, `AsyncMock`, `MagicMock`, `MemoryServices` if unused).
- `test_the_canonical_set_is_trimmed_by_score` and the `allowance=1` cap case: delete (they test the removed stage); the cap case may be rewritten without budget arguments to assert `limits == [3]` and three snippets.
- `test_the_current_session_is_requested_from_the_retriever`: call `on_user_prompt("question", 7)` and assert both hits that the stub returns are labelled and returned (the retriever owns the exclusion).
- Docstring: describe the injection service contract (retrieval limit, score, current-session id), not a reduction stage.

## Compatibility considerations
Behavior is unchanged for every production call.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/memory/test_injection.py tests/agent/memory/test_memory_layer.py tests/agent/memory/test_memory_injection_security.py tests/agent/test_context_budget.py -q -p no:randomly`: pass.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-2`: the module passes and covers retrieval, cap, score, and current-session behavior.

## Out of Scope
- Assertions about behavior that remains.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-151832 | 20261223-151832 | Implemented; tests pass |
| 2 | Run the targeted tests and the checkers per Validation plan | Completed | 20261223-151832 | 20261223-151832 | Implemented; tests pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-151832 | 20261223-151832 | Implemented; tests pass |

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
- **Requirement ID**: REQ-001, REQ-002
- **Source issue**: issues/20261223-003116_memref002_dormant-snippet-trimming-stage.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-014956_memref002_dormant-snippet-trimming-stage.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-151124
- **Related target files**: `tests/agent/memory/test_injection.py`
