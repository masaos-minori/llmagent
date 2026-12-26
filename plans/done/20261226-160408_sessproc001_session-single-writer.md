## Goal
- Allow only one process at a time to work on a session, so that compensation, delete, and purge cannot remove rows another process is using.

## Priority
High

## Scope
- **In-Scope**: A per-session advisory lock, its use by start, load, clear, delete, and purge, and a clear error for a session that no longer exists.
- **Out-of-Scope**: Multi-writer support; a process-wide single-instance lock; hosts sharing a database over a network filesystem.
- **Dependencies**: N/A: none. The sessturn001 Plan changes turn persistence and lands first.
  - **Depends on**: plans/20261226-160316_sessturn001_interrupted-turn-records.md | phase all | both change turn persistence failure handling

## Background
ADR-021 lists a single agent process as an assumption.

## Problem
- Confirmed by reading code: `delete_messages_from` in `scripts/agent/session_message_repo.py` deletes every row above the marker for the session, so a rollback in one process removes turns committed by another on the same session.
- Confirmed by reading code: after another process deletes the current session, each message write fails the foreign key (`IntegrityError`), the compensation delete then succeeds, so the session is not marked degraded and every later turn fails the same way.
- Confirmed by reading code: `/session delete` refuses only the caller's own session, and `purge_old_sessions` in `scripts/db/maintenance.py` exempts only the caller's session, so another process's session in use can be removed.
- Confirmed: nothing under `scripts/` takes a process or session lock, although ADR-021 assumes a single agent process.

## Reason for Change
Found by a review of session and long-term memory handling on 2026-12-26 (commit 8cc85d860). The behavior affects data integrity, security, or correctness of what the agent remembers and sends to the model.

## Implementation Intent
Hold a `flock` per session for as long as it is current. The kernel releases it when the process ends, so a crash leaves nothing to clean up.

## Requirements
- `REQ-001`: A lock module MUST provide a non-blocking per-session exclusive `flock` on a file under `<session_db_path>.lock.d/`, released on close or process exit.
- `REQ-002`: Starting, loading, and clearing MUST hold the lock of the current session; a locked target MUST be refused with the old session and its lock unchanged, and a rolled-back transition MUST release the new lock.
- `REQ-003`: `/session delete` and the retention purge MUST NOT delete a session locked by another process.
- `REQ-004`: A write to a session whose row no longer exists MUST produce a message that names the condition and says to start a new session with `/clear new`, and MUST mark the session degraded.
- `REQ-005`: The documents MUST state how the single-writer assumption is enforced and its limits.

