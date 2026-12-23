## Goal
- The session has no `save_many` write path; turn writes go only through `save` and `save_phase_grouped`.

## Priority
Low

## Scope
- **In-Scope**: Remove the empty-list call and `save_many` from the boundary, facade, and repository; move shared-behavior coverage to the remaining writers; remove the stale mocks and wording; update the state model.
- **Out-of-Scope**: Tool execution behavior, `save`, `save_phase_grouped`, and `replace_messages` behavior.
- **Dependencies**: Runs after the degraded-flag Plan (sessref001), which edits the same session module and document, and after the clear-floor Plan (sessref002), which adds a case to the parity test module.
  - **Depends on**: plans/20261223-014541_sessref001_degraded-flag-transition.md | phase all | same session module and state-model document
  - **Depends on**: plans/20261223-014510_sessref002_clear-resets-undo-floor.md | phase all | same parity test module

## Background
Turn writers use `save` and `save_phase_grouped` on the turn boundary. No archived plan decided to keep `save_many`.

## Problem
`AgentSession.save_many` and `SessionMessageRepository.save_many` are reached only by `TurnPersistence.save_many`, which has no production caller, and by `ctx.session.save_many([])` in `tool_runner.py`, which writes nothing.

## Reason for Change
A third write path with its own failure handling must be maintained although nothing uses it.

## Implementation Intent
Remove it at all three layers and move the tests to the live write methods.

