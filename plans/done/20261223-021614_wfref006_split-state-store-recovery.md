## Goal
- Startup recovery and event purge live in their own operations module, `StateStore` delegates to it, and the unreachable attempt-count guard is gone.

## Priority
Low

## Scope
- **In-Scope**: A new `recovery_ops.py`, the two delegating facade methods, the dead `None` guard and its test, logger names in the recovery tests, the two doc citations and the generated API reference.
- **Out-of-Scope**: Recovery and purge rules; `StateStore._scalar_count`; removing the public `StateStore` methods.
- **Dependencies**: N/A: none beyond the ordering below. wfref007 follows this Plan.
  - **Depends on**: plans/20261223-012555_wfref003_replay-control-turn-scope.md | phase all | it adds a facade method to `scripts/agent/workflow/state_store.py`

## Background
- Task and attempt operations already live in `task_ops` and `attempt_ops`.
- ADR-001 cites `StateStore.recover_stale_attempts()`, so the public methods stay.

## Problem
- `recover_stale_attempts`, `_classify_running_attempts`, `purge_finished_workflow_events` and the report types are in `state_store.py`.
- `session_persister` guards an `int`-returning count against `None`.

## Reason for Change
One module owns connection lifetime, a facade and recovery policy.

## Implementation Intent
Move the code unchanged into an operations module that takes the `SQLiteHelper`, keeping the lock in the facade; drop the guard.

## Requirements
- `REQ-001`: Recovery classification, takeover, task reconciliation and event purge are implemented in `agent/workflow/recovery_ops.py`; SQL, transaction boundaries, log messages and return values are unchanged.
- `REQ-002`: `StateStore.recover_stale_attempts`, `purge_finished_workflow_events` and `last_recovery_report` keep their behavior and hold `_op_lock` around the delegated call.
- `REQ-003`: `session_persister` has no `None` guard for the execute-attempt count and the test that fed `None` is removed.
- `REQ-004`: Documentation citations and the API manifest and generated reference name the new module.

## Implementation Target Files
**Freeze status**: Frozen

