## Goal

Refuse new task creation at `critical` in the task-creation write path and return a failed result rather than a success result (REQ-005, AC-4).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `scripts/agent/workflow/task_ops.py`.

## Assumptions
- The level is read from the shared revalidation tracker for `workflow.sqlite`; this module takes no measurement.
- Refusal reuses the failure shape the workflow layer already reports, so no new exception type is introduced.

## Design decisions
- Admission is decided at `create_task`, the owning write path, rather than through a generic gate (ADR-008 DD-25 prohibits a generic capacity gate).
- A refused creation must not be observable as a created task: the function returns or raises the failure the caller already handles, so the engine cannot report success for a task that was never persisted.
- `scripts/agent/workflow/state_store.py` needs no change: it already reports failure when persistence fails, which is recorded as a correction to the Issue's target list.

## Alternatives considered
- Guarding the engine's stage runner instead of `create_task` — rejected: the plan places admission at the owning write path, and a stage runner also covers reads.
- Returning a `TaskRecord` with a failure flag — rejected: AC-4 requires no success reported when persistence fails.

## Implementation
### Target file
`scripts/agent/workflow/task_ops.py`
### Procedure
- Add a guard at the start of `create_task` that consults the level for `workflow.sqlite` and refuses the insert when the level is critical.
- Report the refusal as a failed result, not as a created task.
### Method
- The guard reads the level from the tracker through the store-to-path map; the insert itself is unchanged.
- Task identity semantics are untouched: the nonce and the `task_id` rules in the existing docstring stay as documented.
### Details
- Existing tasks are not affected: only new creation is refused, so resume across a retained `workflow.sqlite` keeps working.
- Correction on the failure shape: "return a failed result" is not implementable here, because `create_task` returns a `TaskRecord` and has no result object to carry a failure, and writing `status = 'failed'` would require inserting the row the procedure refuses to create. The turn-exit table states the same: a task-creation failure before the engine starts writes no status. So the guard raises.
- Correction on the exception type: `WorkflowHaltError` cannot be used from this module — `workflow_engine.py:21` imports `state_store`, which imports `task_ops` (`state_store.py:25`), so `task_ops` importing `workflow_engine` would create a cycle. The refusal raises `RuntimeError`, which is the shape this call site already reports (`workflow_engine_adapter.py:290`, `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md:39-42`) and is recorded as the turn `error_kind` by the caller's catch-all (`scripts/agent/orchestrator.py:212-213`). No new exception type is introduced. `ValueError` (`task_ops.py:80`) is not used because it is the status-vocabulary violation shape, and a capacity level is a runtime precondition, not an argument value.
- Correction on the reference-file claim: `state_store.py:258-345` is `recover_stale_attempts`, which reports recovery counts in `last_recovery_report`, not persistence failure. The no-change decision for `state_store.py` still holds, but for a different reason: failure reporting for this path is the caller's catch-all (`scripts/agent/orchestrator.py:212-222`) and the engine's catch-all (`workflow_engine.py:290`), and the store's CRUD wrapper adds no reporting of its own.
- Correction on wiring: the tracker is a keyword-only parameter defaulting to `None`, and no Plan row wires it (`state_store.create_task` is a Reference file and cannot pass one), so the guard admits every creation unless the caller supplies the tracker the collector feeds. `WORKFLOW_STORE_KEY = "workflow"` matches the `workflow` key of `db.config.CAPACITY_STORE_PATH_KEYS`.
- Correction on the test assertion: "no success result is returned when persistence fails" is asserted as the return shape (the guard raises, so no `TaskRecord` is returned and no row exists). The turn-result mapping lives in `workflow_engine_adapter.py` and `orchestrator.py`, which are not Plan target files, so the test cannot assert the `error_kind` through them.

### Execution notes
- The refusal is logged and raises before `db.execute`, so a refused creation leaves no row.
- `audit_workflow_start` is not called for a refused creation: the caller's audit for the turn end still records the failure as `error_kind`.
- Correction on the importer count: actual fan-in is 1 (`agent.workflow.state_store`), not 4; 5 test modules import the module. The guard is additive and existing callers keep working because the parameter defaults to `None`.

### Companion test files
- `tests/agent/workflow/test_workflow_engine.py`
  - Procedure: add an admission case that asserts no new task is created at critical and that no success result is returned when persistence fails.
  - Validation: `uv run pytest tests/agent/workflow/test_workflow_engine.py` reports the new case passing.

## Compatibility considerations
- The module has 4 importers; the guard is additive and the signature stays the same.

## Security considerations
- No new boundary; the guard only declines a write.

## Rollback considerations
- Revert the commit; the guard has no consumer outside the tests.

## Validation plan
- `uv run pytest tests/agent/workflow/test_workflow_engine.py`
- `uv run ruff check`, `uv run mypy`

## Completion criteria
- A critical workflow store refuses new task creation and the caller sees a failure instead of a created task (AC-4).

## Out of Scope
- The vocabulary, the collector, the state store, and readiness reporting.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-03 | 2026-12-03 | _refuse_if_critical() added at the entry of create_task, before any statement runs; the refusal raises RuntimeError because a function returning TaskRecord has no result to carry a failure and writing status failed would require the row the procedure refuses. WorkflowHaltError is unavailable from this module (import cycle through state_store), so the module's documented refusal shape is used: RuntimeError, as the caller already reports at the same call site. |
| 2 | Add or update tests per Validation plan (companion `tests/agent/workflow/test_workflow_engine.py`) | Completed | 2026-12-03 | 2026-12-03 | TestCapacityAdmissionAtTaskCreation added (4 cases): new creation refused at critical with no row, creation runs at warning, creation runs without a tracker, an existing task is still readable at critical so resume keeps working. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-03 | 2026-12-03 | test_workflow_engine.py reports 42 passed (38 existing + 4 new); tests/agent/workflow/ reports 240 passed; ruff, mypy, lint-imports (10 contracts KEPT) and the validation gates pass; module 6196 B of 32768. Importer count corrected to fan-in 1 plus 5 test modules. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 2026-12-03 | 2026-12-03 | prose documentation is out of scope; the new keyword-only parameter changed the public signature, so tools/generate_reference_table.py --manifests regenerated registry/manifests/agent_api.yaml and docs/23_agent/agent_14_reference-api-subpackages-generated.md. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-005`, `AC-4`
- **Source issue**: `issues/20261127-085934_amem006_sqlite-capacity-policies.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-155954_amem006_sqlite-capacity-policies.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-171742
- **Related target files**: `scripts/agent/workflow/task_ops.py`, `tests/agent/workflow/test_workflow_engine.py`
