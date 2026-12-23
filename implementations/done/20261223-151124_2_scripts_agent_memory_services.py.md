## Goal
The facade forwards no budget arguments (REQ-001).

## Scope
**Release unit**: stage-removal
- In scope: `scripts/agent/memory/services.py`.
- Out of scope: Other facade methods.

## Assumptions
- Owner decision option A (delete the dormant stage, document refusal) was adopted under the standing instruction recorded in the Plan Design.
- `InjectionValidationError` stays: `on_user_prompt` still raises it for an empty query.

## Design decisions
- Delete the stage and its pass-through parameters; `REDUCTION_ORDER` stays the single owner of the order.

## Alternatives considered
N/A: the Plan Design recorded option B and why it was rejected.

## Implementation
### Target file
`scripts/agent/memory/services.py`

### Procedure
Delete the `budget_allowance` and `exact_count` keyword parameters of `MemoryServices.on_user_prompt`, their forwarding, and the docstring paragraph about them.

### Method
Edit the file.

### Details
- New signature `on_user_prompt(self, query, session_id)`; body `return await self.injection.on_user_prompt(query, session_id)`.
- Remove the `Callable` import if it becomes unused.

### Companion test files
- `tests/agent/memory/test_memory_layer.py`
  - Procedure: In `test_on_user_prompt_delegates` assert `svc.injection.on_user_prompt.assert_called_once_with("test query", 1)` and drop the comment about forwarded budget inputs.
  - Validation: `uv run pytest tests/agent/memory/test_memory_layer.py -q -p no:randomly`: pass.

## Compatibility considerations
Behavior is unchanged for every production call.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/memory/test_injection.py tests/agent/memory/test_memory_layer.py tests/agent/memory/test_memory_injection_security.py tests/agent/test_context_budget.py -q -p no:randomly`: pass.
- `uv run mypy scripts/agent/memory/services.py`: no issue.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-1`: `rg -n budget_allowance scripts` prints nothing.

## Out of Scope
- Other facade methods.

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
- **Requirement ID**: REQ-001
- **Source issue**: issues/20261223-003116_memref002_dormant-snippet-trimming-stage.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-014956_memref002_dormant-snippet-trimming-stage.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-151124
- **Related target files**: `scripts/agent/memory/services.py`, `tests/agent/memory/test_memory_layer.py`