Amended 2026-12-23 (fallout): wfref003 moved the terminal-status tuple to `models.py` as `TERMINAL_TASK_STATUSES`; this Plan moves only `_EVENT_RETENTION_SEC` and imports the tuple.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/workflow/recovery_ops.py` | Create the module with `RecoveryReport`, the attempt types, `_classify_running_attempts`, `recover_stale_attempts(db)` returning a `RecoveryReport`, `purge_finished_workflow_events(db)` and `_EVENT_RETENTION_SEC`, importing `TERMINAL_TASK_STATUSES` from `models.py`. | New home of the moved code. | REQ-001 / AC-1, AC-2 | `def _classify_running_attempts` and `_EVENT_RETENTION_SEC` in `state_store.py` (checked in Step 3). | `tests/agent/workflow/test_state_store.py` | Verified |
| `scripts/agent/workflow/state_store.py` | Modify: replace the two method bodies with delegation and remove the moved types, `_EVENT_RETENTION_SEC` and the then-unused `TERMINAL_TASK_STATUSES` import, importing `RecoveryReport`. | Facade only. | REQ-001, REQ-002 / AC-1, AC-3 | `def recover_stale_attempts`, `def purge_finished_workflow_events`; 22554 B (checked in Step 3). | `tests/agent/workflow/test_state_store.py`, `tests/agent/test_orchestrator.py` | Verified |
| `scripts/agent/session_persister.py` | Modify: remove the `execute_attempts is None` block and its comment. | `get_execute_attempt_count` returns `int`. | REQ-003 / AC-4 | `if execute_attempts is None:` after the call (checked in Step 2). | `tests/agent/test_session_persister.py` | Verified |
| `tests/agent/test_session_persister.py` | Modify: remove `test_closes_store_when_attempt_count_is_none`. | It exercises only the removed guard. | REQ-003 / AC-4 | That test sets `return_value = None` (checked in Step 2). | itself | Verified |
| `tests/agent/workflow/test_state_store.py` | Modify: capture the recovery and purge records from the `agent.workflow.recovery_ops` logger. | The records come from the new module's logger. | REQ-001, REQ-002 / AC-3 | `caplog.at_level(..., logger="agent.workflow.state_store")` (checked in Step 3). | itself | Verified |
| `tests/agent/workflow/test_workflow_state_store.py` | Modify: the same logger-name change in the unparseable-timestamp case. | Same reason. | REQ-001 / AC-3 | `logger="agent.workflow.state_store"` in one test (checked in Step 3). | itself | Verified |
| `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` | Modify: cite `recovery_ops.py::_classify_running_attempts()`. | The cited symbol moves. | REQ-004 / AC-5 | `state_store.py::_classify_running_attempts()` (checked in Step 3). | N/A: documentation | Verified |
| `docs/41_db/db_02_architecture_and_schema-schema-reference.md` | Modify: name `recovery_ops.py` as the implementation of the two startup prune paths. | It cites `state_store.py`. | REQ-004 / AC-5 | `both at agent startup (`agent/workflow/state_store.py`)` (checked in Step 3). | N/A: documentation | Verified |
| `registry/manifests/agent_api.yaml` | Modify: regenerate with `tools/generate_reference_table.py --manifests`. | Entries move to the new file. | REQ-004 / AC-6 | `RecoveryReport`, `AttemptEntry`, `ClassifiedAttempt` listed under `state_store.py` (checked in Step 3). | `tools/generate_reference_table.py --check` | Verified |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Modify: regenerate the guarded block with the same command. | It lists the moved types. | REQ-004 / AC-6 | Rows at `state_store.py` (checked in Step 3). | `tools/generate_reference_table.py --check` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/workflow/task_ops.py` | The operations-module pattern and `update_task_status(commit=False)`. | REQ-001 |
| `scripts/agent/workflow/attempt_ops.py` | Pattern. | REQ-001 |
| `tests/agent/workflow/test_stale_recovery_lease.py` | Recovery behavior that must pass unchanged. | REQ-002 |
| `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md` | Cites the facade method, which stays. | REQ-002 |

## Acceptance Criteria
- `AC-1` (REQ-001): `rg -n '_classify_running_attempts|DELETE FROM processed_events WHERE task_id IN' scripts/agent/workflow/state_store.py` returns nothing.
- `AC-2` (REQ-001): The recovery SQL and log format strings are the same text in the new module.
- `AC-3` (REQ-002): `uv run pytest tests/agent/workflow tests/agent/test_orchestrator.py` passes with only logger-name changes in the tests.
- `AC-4` (REQ-003): `rg -n 'returned None' scripts/agent/session_persister.py` returns nothing.
- `AC-5` (REQ-004): `rg -n 'state_store.py::_classify' docs` returns nothing.
- `AC-6` (REQ-004): `uv run python tools/generate_reference_table.py --check` reports no drift.

## Tests
- `REQ-001`, `REQ-002`: the existing state-store, stale-lease and workflow state-store tests.
- `REQ-003`: the remaining session persister tests.

## Documentation Impact
Update `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md`, `docs/41_db/db_02_architecture_and_schema-schema-reference.md` and the generated `agent_14` reference (REQ-004).

## Assumptions
- Overlaps are compatible: mcpcallref004 removes other lines of `test_session_persister.py`; other Plans change other rows of the manifest, generated reference and `agent_03_03`.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/workflow/recovery_ops.py` | Create | Low | N/A (new) | N/A (new) | not applicable (rsynced) |
| `scripts/agent/workflow/state_store.py` | Modify | Low | 10 | High (98% single author) | not applicable (rsynced) |
| `scripts/agent/session_persister.py` | Modify | Low | 15 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_session_persister.py` | Modify | Low | 12 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/workflow/test_state_store.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/workflow/test_workflow_state_store.py` | Modify | Low | 9 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` | Modify | Low | 7 | High (100% single author) | not applicable (rsynced) |
| `docs/41_db/db_02_architecture_and_schema-schema-reference.md` | Modify | Low | 6 | High (100% single author) | not applicable (rsynced) |
| `registry/manifests/agent_api.yaml` | Modify | Low | 66 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Modify | Low | 40 | High (100% single author) | not applicable (rsynced) |