## Requirements
- `REQ-001`: The empty-list call is removed and `execute_all_tool_calls` returns without writing when there are no tool calls.
- `REQ-002`: `save_many` no longer exists on `TurnPersistence`, `AgentSession`, or `SessionMessageRepository`.
- `REQ-003`: Comments, docstrings, mocks, and the state model no longer name `save_many`.
- `REQ-004`: Role-guard, ephemeral-filter, strict-mode, no-session, row-count, and transaction coverage is kept on `save`, `save_phase_grouped`, and `replace_messages`; row construction keeps its single owner in the repository.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/tool_runner.py` | Modify: delete the empty-list call and correct the helper docstring that names `save_many()`. | A no-op that bypasses the turn boundary. | `REQ-001`, `REQ-003` / `AC-1`, `AC-2` | `scripts/agent/tool_runner.py` `ctx.session.save_many([])`, `Returns tool_msgs for session.save_many().` (checked in Step 2) | `tests/agent/test_tool_runner.py` | Verified |
| `scripts/agent/turn_persistence.py` | Modify: delete `TurnPersistence.save_many`. | No production caller. | `REQ-002` / `AC-1` | `scripts/agent/turn_persistence.py` `async def save_many(` (checked in Step 2) | `tests/agent/test_turn_persistence.py` | Verified |
| `scripts/agent/session.py` | Modify: delete `AgentSession.save_many`. | No production caller after the two rows above. | `REQ-002` / `AC-1` | `scripts/agent/session.py` `def save_many(` (checked in Step 2) | `tests/agent/test_agent_session.py` | Verified |
| `scripts/agent/session_message_repo.py` | Modify: delete `SessionMessageRepository.save_many` and correct the two docstring or comment mentions. | No production caller. | `REQ-002`, `REQ-003` / `AC-1` | `scripts/agent/session_message_repo.py` `def save_many(`, `save_many's guard`, `Unlike :meth:`save_many`` (checked in Step 2) | `tests/agent/test_session_message_repo.py` | Verified |
| `scripts/agent/tool_round_completion.py` | Modify the module docstring and the comment that name `save_many`. | Stale wording. | `REQ-003` / `AC-1` | `scripts/agent/tool_round_completion.py` `single save_many() path`, `instead of a standalone` (checked in Step 2) | `tests/agent/test_tool_round_completion.py` | Verified |
| `tests/agent/test_session_message_repo.py` | Change the repository cases to exercise `save`, `save_phase_grouped`, and `replace_messages`. | They call the removed method. | `REQ-004` / `AC-3` | `tests/agent/test_session_message_repo.py` `def test_strict_mode_save_many_raises_on_no_session` (checked in Step 2) | itself | Verified |
| `tests/agent/test_agent_session.py` | Change the facade cases to the remaining writers and update the module docstring. | They call the removed method. | `REQ-004` / `AC-3` | `tests/agent/test_agent_session.py` `# ── save_many()` (checked in Step 2) | itself | Verified |
| `tests/agent/test_turn_persistence.py` | Move the boundary failure and count cases to `save_phase_grouped`. | They call the removed method. | `REQ-004` / `AC-3` | `tests/agent/test_turn_persistence.py` `await boundary.save_many(` (checked in Step 2) | itself | Verified |
| `tests/agent/test_undo_db_memory_parity.py` | Change the row seeding to a remaining writer. | It calls the removed method. | `REQ-004` / `AC-3` | `tests/agent/test_undo_db_memory_parity.py` `env.session.save_many(` (checked in Step 2) | itself | Verified |
| `tests/agent/test_regression_undo_artifact.py` | Change the row seeding to a remaining writer. | It calls the removed method. | `REQ-004` / `AC-3` | `tests/agent/test_regression_undo_artifact.py` `session.save_many(` (checked in Step 2) | itself | Verified |
| `tests/agent/test_tool_runner.py` | Change the no-tool-calls case to assert no write and delete the unused mock. | It asserts the removed call. | `REQ-001` / `AC-2` | `tests/agent/test_tool_runner.py` `ctx.session.save_many.assert_called_once_with([])` (checked in Step 2) | itself | Verified |
| `tests/agent/test_tool_round_completion.py` | Replace the `save_many.assert_not_called` case with an assertion on the grouped write. | It would pass vacuously. | `REQ-004` / `AC-3` | `tests/agent/test_tool_round_completion.py` `async def test_no_standalone_save_many_commit` (checked in Step 2) | itself | Verified |
| `tests/agent/test_agent_repl_tool_exec.py` | Modify: delete the unused `save_many` mock. | It names a removed method. | `REQ-003` / `AC-1` | `tests/agent/test_agent_repl_tool_exec.py` `ctx.session.save_many = MagicMock()` (checked in Step 2) | itself | Verified |
| `tests/agent/test_tool_loop_guard_wiring.py` | Modify: delete the unused `save_many` mock. | It names a removed method. | `REQ-003` / `AC-1` | `tests/agent/test_tool_loop_guard_wiring.py` `boundary.save_many = AsyncMock(return_value=None)` (checked in Step 2) | itself | Verified |
| `tests/agent/test_llm_turn_runner.py` | Modify: delete the unused `save_many` mock. | It names a removed method. | `REQ-003` / `AC-1` | `tests/agent/test_llm_turn_runner.py` `boundary.save_many = AsyncMock(return_value=None)` (checked in Step 2) | itself | Verified |
| `tests/integration/test_rag_turn_integration.py` | Modify: delete the unused `save_many` mock. | It names a removed method. | `REQ-003` / `AC-1` | `tests/integration/test_rag_turn_integration.py` `boundary.save_many = AsyncMock(return_value=None)` (checked in Step 2) | itself | Verified |
| `tests/agent/test_orchestrator.py` | Modify the docstring that names `save_many`. | Stale wording. | `REQ-003` / `AC-1` | `tests/agent/test_orchestrator.py` ```save_many``, and ``replace_messages``` (checked in Step 2) | itself | Verified |
| `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | Modify: delete the `save_many(messages)` sentence in the message saving rules, keeping the `replace_messages` sentence. | It describes a removed method. | `REQ-003` / `AC-1` | `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` `save_many(messages)` processes multiple messages (checked in Step 2) | `N/A: documentation` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `plans/done/20261221-103723_sessrev002_compensation-failure-degraded-flag.md` | Keeps one owner of row construction. | `REQ-004` |

## Acceptance Criteria
- `AC-1` (`REQ-002`, `REQ-003`): `rg -n "save_many" scripts tests docs/23_agent` returns no match.
- `AC-2` (`REQ-001`): A round with no tool calls performs no write.
- `AC-3` (`REQ-004`): Cases for role guard, ephemeral filter, strict mode, no session, inserted row count, and all-or-none transaction exist on the remaining writers and pass.

## Tests
- `REQ-001`: Tool runner case.
- `REQ-002`, `REQ-003`: Search.
- `REQ-004`: Ported repository, facade, boundary, and parity cases. List each removed case with the case that replaces it before deleting it.

## Documentation Impact
Update `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` (`REQ-003`), in English.

## Assumptions
- `save_phase_grouped` has no strict-mode raise and no skip counter for a missing session, so those assertions move to `save` (production behavior of either method is unchanged).
- The later ephemeral-predicate Plan (sessref004) is compatible: it edits `replace_messages` conditions only.
- Overlap judgment: sequencing dependency on the degraded-flag and clear-floor Plans (recorded in Scope). Compatible with the gateway Plans (mcpcallref001, mcpcallref002) on the tool runner and its tests, with the capacity-gate Plan (wfref001) on the orchestrator tests, and with the unused-TurnResult-members Plan (replref002) on the state model: each edits other statements.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/tool_runner.py` | Modify | Low | 10 | High (95% single author) | not applicable (rsynced) |
| `scripts/agent/turn_persistence.py` | Modify | Low | 5 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/session.py` | Modify | Low | 9 | High (93% single author) | not applicable (rsynced) |
| `scripts/agent/session_message_repo.py` | Modify | Low | 4 | High (91% single author) | not applicable (rsynced) |
| `scripts/agent/tool_round_completion.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_session_message_repo.py` | Modify | Low | 6 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_agent_session.py` | Modify | Low | 8 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_turn_persistence.py` | Modify | Low | 7 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_undo_db_memory_parity.py` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_regression_undo_artifact.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_tool_runner.py` | Modify | Low | 12 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_tool_round_completion.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_agent_repl_tool_exec.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_tool_loop_guard_wiring.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_llm_turn_runner.py` | Modify | Low | 7 | High (100% single author) | not applicable (rsynced) |
| `tests/integration/test_rag_turn_integration.py` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_orchestrator.py` | Modify | Low | 20 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | Modify | Low | 11 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B: removes methods on three layers.

### Owner decision: keep a bulk write API or remove it
- The Issue's Unresolved Question. The owner's written instruction (`memo-issue.md`) is: "オーナーに確認が必要な事項があれば、事項を詳細に検討し、推奨案ですすめてください。" (examine such items in detail and proceed with the recommended option). The choice below is adopted under that instruction; it is not an individually given approval.
- Option A (chosen): remove. No production caller, no recorded decision to keep it, and `save_phase_grouped` already writes a group in one transaction, so a future bulk need is served by it.
- Option B: keep and record why. Rejected: a speculative path with its own strict-mode and counter handling.

### Change
- Strict-mode difference: only the removed method raised for a batch with no session or invalid roles under strict mode; production never wrote a non-empty batch through it, so no behavior changes.
- Consumer scan (`rg` over `scripts`, `deploy`, `tools`, `tests`): the rows above are every occurrence; the Issue's list missed four mock sites, one integration test, and one docstring.
- Predictable fallout check: files shrink; the generated reference lists no method.

## Implementation steps
1. **Phase 1: Production code**
   - [ ] Delete the call (`REQ-001`, `REQ-003`; `scripts/agent/tool_runner.py`).
   - [ ] Delete the three methods and fix the wording (`REQ-002`, `REQ-003`; `scripts/agent/turn_persistence.py`, `scripts/agent/session.py`, `scripts/agent/session_message_repo.py`, `scripts/agent/tool_round_completion.py`).
2. **Phase 2: Tests**
   - [ ] Change the cases to the remaining writers (`REQ-004`; `tests/agent/test_session_message_repo.py`, `tests/agent/test_agent_session.py`, `tests/agent/test_turn_persistence.py`, `tests/agent/test_undo_db_memory_parity.py`, `tests/agent/test_regression_undo_artifact.py`).
   - [ ] Update the remaining test files (`REQ-001`, `REQ-003`, `REQ-004`; `tests/agent/test_tool_runner.py`, `tests/agent/test_tool_round_completion.py`, `tests/agent/test_agent_repl_tool_exec.py`, `tests/agent/test_tool_loop_guard_wiring.py`, `tests/agent/test_llm_turn_runner.py`, `tests/integration/test_rag_turn_integration.py`, `tests/agent/test_orchestrator.py`).
3. **Phase 3: Documentation**
   - [ ] Delete the sentence (`REQ-003`; `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`).
4. **Phase 4: Verification and deployment hand-off**
   - [ ] Run the Validation plan commands (`REQ-004`; `scripts/agent/session_message_repo.py`).
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` after commit and push; deploying is the user's decision (`REQ-002`; `scripts/agent/session_message_repo.py`).

### Release units
**Unit**: write-path removal | **Phases**: 1, 2 | **Reason**: tests call the removed methods until both change

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Affected agent and integration tests | Unit / Integration | `uv run pytest tests/agent tests/integration/test_rag_turn_integration.py` | No new failure against `tools/known_test_failures_baseline.txt` | Pass (the listed modules, existing cases) |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |

## Risks
- **Risk**: Coverage of shared behavior is lost when a case is deleted. → **Mitigation**: Map each removed case to a replacement before deleting (`AC-3`).
- **Risk**: A caller added by parallel work would break. → **Mitigation**: Re-run the search before deleting; stop on a production caller.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Remove the path | Completed | — | 20261223-114809 |  |
| 2 | Port coverage and drop mocks | Completed | — | 20261223-114809 |  |
| 3 | Update the state model | Completed | — | 20261223-114809 |  |
| 4 | Validate and hand off | Completed | — | 20261223-114809 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-114000_1_scripts_agent_tool_runner.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-114000_2_scripts_agent_turn_persistence.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-114000_3_scripts_agent_session.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-114000_4_scripts_agent_session_message_repo.py.md | 1,4 | Procedure | Completed | — | — |
| implementations/20261223-114000_5_scripts_agent_tool_round_completion.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-114000_9_tests_agent_test_undo_db_memory_parity.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-114000_10_tests_agent_test_regression_undo_artifact.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-114000_13_tests_agent_test_agent_repl_tool_exec.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-114000_14_tests_agent_test_tool_loop_guard_wiring.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-114000_15_tests_agent_test_llm_turn_runner.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-114000_16_tests_integration_test_rag_turn_integration.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-114000_17_tests_agent_test_orchestrator.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-114000_18_docs_23_agent_agent_04_01_state-and-persistence-state-model.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-003102_sessref003_remove-unused-save-many.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-014640
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/agent/tool_runner.py`, `scripts/agent/turn_persistence.py`, `scripts/agent/session.py`, `scripts/agent/session_message_repo.py`, `scripts/agent/tool_round_completion.py`, `tests/agent/test_session_message_repo.py`, `tests/agent/test_agent_session.py`, `tests/agent/test_turn_persistence.py`, `tests/agent/test_undo_db_memory_parity.py`, `tests/agent/test_regression_undo_artifact.py`, `tests/agent/test_tool_runner.py`, `tests/agent/test_tool_round_completion.py`, `tests/agent/test_agent_repl_tool_exec.py`, `tests/agent/test_tool_loop_guard_wiring.py`, `tests/agent/test_llm_turn_runner.py`, `tests/integration/test_rag_turn_integration.py`, `tests/agent/test_orchestrator.py`, `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/tool_runner.py` | 1 | AC-1, AC-2 | `tests/agent/test_tool_runner.py` | Explicit in issue |
| REQ-003 | Required Changes | `scripts/agent/tool_runner.py` | 1 | AC-1, AC-2 | `tests/agent/test_tool_runner.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes; Unresolved Questions | `scripts/agent/turn_persistence.py` | 1 | AC-1 | `tests/agent/test_turn_persistence.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes; Unresolved Questions | `scripts/agent/session.py` | 1 | AC-1 | `tests/agent/test_agent_session.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes; Unresolved Questions | `scripts/agent/session_message_repo.py` | 1, 4 | AC-1 | `tests/agent/test_session_message_repo.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `scripts/agent/session_message_repo.py` | 1, 4 | AC-1 | `tests/agent/test_session_message_repo.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `scripts/agent/tool_round_completion.py` | 1 | AC-1 | `tests/agent/test_tool_round_completion.py` | Confirmed by repository evidence |
| REQ-004 | Acceptance Criteria; Constraints | `tests/agent/test_session_message_repo.py` | 2 | AC-3 | `tests/agent/test_session_message_repo.py` | Confirmed by repository evidence |
| REQ-004 | Acceptance Criteria; Constraints | `tests/agent/test_agent_session.py` | 2 | AC-3 | `tests/agent/test_agent_session.py` | Confirmed by repository evidence |
| REQ-004 | Acceptance Criteria; Constraints | `tests/agent/test_turn_persistence.py` | 2 | AC-3 | `tests/agent/test_turn_persistence.py` | Confirmed by repository evidence |
| REQ-004 | Acceptance Criteria; Constraints | `tests/agent/test_undo_db_memory_parity.py` | 2 | AC-3 | `tests/agent/test_undo_db_memory_parity.py` | Confirmed by repository evidence |
| REQ-004 | Acceptance Criteria; Constraints | `tests/agent/test_regression_undo_artifact.py` | 2 | AC-3 | `tests/agent/test_regression_undo_artifact.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_tool_runner.py` | 2 | AC-2 | `tests/agent/test_tool_runner.py` | Explicit in issue |
| REQ-004 | Acceptance Criteria; Constraints | `tests/agent/test_tool_round_completion.py` | 2 | AC-3 | `tests/agent/test_tool_round_completion.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `tests/agent/test_agent_repl_tool_exec.py` | 2 | AC-1 | `tests/agent/test_agent_repl_tool_exec.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `tests/agent/test_tool_loop_guard_wiring.py` | 2 | AC-1 | `tests/agent/test_tool_loop_guard_wiring.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `tests/agent/test_llm_turn_runner.py` | 2 | AC-1 | `tests/agent/test_llm_turn_runner.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `tests/integration/test_rag_turn_integration.py` | 2 | AC-1 | `tests/integration/test_rag_turn_integration.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `tests/agent/test_orchestrator.py` | 2 | AC-1 | `tests/agent/test_orchestrator.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | 3 | AC-1 | Search | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-114000 -->
