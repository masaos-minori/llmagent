## Goal
- Remove session and message-repository members that only tests reach.

## Priority
Medium

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other file.
- **Dependencies**: N/A: none.

## Background
- `AgentSession.replace_messages` has no production caller; persistence uses `replace_session_messages`.
- `strict_mode`, `roles_source`, and the `skipped_*`/`stat_skipped_*` counters have no production reader; the only construction is in `context.py` with `db_config` only.
- `AgentSession.clear_degraded` has no caller and its docstring says so.

## Problem
Test-only surface makes the session API look larger than it is.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Delete the members and their tests while keeping the skip warnings and `get_valid_roles`.

## Requirements
- `REQ-001`: `AgentSession.replace_messages` and `clear_degraded` are removed; the repository `replace_messages` stays.
- `REQ-002`: `strict_mode`, `roles_source` and the skipped-row counters are removed from the session and the repository.
- `REQ-003`: A skipped write still logs a warning.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/session.py` | Modify: remove `replace_messages`, `clear_degraded`, `strict_mode`, both skipped-count properties and the docstring references to them. | No production reader or caller. | REQ-001, REQ-002; AC-1, AC-2 | context.py constructs AgentSession(db_config=...) only (checked in Step 2) | `tests/agent/test_agent_session.py` | Verified |
| `scripts/agent/session_message_repo.py` | Modify: remove `strict_mode`, `roles_source` and both counters, keep the warnings, and rewrite the affected docstrings. | Only tests set or read them. | REQ-002, REQ-003; AC-2, AC-3 | SessionMessageRepository.__init__, save, replace_messages, save_phase_grouped (checked in Step 2) | `tests/agent/test_session_message_repo.py` | Verified |
| `scripts/agent/turn_persistence.py` | Modify: correct the module docstring that names the session `replace_messages`. | The method is removed. | REQ-001; AC-1 | module docstring write-routing paragraph (checked in Step 2) | `tests/agent/test_turn_persistence.py` | Verified |
| `tests/agent/test_agent_session.py` | Modify: delete the `clear_degraded` and `TestReplaceMessages` tests and assert skip warnings instead of counters. | The members are removed. | REQ-001, REQ-002, REQ-003; AC-1, AC-2, AC-3 | test_clear_degraded_resets_the_current_session, TestReplaceMessages (checked in Step 2) | `tests/agent/test_agent_session.py` | Verified |
| `tests/agent/test_session_message_repo.py` | Modify: delete the strict-mode, custom-roles, counter and session `replace_messages` tests and keep warning assertions. | The members are removed. | REQ-001, REQ-002, REQ-003; AC-1, AC-2, AC-3 | strict_mode, roles_source and stat_skipped uses in the file (checked in Step 2) | `tests/agent/test_session_message_repo.py` | Verified |
| `tests/agent/test_session_restore.py` | Modify: replace the two counter assertions with the existing log-record check. | The counters are removed. | REQ-002, REQ-003; AC-2, AC-3 | skipped_no_session_count assertions (checked in Step 2) | `tests/agent/test_session_restore.py` | Verified |
| `tests/agent/test_history_compression_consistency.py` | Modify: route the stand-in boundary and the round-trip test through `replace_session_messages`. | The session `replace_messages` is removed. | REQ-001; AC-1 | _Boundary.replace_messages and the restore round-trip test (checked in Step 2) | `tests/agent/test_history_compression_consistency.py` | Verified |
| `tests/agent/services/test_conversation_service.py` | Modify: remove the `ctx.session.replace_messages.assert_not_called()` line. | It names a removed method and can no longer fail meaningfully. | REQ-001; AC-1 | clear_conversation test (checked in Step 2) | `tests/agent/services/test_conversation_service.py` | Verified |
| `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | Modify: update the message saving rules and the repository-rebuild paragraph to drop counters and strict mode and name `replace_session_messages`. | It documents removed members. | REQ-001, REQ-002, REQ-003; AC-1, AC-2, AC-3 | Message Saving Rules section and the session_id restore paragraph (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/23_agent/agent_09_01_data-layer-session-db.md` | Modify: remove `strict_mode` and counter statements while keeping the warning behavior. | It documents removed members. | REQ-002, REQ-003; AC-2, AC-3 | Session Message Persistence section (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/23_agent/agent_12_reference-api.md` | Modify: delete the Skip Counters and Strict Mode bullets of AgentSession and the counter mention under On Failure. | It documents removed members. | REQ-002; AC-2 | AgentSession section (checked in Step 2) | N/A: no test covers it | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/context.py` | Only production construction of AgentSession. | REQ-002 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg -e 'clear_degraded' -e 'session\.replace_messages' scripts tests` finds nothing and repository-level compression tests pass.
- `AC-2` (`REQ-002`): `rg -e 'strict_mode' -e 'roles_source' -e 'skipped_no_session' -e 'skipped_invalid_role' scripts/agent/session.py scripts/agent/session_message_repo.py tests/agent` finds nothing that refers to the session or message repository.
- `AC-3` (`REQ-003`): Tests assert the warning for a missing session id and for an invalid role.

## Tests
- tests/agent/test_agent_session.py
- tests/agent/test_session_message_repo.py
- tests/agent/test_session_restore.py
- tests/agent/test_history_compression_consistency.py
- tests/agent/services/test_conversation_service.py

## Documentation Impact
agent_04_01, agent_09_01 and agent_12 are updated; generated references are unaffected.

## Assumptions
- No script outside the repository constructs `AgentSession(strict_mode=True)`.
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
| `scripts/agent/turn_persistence.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_agent_session.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_session_message_repo.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_session_restore.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_history_compression_consistency.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/services/test_conversation_service.py` | Modify | Low | N/A | N/A | rsynced |
| `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | Modify | Low | N/A | N/A | not applicable |
| `docs/23_agent/agent_09_01_data-layer-session-db.md` | Modify | Low | N/A | N/A | not applicable |
| `docs/23_agent/agent_12_reference-api.md` | Modify | Low | N/A | N/A | not applicable |

## Design
The repository validates roles against `_DEFAULT_VALID_ROLES`; `get_valid_roles` returns it. No-session and invalid-role paths log and return the same values as before.

## Implementation steps
1. **Phase 1: Remove members**
   - [ ] Delete the members and fix docstrings. (REQ-001, REQ-002, REQ-003; `scripts/agent/session.py`, `scripts/agent/session_message_repo.py`, `scripts/agent/turn_persistence.py`)
2. **Phase 2: Update tests and docs**
   - [ ] Rewrite tests and documents. (REQ-001, REQ-002, REQ-003; `tests/agent/test_agent_session.py`, `tests/agent/test_session_message_repo.py`, `tests/agent/test_session_restore.py`, `tests/agent/test_history_compression_consistency.py`, `tests/agent/services/test_conversation_service.py`, `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`, `docs/23_agent/agent_09_01_data-layer-session-db.md`, `docs/23_agent/agent_12_reference-api.md`)

### Release units
**Unit**: change | **Phases**: 1,2 | **Reason**: removing the source symbols and updating their tests cannot pass validation separately

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed tests | Unit/Integration | uv run pytest tests/agent/test_agent_session.py tests/agent/test_session_message_repo.py tests/agent/test_session_restore.py tests/agent/test_history_compression_consistency.py tests/agent/services/test_conversation_service.py | all pass | Not run at plan time |
| repository | Full suite | uv run pytest | all pass | Not run at plan time |
| scripts and tests | Static | uv run ruff check scripts tests; uv run mypy; uv run lint-imports | no new findings | Not run at plan time |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: Deleting strict-mode tests drops coverage of the skip paths → **Mitigation**: Keep or add warning assertions for both skip reasons.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Remove members | Completed | — | 20261224-013300 |  |
| 2 | Update tests and docs | Completed | — | 20261224-013300 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-003442_01_scripts_agent_session.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003442_02_scripts_agent_session_message_repo.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003442_03_scripts_agent_turn_persistence.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003442_06_tests_agent_test_session_restore.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-003442_07_tests_agent_test_history_compression_consistency.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-003442_08_tests_agent_services_test_conversation_service.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-003442_09_docs_23_agent_agent_04_01_state-and-persistence-state-model.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-003442_10_docs_23_agent_agent_09_01_data-layer-session-db.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-003442_11_docs_23_agent_agent_12_reference-api.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-234642_session001_remove-unused-session-members.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-001139
- **Evidence revision**: dc7083ebf79fed6e91f145d7828402aabc59933a
- **Related target files**: `scripts/agent/session.py`, `scripts/agent/session_message_repo.py`, `scripts/agent/turn_persistence.py`, `tests/agent/test_agent_session.py`, `tests/agent/test_session_message_repo.py`, `tests/agent/test_session_restore.py`, `tests/agent/test_history_compression_consistency.py`, `tests/agent/services/test_conversation_service.py`, `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`, `docs/23_agent/agent_09_01_data-layer-session-db.md`, `docs/23_agent/agent_12_reference-api.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/session.py` | 1 | AC-1, AC-2 | `tests/agent/test_agent_session.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/agent/session.py` | 1 | AC-1, AC-2 | `tests/agent/test_agent_session.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/agent/session_message_repo.py` | 1 | AC-2, AC-3 | `tests/agent/test_session_message_repo.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `scripts/agent/session_message_repo.py` | 1 | AC-2, AC-3 | `tests/agent/test_session_message_repo.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/turn_persistence.py` | 1 | AC-1 | `tests/agent/test_turn_persistence.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_agent_session.py` | 2 | AC-1, AC-2, AC-3 | `tests/agent/test_agent_session.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/agent/test_agent_session.py` | 2 | AC-1, AC-2, AC-3 | `tests/agent/test_agent_session.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `tests/agent/test_agent_session.py` | 2 | AC-1, AC-2, AC-3 | `tests/agent/test_agent_session.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_session_message_repo.py` | 2 | AC-1, AC-2, AC-3 | `tests/agent/test_session_message_repo.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/agent/test_session_message_repo.py` | 2 | AC-1, AC-2, AC-3 | `tests/agent/test_session_message_repo.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `tests/agent/test_session_message_repo.py` | 2 | AC-1, AC-2, AC-3 | `tests/agent/test_session_message_repo.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/agent/test_session_restore.py` | 2 | AC-2, AC-3 | `tests/agent/test_session_restore.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `tests/agent/test_session_restore.py` | 2 | AC-2, AC-3 | `tests/agent/test_session_restore.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_history_compression_consistency.py` | 2 | AC-1 | `tests/agent/test_history_compression_consistency.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/services/test_conversation_service.py` | 2 | AC-1 | `tests/agent/services/test_conversation_service.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | 2 | AC-1, AC-2, AC-3 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | 2 | AC-1, AC-2, AC-3 | targeted tests | Confirmed by repository evidence |
| REQ-003 | Required Changes | `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | 2 | AC-1, AC-2, AC-3 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/23_agent/agent_09_01_data-layer-session-db.md` | 2 | AC-2, AC-3 | targeted tests | Confirmed by repository evidence |
| REQ-003 | Required Changes | `docs/23_agent/agent_09_01_data-layer-session-db.md` | 2 | AC-2, AC-3 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/23_agent/agent_12_reference-api.md` | 2 | AC-2 | targeted tests | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-003442 -->
