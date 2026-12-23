## Goal
- Remove the memory snippet trimming stage that no production caller can reach, and make the documentation state that an over-budget payload is refused.

## Priority
Medium

## Scope
- **In-Scope**: Delete `trim_to_budget`, `TrimResult`, and the `budget_allowance` / `exact_count` parameters; update their tests; correct the reduction-order sentence on both pages that carry it; regenerate the memory API manifest and reference.
- **Out-of-Scope**: History and Repository Context reduction, `context_budget.py`, the classifier in the turn runner, and supplying any allowance.
- **Dependencies**: The memory unused-parameter Issue (memref005) edits the same module and runs after this one. No open dependency precedes this Plan.

## Background
The injection stage was built with `trim_to_budget` as reduction stage 1, but production never supplies an allowance. The later decision recorded in `memrev008` `REQ-004` states that the turn path neither trims nor re-counts snippets. The turn runner performs no reduction: a payload that would need one raises `ContextBudgetExceededError`.

## Problem
`ConversationStateManager.handle_memory_injection()` calls `on_user_prompt` without the two budget arguments, so `trim_to_budget` always returns its input, and two documents describe a reduction that does not happen.

## Reason for Change
The unreachable code and the documented order both suggest Episodic Memory is trimmed first when in fact the payload is refused.

## Implementation Intent
Option A of the Issue: delete the dormant stage and its pass-through parameters, and state in the documents that no reduction is performed at the send point. `REDUCTION_ORDER` in `context_budget.py` stays the single owner of the order.