## Implementation Target Files
**Freeze status**: Frozen
**Task path**: B
Amended 2026-12-26 (fallout): added scripts/agent/repl_input_loop.py — The REPL prints a fixed persistence message, so the guidance never reaches the user.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/shared/session_lock.py` | Create: per-session lock and a try-lock probe. | No lock exists; `db` may import only `shared`. | REQ-001 | No `flock` for sessions under `scripts/` (checked in Step 2) | `tests/shared/test_session_lock.py` | Verified |
| `scripts/agent/session.py` | Modify `AgentSession` to claim and release the lock on start, switch, and delete. | It owns the current session id. | REQ-002, REQ-003 | `start`, `switch_session`, `restore_identity`, `delete_session` (checked in Step 3) | `tests/agent/test_agent_session.py` | Verified |
| `scripts/agent/services/session_transition.py` | Modify `load`, `clear_new`, and the rollback path to claim before restoring and release afterwards. | A transition changes the current session. | REQ-002 | `load`, `clear_new`, `_rollback`, `_discard_unused_session` (checked in Step 3) | `tests/agent/services/test_session_transition.py` | Verified |
| `scripts/agent/session_message_repo.py` | Modify: raise a typed missing-session error on the foreign key failure. | A raw integrity error reaches the user. | REQ-004 | `INSERT INTO messages` (checked in Step 3) | `tests/agent/test_agent_session.py` | Verified |
| `scripts/agent/turn_persistence.py` | Modify: mark the session degraded and keep the guidance message for that error. | The boundary reports persistence failures. | REQ-004 | `mark_degraded` calls (checked in Step 3) | `tests/agent/test_agent_session.py` | Verified |
| `scripts/agent/commands/cmd_session.py` | Modify: report a locked session for load and delete. | The user needs the reason. | REQ-002, REQ-003 | `self._ctx.session.delete_session(sid)` (checked in Step 3) | `tests/agent/commands/test_agent_cmd_session.py` | Verified |
| `scripts/db/maintenance.py` | Modify `purge_old_sessions` and its two delete rules to skip locked sessions. | It exempts only the caller's session. | REQ-003 | `keep_session_id` (checked in Step 2) | `tests/db/test_db_maintenance.py` | Verified |
| `scripts/agent/services/db_maintenance_service.py` | Modify: pass the lock probe to the purge. | It is the purge caller in the agent. | REQ-003 | `purge_old_sessions(` call (checked in Step 3) | `tests/db/test_db_maintenance.py` | Verified |
| `tests/shared/test_session_lock.py` | Create: lock exclusion and release tests. | New module. | REQ-001 | Directory `tests/shared` exists (checked in Step 3) | itself | Verified |
| `tests/agent/test_agent_session.py` | Modify: two-instance and missing-session tests. | New behavior. | REQ-002, REQ-004 | Existing session tests (checked in Step 3) | itself | Verified |
| `tests/agent/services/test_session_transition.py` | Modify: refused-load and rollback tests. | New behavior. | REQ-002 | Existing transition tests (checked in Step 3) | itself | Verified |
| `tests/db/test_db_maintenance.py` | Modify: purge-skips-locked test. | New behavior. | REQ-003 | Purge tests (checked in Step 3) | itself | Verified |
| `tests/agent/commands/test_agent_cmd_session.py` | Modify: locked delete and load messages. | New behavior. | REQ-002, REQ-003 | Session command tests (checked in Step 3) | itself | Verified |
| `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | Modify the concurrency and persistence text. | Enforcement is new. | REQ-005 | State model document (checked in Step 3) | N/A: documentation only | Verified |
| `docs/10_adr/adr_02_02_021_agent-context-assembly-and-reduction.md` | Modify the environment assumption to name the enforcement, without changing the decision. | ADR assumption is unenforced today. | REQ-005 | `Target environment: a single host, a single Agent process` (checked in Step 2) | N/A: documentation only | Verified |
| `scripts/agent/repl_input_loop.py` | Modify: show the missing-session guidance after a turn that was not persisted. | The REPL prints a fixed persistence message, so the guidance never reaches the user. | REQ-004 / AC-4 | write_turn_not_persisted in the ConversationPersistenceError handler | `tests/agent/test_agent_session.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/context.py` | The only `AgentSession` construction. | REQ-002 |
| `scripts/agent/session_store_repo.py` | Delete statement owner. | REQ-003 |
| `tests/integration/test_standard_config_integration.py` | Calls the purge; must still pass. | REQ-003 |

## Acceptance Criteria
- `AC-1` (REQ-001): A second lock attempt on the same session fails while the first holds it and succeeds after the holder process exits.
- `AC-2` (REQ-002): A second instance cannot load a session in use and keeps its own session.
- `AC-3` (REQ-003): Delete and purge leave a locked session in place.
- `AC-4` (REQ-004): Saving to a deleted session yields the guidance message and a degraded session.
- `AC-5` (REQ-005): Both documents describe the lock and its single-host limit.

## Tests
- REQ-001: exclusion, release on close, release on killed child process.
- REQ-002: load of a held session; failed transition releases the new claim.
- REQ-003: delete and both purge rules with a held session.
- REQ-004: two repository instances, delete then save.
- REQ-005: documentation gates.

## Documentation Impact
The state model document and ADR-021 (REQ-005).

## Assumptions
- The session database is on a local filesystem, where `flock` works.
- Lock files are never unlinked, which avoids an unlink race; they are empty.
- Compatible overlap with the open mypy-cleanup Plans (tmdb001, tmagent001, tmagent002): they make type-only edits to shared test files; new test code of this Plan is written mypy-clean, and whichever lands second rebases.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Owner decision taken (recommended option): per-session lock, not process-wide, so two REPLs on different sessions keep working. | N/A: decided | N/A: decided | False |
| UNK-02 | Whether the ADR-021 assumption wording counts as an ADR change needing formal approval. | Maintainer judgment | Ask the maintainer before editing the ADR; the ADR step is gated on the answer and nothing here claims approval | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/shared/session_lock.py` | Create | Low: new | N/A (new) | N/A (new) | not applicable (not deployed) |
| `scripts/agent/session.py` | Modify | High: every session start and switch | 14 | High (94% single author) | not applicable (not deployed) |
| `scripts/agent/services/session_transition.py` | Modify | Medium | 11 | High (100% single author) | not applicable (not deployed) |
| `scripts/agent/session_message_repo.py` | Modify | Medium | 11 | High (92% single author) | not applicable (not deployed) |
| `scripts/agent/turn_persistence.py` | Modify | Medium | 9 | High (100% single author) | not applicable (not deployed) |
| `scripts/agent/commands/cmd_session.py` | Modify | Low | 21 | High (96% single author) | not applicable (not deployed) |
| `scripts/db/maintenance.py` | Modify | High: deletes data | 11 | High (97% single author) | not applicable (not deployed) |
| `scripts/agent/services/db_maintenance_service.py` | Modify | Low | 3 | High (89% single author) | not applicable (not deployed) |
| `tests/shared/test_session_lock.py` | Create | Low | N/A (new) | N/A (new) | not applicable (not deployed) |
| `tests/agent/test_agent_session.py` | Modify | Low | 12 | High (100% single author) | not applicable (not deployed) |
| `tests/agent/services/test_session_transition.py` | Modify | Low | 15 | High (100% single author) | not applicable (not deployed) |
| `tests/db/test_db_maintenance.py` | Modify | Low | 11 | High (100% single author) | not applicable (not deployed) |
| `tests/agent/commands/test_agent_cmd_session.py` | Modify | Low | 22 | High (100% single author) | not applicable (not deployed) |
| `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | Modify | Low | 17 | High (100% single author) | not applicable (not deployed) |
| `docs/10_adr/adr_02_02_021_agent-context-assembly-and-reduction.md` | Modify | Low | 7 | High (100% single author) | not applicable (not deployed) |
| `scripts/agent/repl_input_loop.py` | Modify | Not assessed (amendment 2026-12-26) | N/A | N/A | Not assessed (amendment 2026-12-26) |

## Design
`shared/session_lock.py` offers `acquire(db_path, session_id)` returning a held handle or `None`. `AgentSession` keeps the handle of the current session; a transition holds both handles until commit or rollback. The purge takes the handle of each candidate before deleting it and releases them after the transaction commits.

The missing-session error subclasses `sqlite3.IntegrityError`, so existing handlers keep working; it is raised only after a check that the session row is absent.

Consumer scan: `purge_old_sessions` has one production caller (`db_maintenance_service.py`); its new argument is keyword-only and optional. Fakes of `AgentSession` in tests must accept the new methods. Module size: `maintenance.py` 23860 B, below 32768 B.

## Implementation steps
1. **Phase 1: Lock**
   - [ ] Create the lock module (REQ-001; `scripts/shared/session_lock.py`)
   - [ ] Claim and release in the session (REQ-002, REQ-003; `scripts/agent/session.py`)
   - [ ] Claim before restoring in transitions (REQ-002; `scripts/agent/services/session_transition.py`)
2. **Phase 2: Errors and deletion**
   - [ ] Raise the missing-session error (REQ-004; `scripts/agent/session_message_repo.py`)
   - [ ] Mark degraded with guidance (REQ-004; `scripts/agent/turn_persistence.py`)
   - [ ] Report locked sessions (REQ-002, REQ-003; `scripts/agent/commands/cmd_session.py`)
   - [ ] Skip locked sessions in the purge (REQ-003; `scripts/db/maintenance.py`)
   - [ ] Pass the probe (REQ-003; `scripts/agent/services/db_maintenance_service.py`)
   - [ ] Modify: show the missing-session guidance after a turn that was not persisted. (REQ-004; `scripts/agent/repl_input_loop.py`) — amendment 2026-12-26
3. **Phase 3: Tests and documentation**
   - [ ] Add lock tests (REQ-001; `tests/shared/test_session_lock.py`)
   - [ ] Add session tests (REQ-002, REQ-004; `tests/agent/test_agent_session.py`)
   - [ ] Add transition tests (REQ-002; `tests/agent/services/test_session_transition.py`)
   - [ ] Add purge tests (REQ-003; `tests/db/test_db_maintenance.py`)
   - [ ] Add command tests (REQ-002, REQ-003; `tests/agent/commands/test_agent_cmd_session.py`)
   - [ ] Describe the lock (REQ-005; `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`)
   - [ ] Name the enforcement in the assumption after the maintainer's answer (REQ-005; `docs/10_adr/adr_02_02_021_agent-context-assembly-and-reduction.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Session paths | Unit/Integration | `uv run pytest tests/shared/test_session_lock.py tests/agent/test_agent_session.py tests/agent/services/test_session_transition.py tests/db/test_db_maintenance.py tests/agent/commands/test_agent_cmd_session.py` | All pass | Existing files passed within the 1524-test baseline run at 20d0bf433 |
| Layering | Static | `uv run lint-imports` | No violation | Not run at plan time |
| Docs | Documentation check | `uv run python tools/run_validation_gates.py` | All pass | Not run at plan time: unchanged |
| Changed lines | Coverage | `rules/toolchain.md` section 7 (`diff-cover`) | At least 90 percent | N/A: no `scripts/` diff at plan time |

## Risks
- **Risk**: A lock held by an idle REPL blocks retention of an old session. → **Mitigation**: Intended; the purge reports fewer deletions.
- **Risk**: Tests with a temporary or fake database path cannot create the lock directory. → **Mitigation**: Create the directory on demand and skip locking only when no database path is configured.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Lock | Completed | — | 20261226-183638 |  |
| 2 | Errors and deletion | Completed | — | 20261226-183638 |  |
| 3 | Tests and documentation | In Progress | — | — |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261226-181122_01_scripts_shared_session_lock.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-181122_02_scripts_agent_session.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-181122_03_scripts_agent_services_session_transition.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-181122_04_scripts_agent_session_message_repo.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-181122_05_scripts_agent_turn_persistence.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-181122_06_scripts_agent_commands_cmd_session.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-181122_07_scripts_db_maintenance.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-181122_08_scripts_agent_services_db_maintenance_service.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-181122_10_tests_agent_test_agent_session.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261226-181122_12_tests_db_test_db_maintenance.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261226-181122_14_docs_23_agent_agent_04_01_state-and-persistence-state-model.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261226-181122_15_docs_10_adr_adr_02_02_021_agent-context-assembly-and-reduction.md.md | 3 | Procedure | Pending | — | — |
| implementations/20261226-181122_16_scripts_agent_repl_input_loop.py.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261226-152539_sessproc001_session-single-writer.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261226-160408
- **Evidence revision**: 20d0bf433a493b65346d37cac55d99024dd088b8
- **Related target files**: `scripts/shared/session_lock.py`, `scripts/agent/session.py`, `scripts/agent/services/session_transition.py`, `scripts/agent/session_message_repo.py`, `scripts/agent/turn_persistence.py`, `scripts/agent/commands/cmd_session.py`, `scripts/db/maintenance.py`, `scripts/agent/services/db_maintenance_service.py`, `tests/shared/test_session_lock.py`, `tests/agent/test_agent_session.py`, `tests/agent/services/test_session_transition.py`, `tests/db/test_db_maintenance.py`, `tests/agent/commands/test_agent_cmd_session.py`, `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`, `docs/10_adr/adr_02_02_021_agent-context-assembly-and-reduction.md`, `scripts/agent/repl_input_loop.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes; Constraints | `scripts/shared/session_lock.py` | 1 | AC-1 | `tests/shared/test_session_lock.py` | Explicit in issue |
| REQ-002 | Acceptance Criteria | `scripts/agent/session.py` | 1 | AC-2 | `tests/agent/test_agent_session.py` | Explicit in issue |
| REQ-003 | Required Changes | `scripts/agent/session.py` | 1 | AC-3 | `tests/agent/test_agent_session.py` | Explicit in issue |
| REQ-002 | Acceptance Criteria | `scripts/agent/services/session_transition.py` | 1 | AC-2 | `tests/agent/services/test_session_transition.py` | Explicit in issue |
| REQ-004 | Problem, second item; Acceptance Criteria | `scripts/agent/session_message_repo.py` | 2 | AC-4 | `tests/agent/test_agent_session.py` | Explicit in issue |
| REQ-004 | Problem, second item; Acceptance Criteria | `scripts/agent/turn_persistence.py` | 2 | AC-4 | `tests/agent/test_agent_session.py` | Explicit in issue |
| REQ-002 | Acceptance Criteria | `scripts/agent/commands/cmd_session.py` | 2 | AC-2 | `tests/agent/commands/test_agent_cmd_session.py` | Explicit in issue |
| REQ-003 | Required Changes | `scripts/agent/commands/cmd_session.py` | 2 | AC-3 | `tests/agent/commands/test_agent_cmd_session.py` | Explicit in issue |
| REQ-003 | Required Changes | `scripts/db/maintenance.py` | 2 | AC-3 | `tests/db/test_db_maintenance.py` | Explicit in issue |
| REQ-003 | Required Changes | `scripts/agent/services/db_maintenance_service.py` | 2 | AC-3 | `tests/db/test_db_maintenance.py` | Explicit in issue |
| REQ-001 | Required Changes; Constraints | `tests/shared/test_session_lock.py` | 3 | AC-1 | `tests/shared/test_session_lock.py` | Explicit in issue |
| REQ-002 | Acceptance Criteria | `tests/agent/test_agent_session.py` | 3 | AC-2 | `tests/agent/test_agent_session.py` | Explicit in issue |
| REQ-004 | Problem, second item; Acceptance Criteria | `tests/agent/test_agent_session.py` | 3 | AC-4 | `tests/agent/test_agent_session.py` | Explicit in issue |
| REQ-002 | Acceptance Criteria | `tests/agent/services/test_session_transition.py` | 3 | AC-2 | `tests/agent/services/test_session_transition.py` | Explicit in issue |
| REQ-003 | Required Changes | `tests/db/test_db_maintenance.py` | 3 | AC-3 | `tests/db/test_db_maintenance.py` | Explicit in issue |
| REQ-002 | Acceptance Criteria | `tests/agent/commands/test_agent_cmd_session.py` | 3 | AC-2 | `tests/agent/commands/test_agent_cmd_session.py` | Explicit in issue |
| REQ-003 | Required Changes | `tests/agent/commands/test_agent_cmd_session.py` | 3 | AC-3 | `tests/agent/commands/test_agent_cmd_session.py` | Explicit in issue |
| REQ-005 | Documentation Impact | `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | 3 | AC-5 | Documentation gates | Explicit in issue |
| REQ-005 | Documentation Impact | `docs/10_adr/adr_02_02_021_agent-context-assembly-and-reduction.md` | 3 | AC-5 | Documentation gates | Explicit in issue |
| REQ-004 | Amendment 2026-12-26: The REPL prints a fixed persistence message, so the guidance never reaches the user. | scripts/agent/repl_input_loop.py | Phase 2 | AC-4 | tests/agent/test_agent_session.py | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261226-181122 -->
