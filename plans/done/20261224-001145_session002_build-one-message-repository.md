## Goal
- Build one message repository per session and pass the session id to the writes that need it.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other file.
- **Dependencies**: session001 (same files and tests).

## Background
- The `_message_repo` property rebinds by `session_id`, `start()` constructs another one, and class-level defaults support it.
- Only `save` and `save_phase_grouped` use the bound id; most methods take `session_id` as an argument.

## Problem
Property, setter, and class defaults exist only to serve the rebinding.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Replace the rebinding property and class defaults with a single instance built in `__init__`.

## Requirements
- `REQ-001`: `AgentSession` constructs exactly one `SessionMessageRepository` for its lifetime and the repository holds no session id.
- `REQ-002`: Every write uses the current session id.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/session.py` | Modify: construct `_message_repo` in `__init__`, remove the property, setter, class defaults and the construction in `start`, and pass `self.session_id` to `save` and `save_phase_grouped`. | The rebinding exists only because the repository stores the id. | REQ-001, REQ-002; AC-1, AC-2 | AgentSession._message_repo, start (checked in Step 2) | `tests/agent/test_agent_session.py`, `tests/agent/test_session_restore.py` | Verified |
| `scripts/agent/session_message_repo.py` | Modify: remove the `session_id` constructor argument and make it the first parameter of `save` and `save_phase_grouped`. | Only these two methods use the bound id. | REQ-001, REQ-002; AC-1, AC-2 | SessionMessageRepository.save, save_phase_grouped (checked in Step 2) | `tests/agent/test_session_message_repo.py` | Verified |
| `tests/agent/test_session_message_repo.py` | Modify: construct without a session id and pass it to `save` and `save_phase_grouped`. | The signatures change. | REQ-001, REQ-002; AC-1, AC-2 | SessionMessageRepository constructions and repo.save calls in the file (checked in Step 2) | `tests/agent/test_session_message_repo.py` | Verified |
| `tests/agent/test_turn_persistence.py` | Modify: construct the repository without a session id in `_boundary`. | The constructor changes. | REQ-001; AC-1 | _boundary helper (checked in Step 2) | `tests/agent/test_turn_persistence.py` | Verified |
| `tests/agent/test_orchestrator.py` | Modify: construct the repository without a session id. | The constructor changes. | REQ-001; AC-1 | SessionMessageRepository(1, ...) (checked in Step 2) | `tests/agent/test_orchestrator.py` | Verified |
| `tests/agent/test_llm_turn_runner.py` | Modify: construct without a session id and give the counting `save` wrapper the new signature. | The signatures change. | REQ-001, REQ-002; AC-1, AC-2 | real_save and _counting_save (checked in Step 2) | `tests/agent/test_llm_turn_runner.py` | Verified |
| `tests/agent/test_tool_round_completion.py` | Modify: construct without a session id and give the counting `save_phase_grouped` wrapper the new signature. | The signatures change. | REQ-001, REQ-002; AC-1, AC-2 | real_spg and _counting_spg (checked in Step 2) | `tests/agent/test_tool_round_completion.py` | Verified |
| `tests/agent/test_ephemeral_filtering_security.py` | Modify: construct the repository without a session id. | The constructor changes. | REQ-001; AC-1 | repository fixture (checked in Step 2) | `tests/agent/test_ephemeral_filtering_security.py` | Verified |
| `tests/agent/test_history_compression_consistency.py` | Modify: construct without a session id and pass it to `repo.save`. | The signatures change. | REQ-001, REQ-002; AC-1, AC-2 | rg 'repo.save' in the file (checked in Step 2) | `tests/agent/test_history_compression_consistency.py` | Verified |
| `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | Modify: replace the repository-rebuild sentence with a statement that writes take the current session id. | Rebinding no longer exists. | REQ-001, REQ-002; AC-1, AC-2 | session_id mutable on restore paragraph (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/23_agent/agent_09_01_data-layer-session-db.md` | Modify: replace the lazy rebinding paragraph with the single-instance rule. | Rebinding no longer exists. | REQ-001, REQ-002; AC-1, AC-2 | Session Message Persistence section (checked in Step 2) | N/A: no test covers it | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/check_tool_descriptions_sync.py` | N/A | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg 'SessionMessageRepository\(' scripts` shows one construction and `rg 'def _message_repo' scripts` finds nothing.
- `AC-2` (`REQ-002`): Session start and restore tests show rows attributed to the current id.

## Tests
- tests/agent/test_session_message_repo.py
- tests/agent/test_turn_persistence.py
- tests/agent/test_orchestrator.py
- tests/agent/test_llm_turn_runner.py
- tests/agent/test_tool_round_completion.py
- tests/agent/test_ephemeral_filtering_security.py
- tests/agent/test_history_compression_consistency.py

## Documentation Impact
agent_04_01 and agent_09_01 are updated.

## Assumptions
- Session001 has already removed the counters that depended on instance replacement.
- The owner's `memo-issue.md` instruction of 2026-12-23 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/session.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/agent/session_message_repo.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_session_message_repo.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_turn_persistence.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_orchestrator.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_llm_turn_runner.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_tool_round_completion.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_ephemeral_filtering_security.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_history_compression_consistency.py` | Modify | Low | N/A | N/A | rsynced |
| `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | Modify | Low | N/A | N/A | not applicable |
| `docs/23_agent/agent_09_01_data-layer-session-db.md` | Modify | Low | N/A | N/A | not applicable |

## Design
The attribute keeps the name `_message_repo`, so existing `patch.object(session._message_repo, ...)` tests keep working. A `None` session id keeps the current skip-and-warn path.

## Implementation steps
1. **Phase 1: Pass session id**
   - [ ] Change the repository signatures and the session wiring. (REQ-001, REQ-002; `scripts/agent/session.py`, `scripts/agent/session_message_repo.py`)
2. **Phase 2: Update tests and docs**
   - [ ] Adjust constructions, calls and text. (REQ-001, REQ-002; `tests/agent/test_session_message_repo.py`, `tests/agent/test_turn_persistence.py`, `tests/agent/test_orchestrator.py`, `tests/agent/test_llm_turn_runner.py`, `tests/agent/test_tool_round_completion.py`, `tests/agent/test_ephemeral_filtering_security.py`, `tests/agent/test_history_compression_consistency.py`, `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`, `docs/23_agent/agent_09_01_data-layer-session-db.md`)

### Release units
**Unit**: change | **Phases**: 1,2 | **Reason**: removing the source symbols and updating their tests cannot pass validation separately

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed tests | Unit/Integration | uv run pytest tests/agent/test_session_message_repo.py tests/agent/test_turn_persistence.py tests/agent/test_orchestrator.py tests/agent/test_llm_turn_runner.py tests/agent/test_tool_round_completion.py tests/agent/test_ephemeral_filtering_security.py tests/agent/test_history_compression_consistency.py | all pass | Not run at plan time |
| repository | Full suite | uv run pytest | all pass | Not run at plan time |
| scripts and tests | Static | uv run ruff check scripts tests; uv run mypy; uv run lint-imports | no new findings | Not run at plan time |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: Positional argument shift could silently pass a role as the session id → **Mitigation**: Update every call found by `rg` and rely on mypy and the targeted tests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Pass session id | Completed | — | 20261224-013347 |  |
| 2 | Update tests and docs | Completed | — | 20261224-013347 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-003504_01_scripts_agent_session.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003504_02_scripts_agent_session_message_repo.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003504_04_tests_agent_test_turn_persistence.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-003504_05_tests_agent_test_orchestrator.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-003504_06_tests_agent_test_llm_turn_runner.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-003504_07_tests_agent_test_tool_round_completion.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-003504_08_tests_agent_test_ephemeral_filtering_security.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-003504_09_tests_agent_test_history_compression_consistency.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-003504_10_docs_23_agent_agent_04_01_state-and-persistence-state-model.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-003504_11_docs_23_agent_agent_09_01_data-layer-session-db.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-234643_session002_build-one-message-repository.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-001145
- **Evidence revision**: dc7083ebf79fed6e91f145d7828402aabc59933a
- **Related target files**: `scripts/agent/session.py`, `scripts/agent/session_message_repo.py`, `tests/agent/test_session_message_repo.py`, `tests/agent/test_turn_persistence.py`, `tests/agent/test_orchestrator.py`, `tests/agent/test_llm_turn_runner.py`, `tests/agent/test_tool_round_completion.py`, `tests/agent/test_ephemeral_filtering_security.py`, `tests/agent/test_history_compression_consistency.py`, `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`, `docs/23_agent/agent_09_01_data-layer-session-db.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/session.py` | 1 | AC-1, AC-2 | `tests/agent/test_agent_session.py`, `tests/agent/test_session_restore.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/agent/session.py` | 1 | AC-1, AC-2 | `tests/agent/test_agent_session.py`, `tests/agent/test_session_restore.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/session_message_repo.py` | 1 | AC-1, AC-2 | `tests/agent/test_session_message_repo.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/agent/session_message_repo.py` | 1 | AC-1, AC-2 | `tests/agent/test_session_message_repo.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_session_message_repo.py` | 2 | AC-1, AC-2 | `tests/agent/test_session_message_repo.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/agent/test_session_message_repo.py` | 2 | AC-1, AC-2 | `tests/agent/test_session_message_repo.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_turn_persistence.py` | 2 | AC-1 | `tests/agent/test_turn_persistence.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_orchestrator.py` | 2 | AC-1 | `tests/agent/test_orchestrator.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_llm_turn_runner.py` | 2 | AC-1, AC-2 | `tests/agent/test_llm_turn_runner.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/agent/test_llm_turn_runner.py` | 2 | AC-1, AC-2 | `tests/agent/test_llm_turn_runner.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_tool_round_completion.py` | 2 | AC-1, AC-2 | `tests/agent/test_tool_round_completion.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/agent/test_tool_round_completion.py` | 2 | AC-1, AC-2 | `tests/agent/test_tool_round_completion.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_ephemeral_filtering_security.py` | 2 | AC-1 | `tests/agent/test_ephemeral_filtering_security.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_history_compression_consistency.py` | 2 | AC-1, AC-2 | `tests/agent/test_history_compression_consistency.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/agent/test_history_compression_consistency.py` | 2 | AC-1, AC-2 | `tests/agent/test_history_compression_consistency.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | 2 | AC-1, AC-2 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | 2 | AC-1, AC-2 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `docs/23_agent/agent_09_01_data-layer-session-db.md` | 2 | AC-1, AC-2 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/23_agent/agent_09_01_data-layer-session-db.md` | 2 | AC-1, AC-2 | targeted tests | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-003504 -->