## Design
Path B. Design decision: `recovery_ops.recover_stale_attempts(db)` returns the `RecoveryReport`; the facade stores it in `last_recovery_report` and returns `recovered`, inside `_op_lock`. Alternative of keeping the types in `state_store.py` rejected: it makes a cycle. The module logger is `agent.workflow.recovery_ops`, so test capture names change; no operator-visible text changes. Consumer scan: `RecoveryReport` is imported from `state_store` by `tests/agent/test_orchestrator.py` and stays importable there; `_classify_running_attempts`, `AttemptEntry`, `ClassifiedAttempt`, and `_EVENT_RETENTION_SEC` have no user outside the file. `TERMINAL_TASK_STATUSES` stays declared in `models.py`, where `tool_call_state_ops.py` also imports it. Architecture: internal to `agent.workflow`; no cycle. Persisted schema: no DDL change. Fallout check: `state_store.py` shrinks; the new module is far below 32768 B; the manifest and generated block are rows.

## Implementation steps
1. **Phase 1: Move recovery and purge**
   - [ ] Create `scripts/agent/workflow/recovery_ops.py` (REQ-001)
   - [ ] Delegate from `scripts/agent/workflow/state_store.py` (REQ-001, REQ-002)
2. **Phase 2: Remove the dead guard**
   - [ ] Remove the block in `scripts/agent/session_persister.py` (REQ-003)
   - [ ] Remove the test in `tests/agent/test_session_persister.py` (REQ-003)
   - [ ] Update logger names in `tests/agent/workflow/test_state_store.py` and `tests/agent/workflow/test_workflow_state_store.py` (REQ-002)
3. **Phase 3: Update documentation and references**
   - [ ] Update citations in `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` and `docs/41_db/db_02_architecture_and_schema-schema-reference.md` (REQ-004)
   - [ ] Run `tools/generate_reference_table.py --manifests`, which writes `registry/manifests/agent_api.yaml` and `docs/23_agent/agent_14_reference-api-subpackages-generated.md`, and check the diff holds only these rows (REQ-004)
4. **Phase 4: Verify and hand off deploy**
   - [ ] Run `ruff`, `mypy`, `lint-imports`, the tests, the section 7 coverage check and `tools/run_validation_gates.py` (REQ-001, REQ-002)
   - [ ] Hand off the deploy of the changed `scripts/` files to `skills/deploy/SKILL.md` after commit and push; deploying is the user's decision (REQ-001)

### Release units
**Unit**: move and test capture | **Phases**: 1, 2 | **Reason**: the recovery tests capture the old logger name until Phase 2 lands

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Workflow and persister tests | Unit | `uv run pytest tests/agent/workflow tests/agent/test_session_persister.py -q` | All pass | Pass (301 passed) |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |
| Acceptance `rg` check | Static | `rg -n '_classify_running_attempts\|DELETE FROM processed_events WHERE task_id IN' scripts/agent/workflow/state_store.py` | No match after the change | 3 matching lines before the change (fails as expected) |
| Acceptance `rg` check | Static | `rg -n 'returned None' scripts/agent/session_persister.py` | No match after the change | 1 matching lines before the change (fails as expected) |
| Acceptance `rg` check | Static | `rg -n 'state_store.py::_classify' docs` | No match after the change | 1 matching lines before the change (fails as expected) |
| Workflow and orchestrator tests | Acceptance suite | `uv run pytest tests/agent/workflow tests/agent/test_orchestrator.py -q` | All pass | Pass (410 passed) |

