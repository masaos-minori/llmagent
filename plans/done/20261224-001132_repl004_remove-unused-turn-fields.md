## Goal
- Remove `TurnResult.persist_as_assistant` and `OutputTag.RAG` and correct stale importer statements.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other file.
- **Dependencies**: Apply after repl001 and repl002 (shared files).

## Background
- The only production `False` is set together with `action="fail"`, and the adapter checks the action first, so the `elif` on the field is always true.
- `rg 'OutputTag.RAG'` finds only the definition.
- The docstring of `tool_call_identity.py` says only `tool_runner` calls it, but `tool_state_rows.py` also imports it; the ADR-019 table and Exceptions record one production importer for the same reason.
- `tool_models.py` has three production importers, but ADR-019 lists it with zero.

## Problem
Dead state and a stale docstring.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
The only producer of `False` also sets `action='fail'`, so the flag never changes a branch.

## Requirements
- `REQ-001`: `TurnResult.persist_as_assistant` is removed and a `continue` result is always persisted.
- `REQ-002`: `OutputTag.RAG` is removed.
- `REQ-003`: The `tool_call_identity` docstring and ADR-019 state the current importers.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/turn_result.py` | Modify: remove the `persist_as_assistant` field and its comment. | It has no effect. | REQ-001; AC-1 | rg persist_as_assistant: one producer, one consumer (checked in Step 2) | `tests/agent/test_llm_turn_runner.py` | Verified |
| `scripts/agent/llm_turn_runner.py` | Modify: drop `persist_as_assistant=False` from the transport-error result. | The field is removed. | REQ-001; AC-1 | LLMTurnRunner._handle_llm_error returns action fail (checked in Step 2) | `tests/agent/test_llm_turn_runner.py` | Verified |
| `scripts/agent/workflow_engine_adapter.py` | Modify: replace `elif result.persist_as_assistant` with `else`. | The condition is always true there. | REQ-001; AC-1 | _run_execute_stage checks result.action first (checked in Step 2) | `tests/agent/workflow/test_adapter_guards.py` | Verified |
| `scripts/agent/output_tags.py` | Modify: remove the `RAG` member. | Nothing uses it. | REQ-002; AC-2 | rg 'OutputTag.RAG' and rg '\[rag\]' find only the definition (checked in Step 2) | `tests/test_output_port.py` | Verified |
| `scripts/agent/tool_call_identity.py` | Modify: correct the docstring sentence about callers to include `tool_state_rows`. | It is stale. | REQ-003; AC-3 | tool_state_rows.py imports both helpers (checked in Step 2) | `tests/agent/test_tool_runner.py` | Verified |
| `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | Modify: add a dated re-verification note recording three production importers for `tool_models` and two for `tool_call_identity`, leaving decisions unchanged. | The recorded counts are stale. | REQ-003; AC-3 | rg 'agent.tool_models' scripts; rg 'agent.tool_call_identity' scripts (checked in Step 2) | N/A: no test covers it | Verified |
| `tests/agent/workflow/test_adapter_guards.py` | Modify: drop the `persist_as_assistant` keyword from the two result constructions. | The field is removed; `_BOUNDARY.save` is already an AsyncMock. | REQ-001; AC-1 | _OK_TURN and the directive test (checked in Step 2) | `tests/agent/workflow/test_adapter_guards.py` | Verified |
| `tests/agent/test_llm_turn_runner.py` | Modify: remove the `persist_as_assistant` assertions. | The field is removed. | REQ-001; AC-1 | transport-error tests (checked in Step 2) | `tests/agent/test_llm_turn_runner.py` | Verified |
| `tests/agent/test_orchestrator.py` | Modify: drop the `persist_as_assistant` keyword from the result constructions. | The field is removed. | REQ-001; AC-1 | rg persist_as_assistant in the file (checked in Step 2) | `tests/agent/test_orchestrator.py` | Verified |
| `tests/integration/test_rag_turn_integration.py` | Modify: remove the `persist_as_assistant` assertion. | The field is removed. | REQ-001; AC-1 | rg persist_as_assistant in the file (checked in Step 2) | `tests/integration/test_rag_turn_integration.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/tool_state_rows.py` | Second importer of tool_call_identity. | REQ-003 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg persist_as_assistant scripts tests` finds nothing and the final-answer persistence tests pass.
- `AC-2` (`REQ-002`): `rg 'OutputTag.RAG' scripts tests` finds nothing.
- `AC-3` (`REQ-003`): The docstring names `tool_runner` and `tool_state_rows`, and ADR-019 carries a dated note for `tool_models` and `tool_call_identity`.

## Tests
- tests/agent/workflow/test_adapter_guards.py
- tests/agent/test_llm_turn_runner.py
- tests/agent/test_orchestrator.py
- tests/integration/test_rag_turn_integration.py

## Documentation Impact
ADR-019 receives a dated note; generated references are unaffected.

## Assumptions
- ADR verification notes may be appended without changing the decision.
- The owner's `memo-issue.md` instruction of 2026-12-23 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/turn_result.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/agent/llm_turn_runner.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/agent/workflow_engine_adapter.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/agent/output_tags.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/agent/tool_call_identity.py` | Modify | Low | N/A | N/A | rsynced |
| `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | Modify | Low | N/A | N/A | not applicable |
| `tests/agent/workflow/test_adapter_guards.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_llm_turn_runner.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_orchestrator.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/integration/test_rag_turn_integration.py` | Modify | Low | N/A | N/A | rsynced |

## Design
No module is merged. The `tool_call_identity` exemption in ADR-019 stays; only the importer count is annotated.

## Implementation steps
1. **Phase 1: Remove dead members**
   - [ ] Delete the field and tag and simplify the branch. (REQ-001, REQ-002, REQ-003; `scripts/agent/turn_result.py`, `scripts/agent/llm_turn_runner.py`, `scripts/agent/workflow_engine_adapter.py`, `scripts/agent/output_tags.py`, `scripts/agent/tool_call_identity.py`)
2. **Phase 2: Update tests and ADR**
   - [ ] Adjust tests and annotate ADR-019. (REQ-001, REQ-003; `tests/agent/workflow/test_adapter_guards.py`, `tests/agent/test_llm_turn_runner.py`, `tests/agent/test_orchestrator.py`, `tests/integration/test_rag_turn_integration.py`, `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`)

### Release units
**Unit**: change | **Phases**: 1,2 | **Reason**: removing the source symbols and updating their tests cannot pass validation separately

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed tests | Unit/Integration | uv run pytest tests/agent/workflow/test_adapter_guards.py tests/agent/test_llm_turn_runner.py tests/agent/test_orchestrator.py tests/integration/test_rag_turn_integration.py | all pass | Not run at plan time |
| repository | Full suite | uv run pytest | all pass | Not run at plan time |
| scripts and tests | Static | uv run ruff check scripts tests; uv run mypy; uv run lint-imports | no new findings | Not run at plan time |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: Adapter tests that passed False now reach `boundary.save` → **Mitigation**: The shared boundary mock already awaits `save`; assert nothing new about it.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Remove dead members | Completed | — | 20261224-011529 |  |
| 2 | Update tests and ADR | Completed | — | 20261224-011529 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-003426_01_scripts_agent_turn_result.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003426_02_scripts_agent_llm_turn_runner.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003426_03_scripts_agent_workflow_engine_adapter.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003426_04_scripts_agent_output_tags.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003426_05_scripts_agent_tool_call_identity.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003426_06_docs_10_adr_adr_02_01_019_platform-small-file-merge-policy.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-003426_08_tests_agent_test_llm_turn_runner.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-003426_09_tests_agent_test_orchestrator.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-003426_10_tests_integration_test_rag_turn_integration.py.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-234527_repl004_remove-unused-turn-fields.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-001132
- **Evidence revision**: dc7083ebf79fed6e91f145d7828402aabc59933a
- **Related target files**: `scripts/agent/turn_result.py`, `scripts/agent/llm_turn_runner.py`, `scripts/agent/workflow_engine_adapter.py`, `scripts/agent/output_tags.py`, `scripts/agent/tool_call_identity.py`, `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`, `tests/agent/workflow/test_adapter_guards.py`, `tests/agent/test_llm_turn_runner.py`, `tests/agent/test_orchestrator.py`, `tests/integration/test_rag_turn_integration.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/turn_result.py` | 1 | AC-1 | `tests/agent/test_llm_turn_runner.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/llm_turn_runner.py` | 1 | AC-1 | `tests/agent/test_llm_turn_runner.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/workflow_engine_adapter.py` | 1 | AC-1 | `tests/agent/workflow/test_adapter_guards.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/agent/output_tags.py` | 1 | AC-2 | `tests/test_output_port.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `scripts/agent/tool_call_identity.py` | 1 | AC-3 | `tests/agent/test_tool_runner.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | 2 | AC-3 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/workflow/test_adapter_guards.py` | 2 | AC-1 | `tests/agent/workflow/test_adapter_guards.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_llm_turn_runner.py` | 2 | AC-1 | `tests/agent/test_llm_turn_runner.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_orchestrator.py` | 2 | AC-1 | `tests/agent/test_orchestrator.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/integration/test_rag_turn_integration.py` | 2 | AC-1 | `tests/integration/test_rag_turn_integration.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-003426 -->
