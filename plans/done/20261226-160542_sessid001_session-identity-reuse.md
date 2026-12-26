## Goal
- Stop a reissued session id from inheriting older workflow state, and keep the running REPL on an existing session after a database recovery.

## Priority
Medium

## Scope
- **In-Scope**: Detaching workflow tasks when a session id is issued, and switching to a new session after a successful `/session recover`.
- **Out-of-Scope**: A schema change or a cross-store UUID key; `/db recover` for other stores; schema migration.
- **Dependencies**: Depends on the lock Plan, which changes the same session and transition modules.
  - **Depends on**: plans/20261226-160408_sessproc001_session-single-writer.md | phase all | the new session must be claimed with the lock it introduces

## Background
ADR-020 allows `session.sqlite` to be archived and recreated on its own.

## Problem
- Confirmed (reproduced on temporary databases): `sessions.session_id` restarts at 1 in a recreated `session.sqlite` (`scripts/db/schema_sql.py`), while `workflow.sqlite` keys tasks by the session id string. An old `tool_call_state` row was classified `interrupted` for the new session 1 and produced a replay directive (`scripts/agent/workflow/tool_call_state_ops.py`).
- Confirmed by reading code: `/session recover` (`recover_session` in `scripts/agent/services/db_maintenance_service.py`) replaces the database file and leaves the running session id, history, and in-memory finalized marker (`scripts/agent/session.py`) untouched. A restored backup also reissues the ids of sessions created after the backup.

## Reason for Change
Found by a review of session and long-term memory handling on 2026-12-26 (commit 8cc85d860). The behavior affects data integrity, security, or correctness of what the agent remembers and sends to the model.

## Implementation Intent
At the moment an id is issued, rename the `session_id` of existing workflow tasks that carry it, so they keep their history but no longer match. After a restore, start a new session without finalizing the old in-memory state.

## Requirements
- `REQ-001`: When a session id is issued, workflow tasks already carrying that id MUST be renamed to a detached form that keeps the old id readable and cannot equal any session id.
- `REQ-002`: A newly started session MUST show no workflow counts, artifacts, or replay directives of earlier sessions.
- `REQ-003`: After `/session recover` restores a database, the REPL MUST switch to a new session with empty history and a cleared in-process finalized marker, without writing old state into the restored database, and MUST tell the operator.
- `REQ-004`: A recovery that did not restore anything MUST leave the current session unchanged.
- `REQ-005`: The documents MUST describe both behaviors.

## Implementation Target Files
**Freeze status**: Frozen
**Task path**: B

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/workflow/task_ops.py` | Modify: add a function that detaches the tasks of one session id. | Task rows are keyed by the id string. | REQ-001 | `create_task`, `session_id` column (checked in Step 3) | `tests/agent/workflow/test_state_store.py` | Verified |
| `scripts/agent/session.py` | Modify: detach after `create_session`, and add a reset of the finalized marker map. | Ids are issued here. | REQ-001, REQ-002, REQ-003 | `start`, `_memory_finalized` (checked in Step 3) | `tests/agent/test_agent_session.py` | Verified |
| `scripts/agent/services/session_transition.py` | Modify: add a transition that starts a new session without finalizing the old one. | `clear_new` finalizes the old state. | REQ-003 | `clear_new`, `_finalize_old_session` (checked in Step 3) | `tests/agent/services/test_session_transition.py` | Verified |
| `scripts/agent/commands/cmd_session.py` | Modify: run that transition after a recovery that restored the database. | Recovery leaves the running session stale. | REQ-003, REQ-004 | `recover` route and `recovered` field (checked in Step 3) | `tests/agent/commands/test_agent_cmd_session.py` | Verified |
| `tests/agent/workflow/test_state_store.py` | Modify: detach tests. | New function. | REQ-001 | Existing state store tests (checked in Step 3) | itself | Verified |
| `tests/agent/test_agent_session.py` | Modify: reused-id test with temporary databases. | New behavior. | REQ-001, REQ-002 | Session tests (checked in Step 3) | itself | Verified |
| `tests/agent/services/test_session_transition.py` | Modify: no-finalize transition test. | New behavior. | REQ-003 | Transition tests (checked in Step 3) | itself | Verified |
| `tests/agent/commands/test_agent_cmd_session.py` | Modify: recover command tests. | New behavior. | REQ-003, REQ-004 | Session command tests (checked in Step 3) | itself | Verified |
| `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` | Modify the recover command description. | Behavior changes. | REQ-005 | `/session recover` text (checked in Step 3) | N/A: documentation only | Verified |
| `docs/10_adr/adr_02_05_020_db-sqlite-store-recovery.md` | Modify: add a consequence note on the session identity after recovery, without changing the decision. | Recovery now changes the session. | REQ-005 | ADR-020 (checked in Step 2) | N/A: documentation only | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/workflow/tool_call_state_ops.py` | Stale classification and replay directives follow the task. | REQ-002 |
| `scripts/agent/session_persister.py` | Workflow counts are read by session id. | REQ-002 |
| `scripts/agent/services/db_maintenance_service.py` | `recover_session` result fields. | REQ-003 |
| `scripts/agent/commands/maintenance_job_runner.py` | The job runs the recovery; the result must reach the command. | REQ-003 |

