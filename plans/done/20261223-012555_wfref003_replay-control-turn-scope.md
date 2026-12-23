## Goal
- A tool call interrupted in an earlier turn of the same session is reported at the next turn entry, and each interrupted call stops being offered for replay after one completed turn.

## Priority
High

## Scope
- **In-Scope**: Widen stale classification and replay-directive reconstruction from the current task to the current session; classify rows of already-ended tasks without waiting for the timeout; retire offered directives after a completed turn; move a replayed row to the reissuing task; add cross-task tests; align three documents.
- **Out-of-Scope**: MCP dedup store behavior; tool execution; any DDL change to `workflow.sqlite`; task resumption (`existing_task_id`); the dispatch pages `mcp_03_01` and `mcp_06_06`, which make no claim about which turn.
- **Dependencies**: The decision recorded here precedes issue wfref004: replay does not require task resumption. Issue mcpcallref012 concerns the same recovery feature and does not block this Plan.

## Background
The mcpai004 Plan (REQ-006, AC-005) requires replay directives to survive a process restart.

## Problem
Each turn creates a new task. `classify_stale_pending()` and `reconstruct_replay_directives()` filter by the current task id, and no production caller passes `existing_task_id`. Only rows of an earlier execute-stage retry of the same turn can match.

## Reason for Change
The documented safety signal about side effects with unknown outcome never reaches the model, and the recovery-service resolver is effectively inert.

## Implementation Intent
Query by session through `tasks.session_id`, keep the public method signatures, and bound the wider scope with a one-completed-turn retirement expressed in the existing state vocabulary.

