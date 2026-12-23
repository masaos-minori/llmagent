## Goal
- Move the context-budget enforcement out of `LLMTurnRunner` into one gate module with a single check entry point.

## Priority
Low

## Scope
- **In-Scope**: New gate module, calls from both stream sites, retargeted tests and patch targets, two docstring updates, regenerated reference.
- **Out-of-Scope**: Budget rules in `context_budget.py` (only its docstring names the enforcement point), recording budget reasons (sessref008).
- **Dependencies**: Runs after the runner repeated-block Plan (replref004). The budget-reason wiring (sessref008) runs after this Plan.
  - **Depends on**: plans/20261223-015409_replref004_llm-runner-repeated-blocks.md | phase all | same runner module and test module

## Background
The runner is under the module size limit, so this is a maintainability change. Verification confirmed that the six members read only the context and the message list and that the check runs at both stream sites.

## Problem
`_payload_category_groups`, `_message_category`, `_measure_payload`, `_effective_limit`, `_check_final_payload_budget`, and `_stage_pairs` mix budget rules into the loop-control class.

## Reason for Change
Budget rules and loop control change for different reasons and are tested through one large class.

## Implementation Intent
Move the six members to module-level functions in `agent/context_budget_gate.py`, expose one `check_final_payload_budget(ctx, history, tool_defs)`, and call it immediately before each `llm.stream()`.

