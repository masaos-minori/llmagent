## Goal
- After `/clear`, the in-memory undo floor is zero, so turns added afterwards can be undone.

## Priority
Medium

## Scope
- **In-Scope**: Reset `ctx.conv.undo_floor` in the non-`new_session` path of `clear_conversation()` and add unit and end-to-end tests.
- **Out-of-Scope**: The persisted `sessions.undo_floor_message_id` and stored rows, compression, `/session load`, and database deletion behavior.
- **Dependencies**: N/A: none

## Background
The history-compression state document says `/clear` resets the in-memory undo floor while the persisted boundary is unchanged. An archived plan required it and marked it completed, but the assignment was never made.

## Problem
`clear_conversation()` truncates `ctx.conv.history` but keeps `ctx.conv.undo_floor`. `undo_last_turn` searches only indexes from the floor upward, so after a compression followed by `/clear`, `/undo` reports that nothing can be undone.

## Reason for Change
Documented behavior is not implemented and `/undo` fails for legitimate new turns.

## Implementation Intent
Reset the in-memory floor together with the history truncation.

## Requirements
- `REQ-001`: `clear_conversation()` without `new_session` sets `ctx.conv.undo_floor` to zero.
- `REQ-002`: A turn added after `/clear` can be undone, and `/undo` with no new turn stays blocked.
- `REQ-003`: The persisted boundary and stored rows are not changed by `/clear`.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/services/conversation_service.py` | Modify the non-`new_session` path to set the undo floor to zero next to the history truncation. | The assignment is missing. | `REQ-001` / `AC-1` | `scripts/agent/services/conversation_service.py` `ctx.conv.history = ctx.conv.history[:1]` with no `undo_floor` assignment (checked in Step 2) | `tests/agent/services/test_conversation_service.py`, `tests/agent/test_undo_db_memory_parity.py` | Verified |
| `tests/agent/services/test_conversation_service.py` | Add a case that starts from a non-zero floor and asserts zero after `/clear`. | No coverage of the floor. | `REQ-001` / `AC-1` | `tests/agent/services/test_conversation_service.py` `class TestClearConversation` (checked in Step 2) | itself | Verified |
| `tests/agent/test_undo_db_memory_parity.py` | Add an end-to-end case: non-zero floor, `/clear`, a new turn, undo succeeds, earlier rows and the persisted boundary unchanged. | The acceptance needs the real database. | `REQ-002`, `REQ-003` / `AC-2`, `AC-3` | `tests/agent/test_undo_db_memory_parity.py` `class TestUndoParity` uses a real session database (checked in Step 2) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/services/undo_service.py` | The search range starts at `ctx.conv.undo_floor`. | `REQ-002` |
| `scripts/agent/session_message_repo.py` | `undo_last_turn` deletes only rows above the persisted boundary, so a zero memory floor cannot delete older rows. | `REQ-003` |
| `docs/23_agent/agent_04_02_state-and-persistence-history-compression.md` | Already states the intended behavior. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): After `/clear`, `ctx.conv.undo_floor` is 0.
- `AC-2` (`REQ-002`): A turn added after `/clear` is removed by `/undo` from memory and database; `/undo` right after `/clear` is blocked.
- `AC-3` (`REQ-003`): `sessions.undo_floor_message_id` and the pre-clear rows are identical before and after `/clear` and the undo.

## Tests
- `REQ-001`: Unit case.
- `REQ-002`, `REQ-003`: End-to-end case; write it first and see it fail.

## Documentation Impact
N/A: the history-compression state document already states the behavior.

## Assumptions
- Rows written after `/clear` have `message_id` above the persisted boundary, so the database delete returns only the new turn.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/services/conversation_service.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/services/test_conversation_service.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/test_undo_db_memory_parity.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
- Path A: three files, no interface change. One assignment in the service.

## Implementation steps
1. **Phase 1: Fix**
   - [ ] Set the floor to zero (`REQ-001`; `scripts/agent/services/conversation_service.py`).
2. **Phase 2: Tests**
   - [ ] Add the unit and end-to-end cases (`REQ-001`, `REQ-002`, `REQ-003`; `tests/agent/services/test_conversation_service.py`, `tests/agent/test_undo_db_memory_parity.py`).
3. **Phase 3: Verification and deployment hand-off**
   - [ ] Run the Validation plan commands (`REQ-002`; `scripts/agent/services/conversation_service.py`).
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` after commit and push; deploying is the user's decision (`REQ-001`; `scripts/agent/services/conversation_service.py`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Conversation and undo tests | Unit / Integration | `uv run pytest tests/agent/services/test_conversation_service.py tests/agent/test_undo_db_memory_parity.py` | All pass | Pass (existing cases) |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |

## Risks
- **Risk**: Undo could reach messages covered by the persisted compression boundary. → **Mitigation**: The database delete is gated by the persisted boundary; the end-to-end case checks the pre-clear rows.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Reset the floor | Completed | — | 20261223-113906 |  |
| 2 | Add cases | Completed | — | 20261223-113906 |  |
| 3 | Validate and hand off | Completed | — | 20261223-113906 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-113718_1_scripts_agent_services_conversation_service.py.md | 1,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-003101_sessref002_clear-resets-undo-floor.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-014510
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/agent/services/conversation_service.py`, `tests/agent/services/test_conversation_service.py`, `tests/agent/test_undo_db_memory_parity.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/services/conversation_service.py` | 1, 3 | AC-1 | `tests/agent/services/test_conversation_service.py`, `tests/agent/test_undo_db_memory_parity.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/services/test_conversation_service.py` | 2 | AC-1 | `tests/agent/services/test_conversation_service.py` | Confirmed by repository evidence |
| REQ-002 | Acceptance Criteria | `tests/agent/test_undo_db_memory_parity.py` | 2 | AC-2, AC-3 | `tests/agent/test_undo_db_memory_parity.py` | Explicit in issue |
| REQ-003 | Constraints | `tests/agent/test_undo_db_memory_parity.py` | 2 | AC-2, AC-3 | `tests/agent/test_undo_db_memory_parity.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-113718 -->
