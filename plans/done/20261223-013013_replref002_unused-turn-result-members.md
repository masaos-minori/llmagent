## Goal
- `LlmTurnExecutor` has no test-only method or unread parameter, and the description of `TurnResult.compensation` matches its actual use.

## Priority
Low

## Scope
- **In-Scope**: Remove `process_turn_result()` and the `diagnostic_store` parameter with its tests and caller argument; keep `TurnResult.compensation` and correct its comment and the one documentation sentence about it.
- **Out-of-Scope**: Workflow engine adapter result handling; setting `TurnResult.compensation` in production; `ConversationPersistenceError.compensation`.
- **Dependencies**: Other Frozen Plans edit `orchestrator.py` at other statements.

## Background
The cliplc010 Plan REQ-003 requires the compensation status on both `ConversationPersistenceError` and `TurnResult`. Only the error half is read in production.

## Problem
By `rg`, only a test calls `process_turn_result()`; `LlmTurnExecutor._diagnostic_store` is assigned and never read; no production code sets or reads `TurnResult.compensation`, although its comment says the orchestrator reads it.

## Reason for Change
These read as part of the live turn flow.

## Implementation Intent
Delete the two unused executor members. Keep the required field and describe it truthfully.

## Requirements
- `REQ-001`: `process_turn_result()` is removed with the test that only covers it; assertions on the context-budget `error_kind` remain through `handle_llm_turn()`.
- `REQ-002`: `LlmTurnExecutor` takes no `diagnostic_store`, and the orchestrator passes none.
- `REQ-003`: `TurnResult.compensation` is kept, and its comment and the state-model page say that the status is carried on the persistence error and that no production path sets or reads the result field.
- `REQ-004`: Turn behavior is unchanged, and the executor stays a single instance (ADR-014 INV-02).

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/llm_turn_executor.py` | Delete `process_turn_result()`, the `diagnostic_store` parameter and attribute, their imports, and the matching docstring line. | No production use. | `REQ-001`, `REQ-002` / `AC-1` | `scripts/agent/llm_turn_executor.py` `def process_turn_result(`, `self._diagnostic_store = diagnostic_store` (checked in Step 2) | `tests/agent/test_llm_turn_executor.py` | Verified |
| `scripts/agent/orchestrator.py` | Delete `diagnostic_store=` from the `LlmTurnExecutor(...)` call. | The parameter no longer exists. | `REQ-002` / `AC-1` | `scripts/agent/orchestrator.py` `self._llm_executor = LlmTurnExecutor(` (checked in Step 2) | `tests/agent/test_llm_turn_executor.py` | Verified |
| `scripts/agent/turn_result.py` | Modify the comment of `compensation`. | It says the orchestrator reads the field. | `REQ-003` / `AC-2` | `scripts/agent/turn_result.py` `compensation: CompensationStatus = CompensationStatus.NOT_NEEDED`; no `compensation` in `orchestrator.py` (checked in Step 2) | `tests/agent/test_llm_turn_executor.py` | Verified |
| `tests/agent/test_llm_turn_executor.py` | Delete `test_process_turn_result_reports_the_documented_kind_with_no_partial_text`. | It covers only the removed method. | `REQ-001` / `AC-1`, `AC-3` | `tests/agent/test_llm_turn_executor.py` calls `executor.process_turn_result(`; `TestBudgetOutcomeMapping` already asserts `error_kind` through `handle_llm_turn` (checked in Step 2) | itself | Verified |
| `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | Modify the "Compensation status" bullet. | It says the status is carried on the turn result. | `REQ-003` / `AC-2` | `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` `The status is carried on the persistence error and on the turn result` (checked in Step 2) | `N/A: documentation` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/turn_persistence.py` | Defines the status and sets it on the error. | `REQ-003` |
| `scripts/agent/repl_input_loop.py` | Reads the status from the error. | `REQ-003` |
| `docs/10_adr/adr_02_02_014_agent-control-plane-responsibility-boundaries.md` | INV-02. | `REQ-004` |

## Acceptance Criteria
- `AC-1` (`REQ-001`, `REQ-002`): `rg -w process_turn_result scripts tests` finds nothing, and `LlmTurnExecutor` takes no `diagnostic_store`.
- `AC-2` (`REQ-003`): The comment and the page no longer say that the orchestrator reads the field or that the result carries a recorded status.
- `AC-3` (`REQ-001`, `REQ-004`): Turn executor and orchestrator tests pass, including the single-instance tests.

## Tests
- `REQ-001`: Existing `TestBudgetOutcomeMapping` cases.
- `REQ-002`, `REQ-004`: Existing executor and orchestrator tests and `mypy`.
- `REQ-003`: `TestTurnResultCompensationField` stays unchanged; documentation checkers.

## Documentation Impact
Correct one bullet in `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` (`REQ-003`), in English.

## Assumptions
- The overlaps with other Frozen Plans on `scripts/agent/orchestrator.py` are compatible: they edit other calls or methods.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether `TurnResult.compensation` is later wired or removed. | An owner revocation of cliplc010 REQ-003, or a consumer for the field | File a new issue when either appears | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/llm_turn_executor.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/orchestrator.py` | Modify | Low | 6 | High (96% single author) | not applicable (rsynced) |
| `scripts/agent/turn_result.py` | Modify | Low | 2 | High (88% single author) | not applicable (rsynced) |
| `tests/agent/test_llm_turn_executor.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | Modify | Low | 11 | High (100% single author) | not applicable (rsynced) |

## Design
### Owner decision
- The issue leaves removal of `TurnResult.compensation` to the owner because it would reverse cliplc010 REQ-003. The owner's written instruction (`memo-issue.md`) is: "オーナーに確認が必要な事項があれば、事項を詳細に検討し、推奨案ですすめてください。" (when something needs owner confirmation, examine it in detail and proceed with the recommended option). The choice below is adopted under that instruction. It is not an individually given approval.
- Option A (chosen): keep the field and correct its description. It preserves an approved requirement and changes no behavior.
- Option B: remove the field and its tests. Rejected: a general instruction does not revoke a specific approved requirement, and the gain is one defaulted field.
- Option C: make the orchestrator set the field. Rejected: no consumer reads it, and it is a behavior change outside a refactor.

### Change
- Path B: removes a constructor parameter and a public method.
- Consumers of the executor: the orchestrator constructs it; the workflow engine adapter calls `handle_llm_turn()` only.
- `LLMTransportError` is used only by the removed method, so its import goes too.

## Implementation steps
1. **Phase 1: Executor and caller**
   - [ ] Delete the method, the parameter, and unused imports (`REQ-001`, `REQ-002`; `scripts/agent/llm_turn_executor.py`).
   - [ ] Remove the argument (`REQ-002`; `scripts/agent/orchestrator.py`).
   - [ ] Delete the test of the removed method (`REQ-001`; `tests/agent/test_llm_turn_executor.py`).
2. **Phase 2: Descriptions**
   - [ ] Correct the comment (`REQ-003`; `scripts/agent/turn_result.py`).
   - [ ] Correct the bullet (`REQ-003`; `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`).
3. **Phase 3: Verification and deployment hand-off**
   - [ ] Run the Validation plan commands (`REQ-004`; `scripts/agent/llm_turn_executor.py`).
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` after commit and push; deploying is the user's decision (`REQ-004`; `scripts/agent/orchestrator.py`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Executor and orchestrator | Unit / Integration | `uv run pytest tests/agent/test_llm_turn_executor.py tests/agent/test_orchestrator.py tests/integration/test_orchestrator_integration.py` | All pass | Pass (see Step 2 runs) |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed lines against master |
| `docs/` | Checkers | `uv run python tools/run_validation_gates.py`; `uv run python tools/generate_reference_table.py --check` | Pass | Gates pass |

## Risks
- **Risk**: A hidden caller of the removed method. → **Mitigation**: Re-run the `rg` search before deleting; stop if a production caller exists.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Executor and caller | Completed | — | 20261223-114810 |  |
| 2 | Descriptions | Completed | — | 20261223-114810 |  |
| 3 | Verification and deployment hand-off | Completed | — | 20261223-114810 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-093724_01_scripts_agent_llm_turn_executor.py.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261223-093724_02_scripts_agent_orchestrator.py.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261223-093724_03_scripts_agent_turn_result.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-093724_04_tests_agent_test_llm_turn_executor.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-093724_05_docs_23_agent_agent_04_01_state-and-persistence-state-model.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-002436_replref002_unused-turn-result-members.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-013013
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/agent/llm_turn_executor.py`, `scripts/agent/orchestrator.py`, `scripts/agent/turn_result.py`, `tests/agent/test_llm_turn_executor.py`, `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/llm_turn_executor.py` | 1, 3 | AC-1 | `tests/agent/test_llm_turn_executor.py` | Explicit in issue |
| REQ-002 | Required Changes; Acceptance Criteria | `scripts/agent/llm_turn_executor.py` | 1, 3 | AC-1 | `tests/agent/test_llm_turn_executor.py` | Explicit in issue |
| REQ-002 | Required Changes; Acceptance Criteria | `scripts/agent/orchestrator.py` | 1, 3 | AC-1 | `tests/agent/test_llm_turn_executor.py` | Explicit in issue |
| REQ-003 | Required Changes; Unresolved Questions | `scripts/agent/turn_result.py` | 2 | AC-2 | `tests/agent/test_llm_turn_executor.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_llm_turn_executor.py` | 1 | AC-1, AC-3 | `tests/agent/test_llm_turn_executor.py` | Explicit in issue |
| REQ-003 | Required Changes; Unresolved Questions | `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | 2 | AC-2 | Compensation field tests; documentation checkers | Confirmed by repository evidence |
| REQ-004 | Constraints | N/A: verification only, no file row | 3 | AC-3 | Single-instance tests | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-093724 -->