## Requirements
- `REQ-001`: Stale classification and directive reconstruction cover the rows of all tasks that share the current task's non-empty `session_id`, plus the current task's own rows.
- `REQ-002`: Rows of other sessions are never reported. A task with an empty or `NULL` `session_id` sees only its own rows.
- `REQ-003`: A row of another task whose status is terminal is classified at turn entry without waiting for `pending_timeout_minutes`; rows of the current task and of non-terminal tasks keep the timeout.
- `REQ-004`: A directive carries the current task id, and a replayed call's row moves to the task that reissued it.
- `REQ-005`: After a turn that completes, every offered directive whose row is still `interrupted` is moved to `reconciliation_required`; after a halted, failed, or cancelled turn the row is offered again.
- `REQ-006`: Replay stays conservative: no new automatic execution path, and outcome-unknown rows never produce a directive.
- `REQ-007`: The execution, state, and database pages describe the session scope and the retirement rule.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/workflow/tool_call_state_ops.py` | Modify the stale scan and directive queries to the session scope, add the retirement update, and make `record_tool_call()` move an existing key to the given task. | Both queries filter by one task id. | `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`, `REQ-005` / `AC-1`, `AC-2`, `AC-4` | `scripts/agent/workflow/tool_call_state_ops.py` `_STALE_SCAN_SQL` (`WHERE task_id=?`), `reconstruct_replay_directives()`, `record_tool_call()` (`INSERT OR IGNORE`) (checked in Step 3) | `tests/agent/workflow/test_workflow_engine.py` | Verified |
| `scripts/agent/workflow/state_store.py` | Add the facade method that retires offered directive rows under the operation lock. | The adapter reaches the table only through the store. | `REQ-005` / `AC-4` | `scripts/agent/workflow/state_store.py` `def reconstruct_replay_directives`, `def classify_stale_pending`, `_TERMINAL_TASK_STATUSES` (checked in Step 3) | `tests/agent/workflow/test_adapter_guards.py` | Verified |
| `scripts/agent/workflow/workflow_engine.py` | Modify `_build_replay_directives()` to set the directive's `task_id` to the current task, and update the turn-control docstring. | `_resolve_replay_call_id()` matches only directives of the current task. | `REQ-004` / `AC-3` | `scripts/agent/workflow/workflow_engine.py` `task_id=row.task_id` in `_build_replay_directives()`; `scripts/agent/tool_preparation.py` `d.task_id == ctx.workflow.current_task_id` (checked in Step 3) | `tests/agent/workflow/test_workflow_engine.py` | Verified |
| `scripts/agent/workflow_engine_adapter.py` | Modify `execute_turn()` to retire the unconsumed offered directives when the exit reason is `completed`. | Nothing bounds how long a row is offered. | `REQ-005`, `REQ-006` / `AC-4` | `scripts/agent/workflow_engine_adapter.py` `ctx.turn.replay_directives = list(control.directives)` in `_run_execute_stage()`, `exit_reason = "completed"` in `execute_turn()` (checked in Step 3) | `tests/agent/workflow/test_adapter_guards.py` | Verified |
| `tests/agent/workflow/test_workflow_engine.py` | Add cross-task, cross-session, terminal-task, directive-task-id, and re-homing cases. | No test covers a row of another task. | `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`, `REQ-006` / `AC-1`, `AC-2`, `AC-3` | `tests/agent/workflow/test_workflow_engine.py` `def _stale_row`, `test_interrupted_rows_are_consumed_once` (checked in Step 3) | itself | Verified |
| `tests/agent/workflow/test_adapter_guards.py` | Add cases for retirement on a completed turn and no retirement on a halted turn. | The adapter has no retirement behavior or test. | `REQ-005` / `AC-4` | `tests/agent/workflow/test_adapter_guards.py` `test_control_directives_are_registered_on_the_turn_state` (checked in Step 3) | itself | Verified |
| `tests/integration/test_replay_directive_across_restart.py` | Add a restart case where the interrupted row belongs to an earlier task of the same session and a new task reissues the call. | The existing cases reuse one task id. | `REQ-001`, `REQ-004` / `AC-1`, `AC-3` | `tests/integration/test_replay_directive_across_restart.py` `_TASK = "restart-task"` (checked in Step 2) | itself | Verified |
| `docs/23_agent/agent_06_01_tool-execution-and-approval-execution.md` | Modify the two paragraphs on stale rows and recovery to state the session scope and the retirement. | They say the rows are read for the task. | `REQ-007` / `AC-5` | `docs/23_agent/agent_06_01_tool-execution-and-approval-execution.md` "persisted `interrupted` rows for the task" (checked in Step 2) | `N/A: documentation` | Verified |
| `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md` | Modify the `tool_call_state` paragraph to state scope and retirement. | It describes surfacing to the next turn without the scope. | `REQ-007` / `AC-5` | `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md` "surfaced to the next LLM turn as a control message" (checked in Step 2) | `N/A: documentation` | Verified |
| `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | Modify the stale-pending classification note to state scope, the terminal-task rule, and `reconciliation_required` for retired rows. | It says classification covers this task's rows. | `REQ-007` / `AC-5` | `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` "`classify_stale_pending` transitions this task's `pending` rows" (checked in Step 2) | `N/A: documentation` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/db/schema_sql.py` | `tasks.session_id` and the `tool_call_state.state` CHECK already hold what is needed. | `REQ-001`, `REQ-005` |
| `scripts/agent/workflow/models.py` | `TOOL_CALL_STATES` vocabulary. | `REQ-005` |
| `scripts/agent/tool_preparation.py` | Directive matching and one-time consumption. | `REQ-004` |
| `scripts/agent/tool_runner.py` | `_record_pending_state()` records a replayed call with its original key. | `REQ-004` |
| `scripts/shared/write_outcome.py` | `NO_AUTO_RETRY_OUTCOMES` read by the directive filter. | `REQ-006` |
| `tests/integration/test_call_state_crash_injection_across_processes.py` | Uses rows without a `tasks` row; must keep passing. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`, `REQ-003`): A row left `pending` by the previous, already-ended task of the same session is reported at the next turn entry, also when it is younger than the timeout and also from a new process.
- `AC-2` (`REQ-002`, `REQ-006`): Rows of another session, and of other tasks when `session_id` is empty, are not reported; dispatched rows are reported as unreplayable only.
- `AC-3` (`REQ-004`): A reissued call in a later task reuses the interrupted call's logical call id, and its row then belongs to that task.
- `AC-4` (`REQ-005`): After a completed turn an offered, unconsumed row is `reconciliation_required` and is not offered again; after a halted turn it is offered again.
- `AC-5` (`REQ-007`): The three pages state the session scope and the retirement rule, and no page says the rows are read per task.

## Tests
- `REQ-001` to `REQ-004`, `REQ-006`: New cases in `tests/agent/workflow/test_workflow_engine.py` and `tests/integration/test_replay_directive_across_restart.py`; the cross-task cases MUST fail before the change.
- `REQ-005`: New cases in `tests/agent/workflow/test_adapter_guards.py`.
- Existing tool-call state, recovery-service, and crash-injection tests stay green.

## Documentation Impact
Update `docs/23_agent/agent_06_01_tool-execution-and-approval-execution.md`, `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md`, and `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` (`REQ-007`). Write them in English and keep the replay decision table of `db_09` unchanged.

## Assumptions
- Turns of one session run one at a time, so a task in a terminal status has no call still being written by its own turn.
- `session.sqlite` issues session ids with `AUTOINCREMENT`, so an id is not reused while that database is kept.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | The scope and the stop condition were an owner decision; it was taken under the standing instruction recorded in Design, not by an individual approval. | No individual owner reply | The owner can change it before implementation | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/workflow/tool_call_state_ops.py` | Modify | Medium | 5 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/workflow/state_store.py` | Modify | Low | 10 | High (98% single author) | not applicable (rsynced) |
| `scripts/agent/workflow/workflow_engine.py` | Modify | Low | 7 | High (97% single author) | not applicable (rsynced) |
| `scripts/agent/workflow_engine_adapter.py` | Modify | Medium | 9 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/workflow/test_workflow_engine.py` | Modify | Low | 9 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/workflow/test_adapter_guards.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/integration/test_replay_directive_across_restart.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_06_01_tool-execution-and-approval-execution.md` | Modify | Low | 5 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md` | Modify | Low | 8 | High (100% single author) | not applicable (rsynced) |
| `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | Modify | Low | 10 | High (100% single author) | not applicable (rsynced) |

## Design
### Owner decision
- The issue asks for an owner decision and says not to choose without one. The owner's written instruction (`memo-issue.md`) is: "オーナーに確認が必要な事項があれば、事項を詳細に検討し、推奨案ですすめてください。" (when something needs owner confirmation, examine it in detail and proceed with the recommended option). The choice below is adopted under that instruction. It is not an individually given approval.
- Option A (chosen): session scope; a directive is offered until one turn completes; rows of ended tasks are classified at once. Meets mcpai004 after `/session load`, matches the "previous turn" wording, needs no DDL change, and bounds both repeated reporting and late reuse of an old key.
- Option B: replay only for resumed tasks. Rejected: no production path resumes a task, so the signal stays unreachable until wfref004 wires resumption.
- Option C: remove the replay path and the claims. Rejected: it contradicts the completed mcpai004 requirement.
- Option D: only the immediately preceding task. Rejected: a row still inside the timeout window is skipped once and never reported.
- Stop condition alternatives: retire at report time (rejected: a failed turn or an execute-stage retry loses the signal); a new marker column (rejected: `workflow.sqlite` has no migration and would need recreation).

### Query and state design
- Scope predicate: the row's `task_id` equals the current task, or belongs to a task whose `session_id` equals the current task's `session_id` and is not empty. The methods keep their `task_id` parameter; the session is derived in SQL.
- A row is stale when `created_at` is older than the cutoff, or its task is not the current one and is in `completed`, `failed`, or `halted`. The resolver is still asked for dispatched rows, and `in_progress` still leaves a row untouched.
- Retirement updates only rows still in `interrupted`. A consumed directive's row has already moved through the runner's transitions.
- Re-homing: after `INSERT OR IGNORE`, set `task_id` for the existing key, so a replayed call in flight is judged by its current task.
- A store error during retirement is logged and does not fail the turn; the row is then offered again.
- Public method signatures of the engine and the preparation path are unchanged. `lint-imports` contracts are not affected.
- Persisted schema: no DDL, version, or migration change.
- Module sizes: largest changed module is `state_store.py` at 22554 B (gate 32768 B).

## Implementation steps
1. **Phase 1: Store operations**
   - [ ] Widen the two queries, add the terminal-task rule, the retirement update, and the re-homing (`REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`, `REQ-006`; `scripts/agent/workflow/tool_call_state_ops.py`).
   - [ ] Add the retirement facade method (`REQ-005`; `scripts/agent/workflow/state_store.py`).
2. **Phase 2: Engine and adapter**
   - [ ] Set the directive task id to the current task (`REQ-004`; `scripts/agent/workflow/workflow_engine.py`).
   - [ ] Retire unconsumed directives on a completed exit (`REQ-005`, `REQ-006`; `scripts/agent/workflow_engine_adapter.py`).
3. **Phase 3: Tests**
   - [ ] Add the engine, adapter, and restart cases (`REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`, `REQ-006`; `tests/agent/workflow/test_workflow_engine.py`).
   - [ ] Add the retirement cases (`REQ-005`; `tests/agent/workflow/test_adapter_guards.py`).
   - [ ] Add the earlier-task restart case (`REQ-001`, `REQ-004`; `tests/integration/test_replay_directive_across_restart.py`).
4. **Phase 4: Documentation**
   - [ ] Update the execution page (`REQ-007`; `docs/23_agent/agent_06_01_tool-execution-and-approval-execution.md`).
   - [ ] Update the state page (`REQ-007`; `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md`).
   - [ ] Update the database page (`REQ-007`; `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`).
5. **Phase 5: Verification and deployment hand-off**
   - [ ] Run the Validation plan commands (`REQ-001`; `scripts/agent/workflow/tool_call_state_ops.py`).
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` after commit and push; deploying is the user's decision (`REQ-001`; `scripts/agent/workflow/tool_call_state_ops.py`).

