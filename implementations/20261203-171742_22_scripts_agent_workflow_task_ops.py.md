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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Depends on Plan rows 1 and 18 |
| 2 | Add or update tests per Validation plan (companion `tests/agent/workflow/test_workflow_engine.py`) | Pending | — | — | — |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | — |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | — |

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