## Requirements
- `REQ-001`: `trim_to_budget`, `TrimResult`, and the `budget_allowance` / `exact_count` parameters of both `on_user_prompt` methods no longer exist.
- `REQ-002`: `on_user_prompt` returns the same snippets as today for every production call: retrieval, cap, current-session exclusion, redaction, truncation, and labelling are unchanged.
- `REQ-003`: `agent_11_01` and `agent_07_08` carry the same reduction sentence, which describes the order as the classification the budget evaluation reports and states that the turn path removes nothing and refuses a payload that would need reduction.
- `REQ-004`: The memory API manifest and the generated reference list neither `TrimResult` nor `trim_to_budget`.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/memory/injection.py` | Modify: delete `TrimResult`, `trim_to_budget`, the two keyword parameters of `MemoryInjectionService.on_user_prompt`, the stage call, and the unused imports and comments that name the stage. | The stage has no production caller that can activate it. | `REQ-001`, `REQ-002` / `AC-1`, `AC-2` | `scripts/agent/memory/injection.py` `def trim_to_budget(`, `stage = trim_to_budget(snippets, budget_allowance, exact_count=exact_count)` (checked in Step 2) | `tests/agent/memory/test_injection.py` | Verified |
| `scripts/agent/memory/services.py` | Modify: delete the two keyword parameters of `MemoryServices.on_user_prompt`, their forwarding, and the docstring paragraph about them. | The facade forwards arguments that no longer exist. | `REQ-001` / `AC-1` | `scripts/agent/memory/services.py` `budget_allowance=budget_allowance,` (checked in Step 2) | `tests/agent/memory/test_injection.py`, `tests/agent/memory/test_memory_layer.py` | Verified |
| `tests/agent/memory/test_injection.py` | Modify the module: delete `TestTrimToBudget` and the allowance cases, keep the cap, score, and current-session cases without budget arguments, and reword the module docstring. | It tests the removed stage. | `REQ-001`, `REQ-002` / `AC-2` | `tests/agent/memory/test_injection.py` `class TestTrimToBudget`, `test_the_facade_forwards_the_budget_inputs_unchanged` (checked in Step 2) | itself | Verified |
| `tests/agent/memory/test_memory_layer.py` | Modify `test_on_user_prompt_delegates` to assert the delegation call without the two budget keywords. | The delegation signature changes. | `REQ-001` / `AC-2` | `tests/agent/memory/test_memory_layer.py` `"test query", 1, budget_allowance=None, exact_count=None` (checked in Step 3) | itself | Verified |
| `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | Rewrite the reduction-order sentence in the context-budget paragraph. | It describes a reduction the runtime does not perform. | `REQ-003` / `AC-3` | `docs/23_agent/agent_11_01_memory-overview-and-modes.md` `Reduction order: low-ranked Episodic Memory first` (checked in Step 2) | N/A: documentation | Verified |
| `docs/23_agent/agent_07_08_cli-and-commands-slash-commands-context-plan.md` | Rewrite the matching reduction sentence with the same wording. | The same claim appears here and must stay identical. | `REQ-003` / `AC-3` | `docs/23_agent/agent_07_08_cli-and-commands-slash-commands-context-plan.md` `content is reduced in this order: low-ranked Episodic Memory first` (checked in Step 3) | N/A: documentation | Verified |
| `registry/manifests/memory_api.yaml` | Modify the manifest by regenerating it. | Two public symbols are removed. | `REQ-004` / `AC-4` | `registry/manifests/memory_api.yaml` `name: TrimResult`, `name: trim_to_budget` (checked in Step 2) | N/A: generated | Verified |
| `docs/23_agent/agent_11_04_memory-module-reference-generated.md` | Modify the generated block by regenerating it. | Two public symbols are removed. | `REQ-004` / `AC-4` | `docs/23_agent/agent_11_04_memory-module-reference-generated.md` `TrimResult`, `trim_to_budget` rows (checked in Step 3) | N/A: generated | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/conversation_state_manager.py` | The only production caller; passes `query` and `session_id` only. | `REQ-002` |
| `scripts/agent/llm_turn_runner.py` | `_check_final_payload_budget` raises instead of reducing. | `REQ-003` |
| `scripts/agent/context_budget.py` | `REDUCTION_ORDER` stays the single owner of the order. | `REQ-003` |
| `plans/done/20261215-111037_memrev008_address-unreachable-budget-stage.md` | `REQ-004`: no trimming in the turn path. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg -n "trim_to_budget|TrimResult|budget_allowance" scripts tests` prints nothing, and `mypy` passes.
- `AC-2` (`REQ-002`): The injection, memory layer, and security test modules pass.
- `AC-3` (`REQ-003`): The two reduction sentences are identical and claim no removal at the send point.
- `AC-4` (`REQ-004`): `tools/generate_reference_table.py --check` passes.

## Tests
- `REQ-001`, `REQ-002`: Updated injection and memory layer tests; `tests/agent/memory/test_memory_injection_security.py` and `tests/agent/test_context_budget.py` pass unchanged.

## Documentation Impact
Required: `agent_11_01` and `agent_07_08` (`REQ-003`) and the generated memory reference (`REQ-004`). Edit by `skills/python-documentation/SKILL.md`.

## Assumptions
- Owner decision option A was adopted under the standing instruction quoted in Design; it is not an individually given approval.
- `InjectionValidationError` stays: `on_user_prompt` still raises it for an empty query.
- Overlaps on the generated memory reference and manifest with the other memory Plans are compatible because the generator rebuilds them.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/memory/injection.py` | Modify | Low | 7 | High (93% single author) | not applicable (rsynced) |
| `scripts/agent/memory/services.py` | Modify | Low | 5 | High (94% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_injection.py` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_memory_layer.py` | Modify | Low | 11 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | Modify | Low | 13 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_07_08_cli-and-commands-slash-commands-context-plan.md` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `registry/manifests/memory_api.yaml` | Modify | Low | 11 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_11_04_memory-module-reference-generated.md` | Modify | Low | 11 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B: public signatures change and more than three files.
- **Owner decision** (Issue Unresolved Question, A or B). Adopted under the owner's written instruction: "オーナーに確認が必要な事項があれば、事項を詳細に検討し、推奨案ですすめてください。" This is not an individually given approval.
  - Option A (delete the stage, document refusal): **chosen**. No runtime behavior changes; it agrees with the recorded `memrev008` `REQ-004`; `REDUCTION_ORDER` stays the single owner of the order, which meets the Issue's constraint.
  - Option B (supply an allowance from the manager): rejected. It reverses `memrev008` `REQ-004`, and no configuration value defines an Episodic allowance (`config/agent.toml` carries window, reserve, and margin only), so the value and the counting call per turn would have to be invented.
  - Reversal: restore the helper from history if a future decision defines an allowance.
- Document wording: state that the order is the classification the budget evaluation and diagnostics report, and that the send point removes nothing. Do not claim anything new about the history or Repository Context stages.
- Consumer scan by `rg` over `scripts`, `tests`, `docs`, `registry`, `tools`: the only callers of the removed names are the target rows. `repository_context/selector.py` has its own `exact_count` parameter: not affected.
- Fallout: no list, count, or tool changes; the files shrink, so the module size gate is not affected.

## Implementation steps
1. **Phase 1: Stage removal**
   - [ ] Delete the stage and the parameters (`REQ-001`, `REQ-002`; `scripts/agent/memory/injection.py`, `scripts/agent/memory/services.py`)
2. **Phase 2: Tests**
   - [ ] Update the tests (`REQ-001`, `REQ-002`; `tests/agent/memory/test_injection.py`, `tests/agent/memory/test_memory_layer.py`)
3. **Phase 3: Documents**
   - [ ] Rewrite the two sentences (`REQ-003`; `docs/23_agent/agent_11_01_memory-overview-and-modes.md`, `docs/23_agent/agent_07_08_cli-and-commands-slash-commands-context-plan.md`)
4. **Phase 4: Generated reference**
   - [ ] Update `registry/manifests/memory_api.yaml` and `docs/23_agent/agent_11_04_memory-module-reference-generated.md` with `python tools/generate_reference_table.py --manifests` (`REQ-004`)
5. **Phase 5: Verification**
   - [ ] Run the validation plan and the doc gates; the changes are rsynced by `deploy.sh`, and deploying is the user's decision after commit and push (`skills/deploy/SKILL.md`) (`REQ-001`; `scripts/agent/memory/injection.py`)

### Release units
**Unit**: stage-removal | **Phases**: 1, 2 | **Reason**: the existing tests import the removed function

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tests/agent/memory/` | Unit | `uv run pytest tests/agent/memory/test_injection.py tests/agent/memory/test_memory_layer.py tests/agent/test_context_budget.py` | All pass | 97 passed (with `tests/agent/test_context_budget.py`) |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |

## Risks
- **Risk**: A later budget feature needs stage 1 again. → **Mitigation**: The order stays in `context_budget.py`; the helper is recoverable from history.
- **Risk**: The two document sentences drift apart. → **Mitigation**: Write them identically and compare in `AC-3`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the stage and parameters | Completed | — | 20261223-151832 |  |
| 2 | Update the two test modules | Completed | — | 20261223-151832 |  |
| 3 | Correct and regenerate the documents | Completed | — | 20261223-151832 |  |
| 4 | Run validation and deployment check | Completed | — | 20261223-151832 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-151124_1_scripts_agent_memory_injection.py.md | 1,5 | Procedure | Completed | — | — |
| implementations/20261223-151124_2_scripts_agent_memory_services.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-151124_3_tests_agent_memory_test_injection.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-151124_5_docs_23_agent_agent_11_01_memory-overview-and-modes.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261223-151124_6_docs_23_agent_agent_07_08_cli-and-commands-slash-commands-context-plan.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261223-151124_7_registry_manifests_memory_api.yaml.md | 4 | Procedure | Completed | — | — |
| implementations/20261223-151124_8_docs_23_agent_agent_11_04_memory-module-reference-generated.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-003116_memref002_dormant-snippet-trimming-stage.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-014956
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/agent/memory/injection.py`, `scripts/agent/memory/services.py`, `tests/agent/memory/test_injection.py`, `tests/agent/memory/test_memory_layer.py`, `docs/23_agent/agent_11_01_memory-overview-and-modes.md`, `docs/23_agent/agent_07_08_cli-and-commands-slash-commands-context-plan.md`, `registry/manifests/memory_api.yaml`, `docs/23_agent/agent_11_04_memory-module-reference-generated.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes (option A) | `scripts/agent/memory/injection.py` | 1, 4 | AC-1, AC-2 | `tests/agent/memory/test_injection.py` | Explicit in issue |
| REQ-002 | Issue Constraints | `scripts/agent/memory/injection.py` | 1, 4 | AC-1, AC-2 | `tests/agent/memory/test_injection.py` | Derived from confirmed evidence |
| REQ-001 | Issue Required Changes (option A) | `scripts/agent/memory/services.py` | 1 | AC-1 | `tests/agent/memory/test_injection.py`, `tests/agent/memory/test_memory_layer.py` | Explicit in issue |
| REQ-001 | Issue Required Changes (option A) | `tests/agent/memory/test_injection.py` | 2 | AC-2 | `tests/agent/memory/test_injection.py` | Explicit in issue |
| REQ-002 | Issue Constraints | `tests/agent/memory/test_injection.py` | 2 | AC-2 | `tests/agent/memory/test_injection.py` | Derived from confirmed evidence |
| REQ-001 | Issue Required Changes (option A) | `tests/agent/memory/test_memory_layer.py` | 2 | AC-2 | `tests/agent/memory/test_memory_layer.py` | Explicit in issue |
| REQ-003 | Issue Documentation Impact | `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | 3 | AC-3 | doc gates | Confirmed by repository evidence |
| REQ-003 | Issue Documentation Impact | `docs/23_agent/agent_07_08_cli-and-commands-slash-commands-context-plan.md` | 3 | AC-3 | doc gates | Confirmed by repository evidence |
| REQ-004 | Issue Required Changes (regenerate) | `registry/manifests/memory_api.yaml` | 3 | AC-4 | reference check | Explicit in issue |
| REQ-004 | Issue Required Changes (regenerate) | `docs/23_agent/agent_11_04_memory-module-reference-generated.md` | 3 | AC-4 | reference check | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-151124 -->