## Acceptance Criteria
- `AC-1` (REQ-001, REQ-002): After recreating the session database with old workflow rows present, the new session 1 has no replay directive and zero workflow counts.
- `AC-2` (REQ-003): After a restore the current session id exists in the restored database and the history holds only the system prompt.
- `AC-3` (REQ-004): A healthy database check leaves session and history unchanged.
- `AC-4` (REQ-005): Both documents describe the behavior.

## Tests
- REQ-001: detach keeps the rows and is repeatable.
- REQ-002: reproduction from the issue as an integration test.
- REQ-003, REQ-004: restored, not restored, failed, and interrupted recoveries.
- REQ-005: documentation gates.

## Documentation Impact
The session command document and ADR-020 note (REQ-005).

## Assumptions
- No reader needs to join old tasks to the current session by id.
- An interrupted recovery that reports `recovered` also switches the session.
- Compatible overlap with the open mypy-cleanup Plans (tmagent001, tmagent002): they make type-only edits to shared test files; new test code of this Plan is written mypy-clean, and whichever lands second rebases.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Owner decision taken (recommended option): detach by renaming instead of adding a UUID column, which would force Archive/Recreate and lose Episodic Memory. | N/A: decided | N/A: decided | False |
| UNK-02 | Whether the ADR-020 note needs formal approval. | Maintainer judgment | Ask before editing; no approval is claimed. If the note would change the decision text, stop and request approval | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/workflow/task_ops.py` | Modify | Medium: workflow rows | 3 | High (95% single author) | not applicable (not deployed) |
| `scripts/agent/session.py` | Modify | High: every session start | 14 | High (94% single author) | not applicable (not deployed) |
| `scripts/agent/services/session_transition.py` | Modify | Medium | 11 | High (100% single author) | not applicable (not deployed) |
| `scripts/agent/commands/cmd_session.py` | Modify | Medium | 21 | High (96% single author) | not applicable (not deployed) |
| `tests/agent/workflow/test_state_store.py` | Modify | Low | 5 | High (100% single author) | not applicable (not deployed) |
| `tests/agent/test_agent_session.py` | Modify | Low | 12 | High (100% single author) | not applicable (not deployed) |
| `tests/agent/services/test_session_transition.py` | Modify | Low | 15 | High (100% single author) | not applicable (not deployed) |
| `tests/agent/commands/test_agent_cmd_session.py` | Modify | Low | 22 | High (100% single author) | not applicable (not deployed) |
| `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` | Modify | Low | 15 | High (100% single author) | not applicable (not deployed) |
| `docs/10_adr/adr_02_05_020_db-sqlite-store-recovery.md` | Modify | Low | 5 | High (100% single author) | not applicable (not deployed) |

## Design
Detached form: `detached:{old id}:{UTC timestamp}`. It is not a decimal number, so it never equals `str(session_id)`. No schema change (`rules/persisted-schema-change.md` not triggered).

The detach is best effort: if `workflow.sqlite` cannot be opened, a warning is logged and the session starts.

The recover route keeps the job result in a variable that the command reads after the job runner returns, then awaits the transition. Consumer scan: `get_task_count`, `get_workflow_count`, `get_execute_attempt_count`, and `get_artifact_uris` filter by session id and stop seeing detached rows, which is intended. Module size: all below 32768 B.

## Implementation steps
1. **Phase 1: Detach and switch**
   - [ ] Add the detach function (REQ-001; `scripts/agent/workflow/task_ops.py`)
   - [ ] Detach on issue and reset the marker map (REQ-001, REQ-002, REQ-003; `scripts/agent/session.py`)
   - [ ] Add the no-finalize transition (REQ-003; `scripts/agent/services/session_transition.py`)
   - [ ] Run it after a restore (REQ-003, REQ-004; `scripts/agent/commands/cmd_session.py`)
2. **Phase 2: Tests and documentation**
   - [ ] Add detach tests (REQ-001; `tests/agent/workflow/test_state_store.py`)
   - [ ] Add the reused-id test (REQ-001, REQ-002; `tests/agent/test_agent_session.py`)
   - [ ] Add the transition test (REQ-003; `tests/agent/services/test_session_transition.py`)
   - [ ] Add command tests (REQ-003, REQ-004; `tests/agent/commands/test_agent_cmd_session.py`)
   - [ ] Describe recover (REQ-005; `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md`)
   - [ ] Add the ADR note (REQ-005; `docs/10_adr/adr_02_05_020_db-sqlite-store-recovery.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Session and workflow | Unit/Integration | `uv run pytest tests/agent/test_agent_session.py tests/agent/services/test_session_transition.py tests/agent/commands/test_agent_cmd_session.py tests/agent/workflow/test_state_store.py` | All pass | Session files passed within the 1524-test baseline run; the state store test was not run at plan time |
