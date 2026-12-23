## Goal
- Rewrite the two store-less cases into one case that keeps the injected store open after a turn, and update the module docstring.

## Scope
**Release unit**: adapter-store
- One file: `tests/agent/workflow/test_adapter_store_ownership.py`.

## Assumptions
- The overlap with the wfref003 Plan on `scripts/agent/workflow_engine_adapter.py` is compatible: that Plan adds a retirement call to the `execute_turn()` cleanup, this one removes the store close from it. Either order works; the later one rebases.
- This change supersedes the store-less requirements (REQ-002, REQ-004) of the wfaudit006 Plan.

## Design decisions
- Path B: changes a class constructor used across modules.
- Signature: `_init_workflow_task(ctx, session_id, existing_task_id=None, *, store: StateStore)`. Keeping the parameter leaves the existing tests that pass `store=` unchanged. Alternative rejected: drop the parameter and read `self._state_store`, which rewrites every such test.
- `StateStore` stays imported at module level: it annotates the constructor and tests patch the name.
- Consumers: `scripts/agent/orchestrator.py` is the only production constructor of the adapter.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`tests/agent/workflow/test_adapter_store_ownership.py`
### Procedure
- Rewrite the store-ownership cases, keeping the injected-store assertion (`REQ-001`, `REQ-003`; `tests/agent/workflow/test_adapter_store_ownership.py`).
### Method
- Both cases call `_init_workflow_task()` without a store.
### Details
- Both cases call `_init_workflow_task()` without a store.
- `REQ-001`: `_init_workflow_task()` requires a `store` argument, and the adapter never constructs or closes a `StateStore`.
- `REQ-003`: The injected store stays usable after a turn, and `WorkflowEngineWiringError` is kept.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/agent/workflow tests/agent/test_orchestrator.py tests/integration/test_orchestrator_integration.py`
- `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`
- `PYTHONPATH=scripts uv run lint-imports`
- `rules/toolchain.md` section 7

## Completion criteria
- `AC-3` (`REQ-003`): After a turn the injected store still answers queries; the adapter guard tests pass.

## Out of Scope
- Capacity wiring; the resume branch (kept by the wfref004 decision); `WorkflowEngineWiringError`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-152215 | 20261223-152215 | Implemented; validation gates and tests passed |
| 2 | Add or update tests per Validation plan | Completed | 20261223-152215 | 20261223-152215 | Implemented; validation gates and tests passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-152215 | 20261223-152215 | Implemented; validation gates and tests passed |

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
- **Requirement ID**: `REQ-001`, `REQ-003`
- **Source issue**: issues/20261223-003109_wfref002_adapter-dead-store-branch.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-012825_wfref002_adapter-dead-store-branch.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-150600
- **Related target files**: `tests/agent/workflow/test_adapter_store_ownership.py`