## Risks
- **Risk**: A moved transaction changes recovery atomicity → **Mitigation**: Move the bodies verbatim; the concurrent-recoverer and reconciliation tests pin it.
- **Risk**: Line references in docs drift → **Mitigation**: Cite symbols, not lines.
- **Risk**: Regeneration pulls unrelated rows → **Mitigation**: Inspect the diff and keep only rows of these files.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create module and delegate | Completed | — | 20261223-121206 |  |
| 2 | Guard and tests | Completed | — | 20261223-121206 |  |
| 3 | Docs and generated reference | Completed | — | 20261223-121206 |  |
| 4 | Gates and deploy hand-off | Completed | — | — |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-120433_01_scripts_agent_workflow_recovery_ops.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-120433_02_scripts_agent_workflow_state_store.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-120433_03_scripts_agent_session_persister.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-120433_05_tests_agent_workflow_test_state_store.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-120433_06_tests_agent_workflow_test_workflow_state_store.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-120433_07_docs_23_agent_agent_03_03_turn-processing-flow-workflow-engine.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261223-120433_08_docs_41_db_db_02_architecture_and_schema-schema-reference.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261223-120433_09_registry_manifests_agent_api.yaml.md | 3 | Procedure | Completed | — | — |
| implementations/20261223-120433_10_docs_23_agent_agent_14_reference-api-subpackages-generated.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-003113_wfref006_split-state-store-recovery.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-021614
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/agent/workflow/recovery_ops.py`, `scripts/agent/workflow/state_store.py`, `scripts/agent/session_persister.py`, `tests/agent/test_session_persister.py`, `tests/agent/workflow/test_state_store.py`, `tests/agent/workflow/test_workflow_state_store.py`, `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md`, `docs/41_db/db_02_architecture_and_schema-schema-reference.md`, `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_14_reference-api-subpackages-generated.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes: operations module | `scripts/agent/workflow/recovery_ops.py` | 1 | AC-1, AC-2 | `tests/agent/workflow/test_state_store.py` | Explicit in issue |
| REQ-001 | Required Changes: operations module | `scripts/agent/workflow/state_store.py` | 1 | AC-1, AC-3 | `tests/agent/workflow/test_state_store.py`, `tests/agent/test_orchestrator.py` | Explicit in issue |
| REQ-002 | Constraints: behavior-neutral | `scripts/agent/workflow/state_store.py` | 1 | AC-1, AC-3 | `tests/agent/workflow/test_state_store.py`, `tests/agent/test_orchestrator.py` | Explicit in issue |
| REQ-003 | Required Changes: dead guard | `scripts/agent/session_persister.py` | 2 | AC-4 | `tests/agent/test_session_persister.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes: dead guard | `tests/agent/test_session_persister.py` | 2 | AC-4 | `tests/agent/test_session_persister.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes: operations module | `tests/agent/workflow/test_state_store.py` | 2 | AC-3 | `tests/agent/workflow/test_state_store.py` | Explicit in issue |
| REQ-002 | Constraints: behavior-neutral | `tests/agent/workflow/test_state_store.py` | 2 | AC-3 | `tests/agent/workflow/test_state_store.py` | Explicit in issue |
| REQ-001 | Required Changes: operations module | `tests/agent/workflow/test_workflow_state_store.py` | 2 | AC-3 | `tests/agent/workflow/test_workflow_state_store.py` | Explicit in issue |
| REQ-004 | Required Changes: citations and manifest | `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` | 3 | AC-5 | drift check | Confirmed by repository evidence |
| REQ-004 | Required Changes: citations and manifest | `docs/41_db/db_02_architecture_and_schema-schema-reference.md` | 3 | AC-5 | drift check | Confirmed by repository evidence |
| REQ-004 | Required Changes: citations and manifest | `registry/manifests/agent_api.yaml` | 3 | AC-6 | drift check | Confirmed by repository evidence |
| REQ-004 | Required Changes: citations and manifest | `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | 3 | AC-6 | drift check | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-120433 -->