| Layering | Static | `uv run lint-imports` | No violation | Not run at plan time |
| Docs | Documentation check | `uv run python tools/run_validation_gates.py` | All pass | Not run at plan time: unchanged |
| Changed lines | Coverage | `rules/toolchain.md` section 7 (`diff-cover`) | At least 90 percent | N/A: no `scripts/` diff at plan time |

## Risks
- **Risk**: An operator loses the in-memory conversation at recovery. → **Mitigation**: The message says so; the turns are stored in the replaced database, which the recovery procedure preserves.
- **Risk**: A detach on a normal start touches rows of a live session. → **Mitigation**: Ids are issued only once per database, so a fresh id has no live owner.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Detach and switch | Completed | — | 20261226-184636 |  |
| 2 | Tests and documentation | In Progress | — | — |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261226-184549_01_scripts_agent_workflow_task_ops.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-184549_02_scripts_agent_session.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-184549_03_scripts_agent_services_session_transition.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-184549_04_scripts_agent_commands_cmd_session.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-184549_05_tests_agent_workflow_test_state_store.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-184549_06_tests_agent_test_agent_session.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-184549_07_tests_agent_services_test_session_transition.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-184549_08_tests_agent_commands_test_agent_cmd_session.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-184549_09_docs_23_agent_agent_07_07_cli-and-commands-slash-commands-session-mcp.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-184549_10_docs_10_adr_adr_02_05_020_db-sqlite-store-recovery.md.md | 2 | Procedure | Pending | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261226-152540_sessid001_session-identity-reuse.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261226-160542
- **Evidence revision**: 20d0bf433a493b65346d37cac55d99024dd088b8
- **Related target files**: `scripts/agent/workflow/task_ops.py`, `scripts/agent/session.py`, `scripts/agent/services/session_transition.py`, `scripts/agent/commands/cmd_session.py`, `tests/agent/workflow/test_state_store.py`, `tests/agent/test_agent_session.py`, `tests/agent/services/test_session_transition.py`, `tests/agent/commands/test_agent_cmd_session.py`, `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md`, `docs/10_adr/adr_02_05_020_db-sqlite-store-recovery.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Problem, first item; Required Changes | `scripts/agent/workflow/task_ops.py` | 1 | AC-1 | `tests/agent/workflow/test_state_store.py` | Confirmed by repository evidence |
| REQ-001 | Problem, first item; Required Changes | `scripts/agent/session.py` | 1 | AC-1 | `tests/agent/test_agent_session.py` | Confirmed by repository evidence |
| REQ-002 | Acceptance Criteria | `scripts/agent/session.py` | 1 | AC-1 | `tests/agent/test_agent_session.py` | Explicit in issue |
| REQ-003 | Problem, second item; Acceptance Criteria | `scripts/agent/session.py` | 1 | AC-2 | `tests/agent/test_agent_session.py` | Explicit in issue |
| REQ-003 | Problem, second item; Acceptance Criteria | `scripts/agent/services/session_transition.py` | 1 | AC-2 | `tests/agent/services/test_session_transition.py` | Explicit in issue |
| REQ-003 | Problem, second item; Acceptance Criteria | `scripts/agent/commands/cmd_session.py` | 1 | AC-2 | `tests/agent/commands/test_agent_cmd_session.py` | Explicit in issue |
| REQ-004 | Constraints | `scripts/agent/commands/cmd_session.py` | 1 | AC-3 | `tests/agent/commands/test_agent_cmd_session.py` | Derived from confirmed evidence |
| REQ-001 | Problem, first item; Required Changes | `tests/agent/workflow/test_state_store.py` | 2 | AC-1 | `tests/agent/workflow/test_state_store.py` | Confirmed by repository evidence |
| REQ-001 | Problem, first item; Required Changes | `tests/agent/test_agent_session.py` | 2 | AC-1 | `tests/agent/test_agent_session.py` | Confirmed by repository evidence |
| REQ-002 | Acceptance Criteria | `tests/agent/test_agent_session.py` | 2 | AC-1 | `tests/agent/test_agent_session.py` | Explicit in issue |
| REQ-003 | Problem, second item; Acceptance Criteria | `tests/agent/services/test_session_transition.py` | 2 | AC-2 | `tests/agent/services/test_session_transition.py` | Explicit in issue |
| REQ-003 | Problem, second item; Acceptance Criteria | `tests/agent/commands/test_agent_cmd_session.py` | 2 | AC-2 | `tests/agent/commands/test_agent_cmd_session.py` | Explicit in issue |
| REQ-004 | Constraints | `tests/agent/commands/test_agent_cmd_session.py` | 2 | AC-3 | `tests/agent/commands/test_agent_cmd_session.py` | Derived from confirmed evidence |
| REQ-005 | Documentation Impact | `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` | 2 | AC-4 | Documentation gates | Explicit in issue |
| REQ-005 | Documentation Impact | `docs/10_adr/adr_02_05_020_db-sqlite-store-recovery.md` | 2 | AC-4 | Documentation gates | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261226-184549 -->
