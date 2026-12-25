## Goal
- A transport error of the guard fallback call returns a failed TurnResult.

## Priority
Medium

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: Workflow retry policy and guard thresholds.
- **Dependencies**: N/A: none

## Background
See the source Issue.

## Problem
`run()` awaits `_finalize_after_guard()` outside its LLMTransportError handler, so the execute stage can be retried and diagnostics are lost.

## Reason for Change
See the source Issue.

## Implementation Intent
Route the error to `_handle_llm_error`.

## Requirements
- `REQ-001`: A transport error on the fallback call produces a failed TurnResult with its error kind, partial text is saved, and no exception escapes to the workflow engine.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/llm_turn_runner.py` | Modify `run` and the `_stream_llm` docstring. | REQ-001 requires it. | REQ-001 / AC-1 | `scripts/agent/llm_turn_runner.py` (checked in Step 2) | `tests/agent/test_llm_turn_runner.py` | Verified |
| `tests/agent/test_llm_turn_runner.py` | Modify the tests. | REQ-001 requires it. | REQ-001 / AC-1 | `tests/agent/test_llm_turn_runner.py` (checked in Step 2) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/workflow_engine_adapter.py` | A returned failure is not retried. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): A transport error on the fallback call produces a failed TurnResult with its error kind, partial text is saved, and no exception escapes to the workflow engine.

## Tests
- `REQ-001`: `uv run pytest tests/agent/test_llm_turn_runner.py tests/agent/test_orchestrator.py -q`.

## Documentation Impact
N/A: the turn-flow document already describes the fallback as an attempt that ends the turn.

## Assumptions
- The batch owner instruction applies: an open question takes the recommended option.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/llm_turn_runner.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/test_llm_turn_runner.py` | Modify | Low | N/A | N/A | not applicable |

## Design
- Task path: A.
- Catch at the one call site in `run()`; reuse `_handle_llm_error`; fix the `_stream_llm` docstring.

## Implementation steps
1. **Phase 1**
   - [ ] Change `scripts/agent/llm_turn_runner.py` (REQ-001).
2. **Phase 2**
   - [ ] Change `tests/agent/test_llm_turn_runner.py` (REQ-001).
3. **Phase 3**
   - [ ] Run the validation plan (REQ-001).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | `uv run pytest tests/agent/test_llm_turn_runner.py tests/agent/test_orchestrator.py -q` | pass | Not measured at plan time; the batch runs the full suite once |

## Risks
- **Risk**: A test double relied on the exception escaping. → **Mitigation**: The affected suites are run.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1 | Completed | 20261226-001842 | 20261226-001842 |  |
| 2 | Phase 2 | Completed | 20261226-001842 | 20261226-001842 |  |
| 3 | Phase 3 | Completed | 20261226-001842 | 20261226-001842 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261226-001827_01_scripts_agent_llm_turn_runner.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-235851_guardllm001_handle-transport-errors-of.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261226-001820
- **Evidence revision**: 5c16719000508fa8217a9217d209d04bcb8a5f0a
- **Related target files**: `scripts/agent/llm_turn_runner.py`, `tests/agent/test_llm_turn_runner.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/llm_turn_runner.py` | 1 | AC-1 | `tests/agent/test_llm_turn_runner.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_llm_turn_runner.py` | 2 | AC-1 | `tests/agent/test_llm_turn_runner.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261226-001827 -->
