## Goal
The dormant trimming stage no longer exists (REQ-001, REQ-002).

## Scope
**Release unit**: stage-removal
- In scope: `scripts/agent/memory/injection.py`.
- Out of scope: History and Repository Context reduction, `context_budget.py`.

## Assumptions
- Owner decision option A (delete the dormant stage, document refusal) was adopted under the standing instruction recorded in the Plan Design.
- `InjectionValidationError` stays: `on_user_prompt` still raises it for an empty query.

## Design decisions
- Delete the stage and its pass-through parameters; `REDUCTION_ORDER` stays the single owner of the order.

## Alternatives considered
N/A: the Plan Design recorded option B and why it was rejected.

## Implementation
### Target file
`scripts/agent/memory/injection.py`

### Procedure
Delete `TrimResult`, `trim_to_budget`, the two keyword parameters of `MemoryInjectionService.on_user_prompt`, the stage call and its debug logs, and the imports and comments that become unused.

### Method
Edit the file.

### Details
- `on_user_prompt(self, query, session_id)` returns `self._build_snippets_from_hits(hits)` after the search; keep the debug log `returning %d snippets`.
- Drop `Callable` and `dataclass` imports only if no longer used (`InjectionPolicy` still uses `dataclass`).
- Docstring: remove the sentence about the reduction stage candidate set and the budget arguments.
- `rg -n "trim_to_budget|TrimResult|budget_allowance" scripts/agent/memory/injection.py` returns nothing.

## Compatibility considerations
Behavior is unchanged for every production call.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/memory/test_injection.py tests/agent/memory/test_memory_layer.py tests/agent/memory/test_memory_injection_security.py tests/agent/test_context_budget.py -q -p no:randomly`: pass.
- `uv run mypy scripts/agent/memory/injection.py`: no issue.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-1`, `AC-2`: no stage names remain and snippets are returned as before.

## Out of Scope
- History and Repository Context reduction, `context_budget.py`.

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
- **Related target files**: `scripts/agent/memory/injection.py`
