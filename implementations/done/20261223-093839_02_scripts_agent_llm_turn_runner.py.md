## Goal
- The runner calls the gate entry point immediately before both stream calls and holds no budget computation (REQ-002 the runner delegates budget enforcement to the gate).

## Scope
**Release unit**: gate-move
- In-Scope: the two call sites, deletion of the six moved members and their now-unused imports, and a module docstring rewording.
- Out-of-Scope: the gate module itself (document `20261223-093839_01_scripts_agent_context_budget_gate.py.md`).

## Assumptions
- Implementation order: this Plan runs after the replref004 Plan has landed (its helpers stay in this module); this document applies on top of that refactor.
- The module stays under the 32768 B size gate after shrinking (Plan Design).

## Design decisions
- The check call keeps its position: immediately before every `llm.stream()` await, so the decision reads the final payload (REQ-003).

## Alternatives considered
- N/A: fixed by the frozen Plan scope.

## Implementation
### Target file
`scripts/agent/llm_turn_runner.py`

### Procedure
1. Import `check_final_payload_budget` from `agent.context_budget_gate` and call it at both stream sites: the final-answer span site (`with self._span_ctx("final_answer"):` block, before the `llm.stream` await) and the tool-round site (`await self._check_final_payload_budget(history, tool_defs)` position), replacing each with the gate call and the same arguments.
2. Delete `_payload_category_groups`, `_message_category`, `_measure_payload`, `_effective_limit`, `_check_final_payload_budget`, and `_stage_pairs`.
3. Delete the imports used only by the deleted members: `get_exact_token_count` and `TokenizerUnavailableError` from `shared.token_counter`, and the `agent.context_budget` names that no remaining code reads (`REASON_*`, `BudgetCategory`, `BudgetCounts`, `BudgetResult`, `evaluate_budget`); keep names still used elsewhere in the module.
4. Reword the module docstring: it no longer claims to be the enforcement point; it names the gate as the enforcement point in plain words.

### Method
- Call-site swap plus deletion; the runner keeps loop control only.

### Details
- `rg -n "evaluate_budget|get_exact_token_count|_message_category" scripts/agent/llm_turn_runner.py` must print nothing after the change (Plan AC-2).
- `_span_ctx` and the span behavior are from the replref004 refactor and stay (name-only signature).

## Compatibility considerations
- No public symbol changes in this module; the raised `ContextBudgetExceededError` type and reasons are unchanged (REQ-003).

## Security considerations
- N/A: enforcement position and content are unchanged; only the owning module moves.

## Rollback considerations
- Revert the commit; the gate module and test retargets revert with it (release unit constraint).

## Validation plan
- `uv run pytest tests/agent/test_llm_turn_runner.py tests/agent/test_llm_turn_executor.py tests/agent/test_orchestrator.py tests/agent/test_conversation_state_manager.py tests/integration/test_orchestrator_integration.py tests/integration/test_rag_turn_integration.py`
- `uv run ruff check scripts/ tests/` and `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`
- `PYTHONPATH=scripts uv run lint-imports`

## Completion criteria
- The search in Plan AC-2 prints nothing, both stream sites are preceded by the gate call (AC-2), and the fail-closed cases pass with unchanged assertions (AC-3).

## Out of Scope
- Budget rules in `scripts/agent/context_budget.py`; budget-reason recording (sessref008 Plan).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Switch both stream sites to the gate call, delete the six members and unused imports, reword the docstring | Completed | 20261223-123403 | 20261223-123403 | Implemented; gates and tests/agent pass |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-123403 | 20261223-123403 | Implemented; gates and tests/agent pass |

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
- **Requirement ID**: REQ-002
- **Source issue**: issues/20261223-002439_replref005_context-budget-gate-extraction.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-015413_replref005_context-budget-gate-extraction.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-093839
- **Related target files**: `scripts/agent/llm_turn_runner.py`