## Requirements
- `REQ-001`: `agent/context_budget_gate.py` holds the categorization, measurement, evaluation, and the only public entry point `check_final_payload_budget`; it keeps no state between calls.
- `REQ-002`: The runner holds no budget computation and calls the entry point immediately before both stream calls.
- `REQ-003`: Raised errors, counts, and fail-closed reasons are unchanged.
- `REQ-004`: Every test double and patch targets the symbol the code under test reads.
- `REQ-005`: Docstrings and the generated reference name the new enforcement point.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/context_budget_gate.py` | Create the module with the six members as functions, `check_final_payload_budget` public and the rest private. | New file; the concern moves here. | `REQ-001`, `REQ-003` / `AC-1`, `AC-3` | `scripts/agent/llm_turn_runner.py` `def _payload_category_groups(`, `async def _check_final_payload_budget(`, `def _stage_pairs(` (checked in Step 2) | `tests/agent/test_llm_turn_runner.py` | Verified |
| `scripts/agent/llm_turn_runner.py` | Modify both stream sites to call `check_final_payload_budget`; delete the six members, their imports, and reword the module docstring. | The members move out. | `REQ-002` / `AC-2` | `scripts/agent/llm_turn_runner.py` `await self._check_final_payload_budget(history, tool_defs)`, `This module is the single context-budget enforcement point` (checked in Step 2) | `tests/agent/test_llm_turn_runner.py` | Verified |
| `scripts/agent/context_budget.py` | Modify the module docstring to name `agent.context_budget_gate` as the enforcement point. | It names the runner. | `REQ-005` / `AC-5` | `scripts/agent/context_budget.py` `the enforcement point (`agent.llm_turn_runner`)` (checked in Step 3) | N/A: docstring | Verified |
| `tests/agent/test_llm_turn_runner.py` | Modify the budget cases to call the entry point and patch `agent.context_budget_gate.get_exact_token_count`. | The members and the imported symbol move. | `REQ-003`, `REQ-004` / `AC-3`, `AC-4` | `tests/agent/test_llm_turn_runner.py` `await runner._check_final_payload_budget(`, `"agent.llm_turn_runner.get_exact_token_count"` (checked in Step 2) | itself | Verified |
| `tests/agent/test_conversation_state_manager.py` | Modify the block-attribution assertion to import `_message_category` from the gate module. | It calls the moved static method. | `REQ-004` / `AC-4` | `tests/agent/test_conversation_state_manager.py` `LLMTurnRunner._message_category(msg, 0, 99)` (checked in Step 2) | itself | Verified |
| `tests/agent/test_orchestrator.py` | Modify the token-count patch target to the gate module. | The patched symbol is no longer read by the runner. | `REQ-004` / `AC-4` | `tests/agent/test_orchestrator.py` `patch("agent.llm_turn_runner.get_exact_token_count"` (checked in Step 2) | itself | Verified |
| `tests/integration/test_orchestrator_integration.py` | Modify the token-count patch target to the gate module. | Same as above. | `REQ-004` / `AC-4` | `tests/integration/test_orchestrator_integration.py` `patch("agent.llm_turn_runner.get_exact_token_count"` (checked in Step 2) | itself | Verified |
| `tests/integration/test_rag_turn_integration.py` | Modify the token-count patch target to the gate module. | Same as above. | `REQ-004` / `AC-4` | `tests/integration/test_rag_turn_integration.py` `patch("agent.llm_turn_runner.get_exact_token_count"` (checked in Step 2) | itself | Verified |
| `registry/manifests/agent_api.yaml` | Modify the manifest by regenerating it. | A public function is added. | `REQ-005` / `AC-5` | `registry/manifests/agent_api.yaml` `scripts/agent/llm_turn_runner.py` entry (checked in Step 3) | N/A: generated | Verified |
| `docs/23_agent/agent_13_reference-api-generated.md` | Modify the generated block by regenerating it. | A public function is added. | `REQ-005` / `AC-5` | `docs/23_agent/agent_13_reference-api-generated.md` `LLMTurnRunner` row (checked in Step 3) | N/A: generated | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/turn_result.py` | Defines `ContextBudgetExceededError`, raised by the gate. | `REQ-003` |
| `scripts/agent/llm_turn_executor.py` | Catches that error; unchanged. | `REQ-003` |
| `.importlinter` | Layer contracts for the new module. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): The new module has one public function and no module-level mutable state.
- `AC-2` (`REQ-002`): `rg -n "evaluate_budget|get_exact_token_count|_message_category" scripts/agent/llm_turn_runner.py` prints nothing.
- `AC-3` (`REQ-003`): The budget fail-closed cases pass with unchanged assertions.
- `AC-4` (`REQ-004`): `tools/check_mock_patch_targets.py` passes and `rg -n "llm_turn_runner.get_exact_token_count" tests` prints nothing.
- `AC-5` (`REQ-005`): `lint-imports` and `tools/generate_reference_table.py --manifests --check` pass.

## Tests
- `REQ-003`, `REQ-004`: Existing budget cases retargeted; no new behavior to test.
- `REQ-001`, `REQ-002`, `REQ-005`: Checkers and `mypy`.

## Documentation Impact
Regenerate the generated API reference and manifest (`REQ-005`). No hand-written document names the runner as the enforcement point (`rg` over `docs/`).

## Assumptions
- The budget cases stay in the runner test module because they also exercise the two stream sites; moving them is not required by the Issue.
- The overlaps with the bulk-write removal (sessref003), ephemeral-predicate, and injection extraction Plans on the test modules are compatible: they edit other lines. The overlap with the capacity-gate Plan (wfref001) on the orchestrator tests is compatible: it adds other cases. The regenerated files are compatible because the generator rebuilds them.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/context_budget_gate.py` | Create | Low | N/A (new) | N/A (new) | not applicable (rsynced) |
| `scripts/agent/llm_turn_runner.py` | Modify | Low | 4 | High (94% single author) | not applicable (rsynced) |
| `scripts/agent/context_budget.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_llm_turn_runner.py` | Modify | Low | 7 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_conversation_state_manager.py` | Modify | Low | 7 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_orchestrator.py` | Modify | Low | 20 | High (100% single author) | not applicable (rsynced) |
| `tests/integration/test_orchestrator_integration.py` | Modify | Low | 5 | High (100% single author) | not applicable (rsynced) |
| `tests/integration/test_rag_turn_integration.py` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `registry/manifests/agent_api.yaml` | Modify | Low | 66 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_13_reference-api-generated.md` | Modify | Low | 39 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B: new module.
- Module functions rather than a class: the members use only their arguments, and a class would invite cached state, which the Issue forbids.
- Name `context_budget_gate.py`, next to the data-only `context_budget.py`, which stays free of I/O.
- The Issue lists two files; the consumer scan found four more test modules that patch or call the moved symbols, and two docstrings.
- Module size: the new module is well under the gate; the runner shrinks.

## Implementation steps
1. **Phase 1: Gate module**
   - [ ] Create the module and switch the two call sites (`REQ-001`, `REQ-002`, `REQ-003`; `scripts/agent/context_budget_gate.py`, `scripts/agent/llm_turn_runner.py`)
   - [ ] Reword the docstring (`REQ-005`; `scripts/agent/context_budget.py`)
2. **Phase 2: Tests**
   - [ ] Update the calls and patch targets (`REQ-004`; `tests/agent/test_llm_turn_runner.py`, `tests/agent/test_conversation_state_manager.py`, `tests/agent/test_orchestrator.py`, `tests/integration/test_orchestrator_integration.py`, `tests/integration/test_rag_turn_integration.py`)
3. **Phase 3: Derived files**
   - [ ] Run `python tools/generate_reference_table.py --manifests` (`REQ-005`; `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_13_reference-api-generated.md`)
4. **Phase 4: Verification**
   - [ ] Run the validation plan; the new file under `scripts/` is rsynced by `deploy.sh`, and deploying is the user's decision after commit and push (`REQ-003`; `scripts/agent/context_budget_gate.py`)

### Release units
**Unit**: gate-move | **Phases**: 1, 2 | **Reason**: the existing tests patch symbols of the old location

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Runner, state manager, orchestrator, integration | Unit/Integration | `uv run pytest tests/agent/test_llm_turn_runner.py tests/agent/test_llm_turn_executor.py tests/agent/test_orchestrator.py tests/agent/test_conversation_state_manager.py tests/integration/test_orchestrator_integration.py tests/integration/test_rag_turn_integration.py` | All pass | 294 passed |
| Patch targets | Checker | `uv run python tools/check_mock_patch_targets.py` | No findings | No findings |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |

## Risks
- **Risk**: A patch left on the old module silently calls the real tokenizer endpoint. → **Mitigation**: The `rg` criterion and the patch target checker.
- **Risk**: A stream site loses its check. → **Mitigation**: The existing cases cover both sites.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create the gate and call it from the runner | Completed | — | 20261223-123403 |  |
| 2 | Retarget tests and patches | Completed | — | 20261223-123403 |  |
| 3 | Regenerate the manifest and reference | Completed | — | 20261223-123403 |  |
| 4 | Run validation and deployment check | Completed | — | 20261223-123403 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-093839_01_scripts_agent_context_budget_gate.py.md | 1,4 | Procedure | Completed | — | — |
| implementations/20261223-093839_02_scripts_agent_llm_turn_runner.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-093839_03_scripts_agent_context_budget.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-093839_04_tests_agent_test_llm_turn_runner.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-093839_05_tests_agent_test_conversation_state_manager.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-093839_06_tests_agent_test_orchestrator.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-093839_07_tests_integration_test_orchestrator_integration.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-093839_08_tests_integration_test_rag_turn_integration.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-093839_09_registry_manifests_agent_api.yaml.md | 3 | Procedure | Completed | — | — |
| implementations/20261223-093839_10_docs_23_agent_agent_13_reference-api-generated.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-002439_replref005_context-budget-gate-extraction.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-015413
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/agent/context_budget_gate.py`, `scripts/agent/llm_turn_runner.py`, `scripts/agent/context_budget.py`, `tests/agent/test_llm_turn_runner.py`, `tests/agent/test_conversation_state_manager.py`, `tests/agent/test_orchestrator.py`, `tests/integration/test_orchestrator_integration.py`, `tests/integration/test_rag_turn_integration.py`, `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_13_reference-api-generated.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes | `scripts/agent/context_budget_gate.py` | 1, 4 | AC-1, AC-3 | `tests/agent/test_llm_turn_runner.py` | Explicit in issue |
| REQ-003 | Issue Constraints | `scripts/agent/context_budget_gate.py` | 1, 4 | AC-1, AC-3 | `tests/agent/test_llm_turn_runner.py` | Explicit in issue |
| REQ-002 | Issue Acceptance Criteria | `scripts/agent/llm_turn_runner.py` | 1 | AC-2 | `tests/agent/test_llm_turn_runner.py` | Explicit in issue |
| REQ-005 | Issue Documentation Impact | `scripts/agent/context_budget.py` | 1 | AC-5 | reference check | Derived from confirmed evidence |
| REQ-003 | Issue Constraints | `tests/agent/test_llm_turn_runner.py` | 2 | AC-3, AC-4 | `tests/agent/test_llm_turn_runner.py` | Explicit in issue |
| REQ-004 | Issue Required Changes and consumer scan | `tests/agent/test_llm_turn_runner.py` | 2 | AC-3, AC-4 | `tests/agent/test_llm_turn_runner.py` | Confirmed by repository evidence |
| REQ-004 | Issue Required Changes and consumer scan | `tests/agent/test_conversation_state_manager.py` | 2 | AC-4 | `tests/agent/test_conversation_state_manager.py` | Confirmed by repository evidence |
| REQ-004 | Issue Required Changes and consumer scan | `tests/agent/test_orchestrator.py` | 2 | AC-4 | `tests/agent/test_orchestrator.py` | Confirmed by repository evidence |
| REQ-004 | Issue Required Changes and consumer scan | `tests/integration/test_orchestrator_integration.py` | 2 | AC-4 | `tests/integration/test_orchestrator_integration.py` | Confirmed by repository evidence |
| REQ-004 | Issue Required Changes and consumer scan | `tests/integration/test_rag_turn_integration.py` | 2 | AC-4 | `tests/integration/test_rag_turn_integration.py` | Confirmed by repository evidence |
| REQ-005 | Issue Documentation Impact | `registry/manifests/agent_api.yaml` | 3 | AC-5 | reference check | Derived from confirmed evidence |
| REQ-005 | Issue Documentation Impact | `docs/23_agent/agent_13_reference-api-generated.md` | 3 | AC-5 | reference check | Derived from confirmed evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-093839 -->