### Release units
**Unit**: session-replay | **Phases**: 1, 2 | **Reason**: the session scope without the current-task directive id and the retirement would offer rows that can never match and never expire.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Workflow and recovery tests | Unit / Integration | `uv run pytest tests/agent/workflow tests/agent/test_mcp_call_recovery.py tests/integration/test_replay_directive_across_restart.py tests/integration/test_call_state_crash_injection_across_processes.py` | All pass | 294 passed |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed lines against master; tool_call_state_ops.py 99%, workflow_engine.py 99%, state_store.py 99% |
| `docs/` | Checkers | `uv run python tools/run_validation_gates.py` | All applicable gates pass | Pass |

## Risks
- **Risk**: Rows left `interrupted` before this change are all reported once at the first turn of a loaded session, and identical calls are rejected as ambiguous. → **Mitigation**: Rejection is fail-closed, and the completed turn retires them.
- **Risk**: A second process on the same session classifies rows while the first one is finishing. → **Mitigation**: The immediate rule applies only to terminal tasks, and a replayed row moves to the running task.
- **Risk**: A recreated `session.sqlite` reuses a session id that old workflow rows carry. → **Mitigation**: Such rows are reported at most until one turn completes and are never executed without the model reissuing the identical call through approval.
- **Risk**: The retirement loses a signal the model ignored. → **Mitigation**: The row stays in `reconciliation_required` for operator inspection; it is not deleted.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Store operations | Completed | — | 20261223-112004 |  |
| 2 | Engine and adapter | Completed | — | 20261223-112004 |  |
| 3 | Tests | Completed | — | 20261223-112004 |  |
| 4 | Documentation | Completed | — | 20261223-112004 |  |
| 5 | Verification and deployment hand-off | Completed | — | — |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-105816_01_scripts_agent_workflow_tool_call_state_ops.py.md | 1,5 | Procedure | Completed | — | — |
| implementations/20261223-105816_02_scripts_agent_workflow_state_store.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-105816_03_scripts_agent_workflow_workflow_engine.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-105816_04_scripts_agent_workflow_engine_adapter.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-105816_05_tests_agent_workflow_test_workflow_engine.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261223-105816_06_tests_agent_workflow_test_adapter_guards.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261223-105816_07_tests_integration_test_replay_directive_across_restart.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261223-105816_08_docs_23_agent_agent_06_01_tool-execution-and-approval-execution.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261223-105816_09_docs_23_agent_agent_04_03_state-and-persistence-platform-databases.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261223-105816_10_docs_41_db_db_09_mcp_dedup_and_execution_snapshot.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-003110_wfref003_replay-control-turn-scope.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-012555
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/agent/workflow/tool_call_state_ops.py`, `scripts/agent/workflow/state_store.py`, `scripts/agent/workflow/workflow_engine.py`, `scripts/agent/workflow_engine_adapter.py`, `tests/agent/workflow/test_workflow_engine.py`, `tests/agent/workflow/test_adapter_guards.py`, `tests/integration/test_replay_directive_across_restart.py`, `docs/23_agent/agent_06_01_tool-execution-and-approval-execution.md`, `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md`, `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Implementation Intent; Required Changes | `scripts/agent/workflow/tool_call_state_ops.py` | 1, 5 | AC-1, AC-2, AC-4 | `tests/agent/workflow/test_workflow_engine.py` | Derived from confirmed evidence |
| REQ-002 | Acceptance Criteria | `scripts/agent/workflow/tool_call_state_ops.py` | 1, 5 | AC-1, AC-2, AC-4 | `tests/agent/workflow/test_workflow_engine.py` | Explicit in issue |
| REQ-003 | Acceptance Criteria (previous turn reported at next turn entry) | `scripts/agent/workflow/tool_call_state_ops.py` | 1, 5 | AC-1, AC-2, AC-4 | `tests/agent/workflow/test_workflow_engine.py` | Derived from confirmed evidence |
| REQ-004 | Repository evidence (tool_preparation task filter) | `scripts/agent/workflow/tool_call_state_ops.py` | 1, 5 | AC-1, AC-2, AC-4 | `tests/agent/workflow/test_workflow_engine.py` | Confirmed by repository evidence |
| REQ-005 | Constraints; Unresolved Questions | `scripts/agent/workflow/tool_call_state_ops.py` | 1, 5 | AC-1, AC-2, AC-4 | `tests/agent/workflow/test_workflow_engine.py` | Derived from confirmed evidence |
| REQ-005 | Constraints; Unresolved Questions | `scripts/agent/workflow/state_store.py` | 1 | AC-4 | `tests/agent/workflow/test_adapter_guards.py` | Derived from confirmed evidence |
| REQ-004 | Repository evidence (tool_preparation task filter) | `scripts/agent/workflow/workflow_engine.py` | 2 | AC-3 | `tests/agent/workflow/test_workflow_engine.py` | Confirmed by repository evidence |
| REQ-005 | Constraints; Unresolved Questions | `scripts/agent/workflow_engine_adapter.py` | 2 | AC-4 | `tests/agent/workflow/test_adapter_guards.py` | Derived from confirmed evidence |
| REQ-006 | Constraints | `scripts/agent/workflow_engine_adapter.py` | 2 | AC-4 | `tests/agent/workflow/test_adapter_guards.py` | Explicit in issue |
| REQ-001 | Implementation Intent; Required Changes | `tests/agent/workflow/test_workflow_engine.py` | 3 | AC-1, AC-2, AC-3 | `tests/agent/workflow/test_workflow_engine.py` | Derived from confirmed evidence |
| REQ-002 | Acceptance Criteria | `tests/agent/workflow/test_workflow_engine.py` | 3 | AC-1, AC-2, AC-3 | `tests/agent/workflow/test_workflow_engine.py` | Explicit in issue |
| REQ-003 | Acceptance Criteria (previous turn reported at next turn entry) | `tests/agent/workflow/test_workflow_engine.py` | 3 | AC-1, AC-2, AC-3 | `tests/agent/workflow/test_workflow_engine.py` | Derived from confirmed evidence |
| REQ-004 | Repository evidence (tool_preparation task filter) | `tests/agent/workflow/test_workflow_engine.py` | 3 | AC-1, AC-2, AC-3 | `tests/agent/workflow/test_workflow_engine.py` | Confirmed by repository evidence |
| REQ-006 | Constraints | `tests/agent/workflow/test_workflow_engine.py` | 3 | AC-1, AC-2, AC-3 | `tests/agent/workflow/test_workflow_engine.py` | Explicit in issue |
| REQ-005 | Constraints; Unresolved Questions | `tests/agent/workflow/test_adapter_guards.py` | 3 | AC-4 | `tests/agent/workflow/test_adapter_guards.py` | Derived from confirmed evidence |
| REQ-001 | Implementation Intent; Required Changes | `tests/integration/test_replay_directive_across_restart.py` | 3 | AC-1, AC-3 | `tests/integration/test_replay_directive_across_restart.py` | Derived from confirmed evidence |
| REQ-004 | Repository evidence (tool_preparation task filter) | `tests/integration/test_replay_directive_across_restart.py` | 3 | AC-1, AC-3 | `tests/integration/test_replay_directive_across_restart.py` | Confirmed by repository evidence |
| REQ-007 | Documentation Impact | `docs/23_agent/agent_06_01_tool-execution-and-approval-execution.md` | 4 | AC-5 | Docs checkers and AC-5 review | Explicit in issue |
| REQ-007 | Documentation Impact | `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md` | 4 | AC-5 | Docs checkers and AC-5 review | Explicit in issue |
| REQ-007 | Documentation Impact | `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | 4 | AC-5 | Docs checkers and AC-5 review | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-105816 -->
