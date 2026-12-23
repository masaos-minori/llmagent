## Goal
- Pass the capacity monitor's tracker to the `StateStore` built by `Orchestrator.__init__`, so a `critical` workflow store refuses task creation on the production turn path.

## Scope
**Release unit**: orchestrator-capacity
- One file: `scripts/agent/orchestrator.py`.

## Assumptions
- `StateStore.__init__` already accepts `capacity`; only `task_ops.create_task()` consults it.
- `WorkflowEngineAdapter` refreshes the monitor before `create_task()` and is its only production caller.
- A refusal raises `RuntimeError`, which `handle_turn()` propagates after rolling back the turn.
- Overlap: the Plans wfref002 and sessref005 also edit `orchestrator.py`, and sessref003 the test module; all compatible and later.

## Design decisions
- Wire the tracker where the store is built; no interface change.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`scripts/agent/orchestrator.py`
### Procedure
- Change the `StateStore(...)` call in `Orchestrator.__init__`.
### Method
- One added keyword argument.
### Details
- `self._state_store = StateStore(db_config=ctx.cfg.db, capacity=ctx.capacity_monitor.tracker)`.
- Stale-attempt recovery and event purge stay as they are.

### Companion test files
- `tests/agent/test_orchestrator.py`
  - Procedure: Make every `StateStore` subclass in the module accept and forward `capacity`; add critical and ok turn cases through the production construction path (real `StateStore`, temporary `workflow.sqlite`, real `CapacityMonitor` on `ctx.capacity_monitor`), writing the critical case first and confirming that it fails.
  - Validation: `uv run pytest tests/agent/test_orchestrator.py` passes.

## Compatibility considerations
At `critical`, every user turn is refused until the store is maintained; this is the documented behavior.

## Security considerations
Activates a documented safety guard; no new input.

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/agent/test_orchestrator.py tests/agent/test_capacity_monitor.py tests/agent/workflow tests/integration/test_orchestrator_integration.py` passes.
- `uv run ruff check scripts/ tests/`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports` report nothing.

## Completion criteria
- AC-1: at `critical`, `handle_turn()` raises `RuntimeError` and the `tasks` table stays empty.
- AC-2: construction still runs recovery and purge at `critical`.
- AC-3: at `ok` the turn creates its task and existing tests pass.

## Out of Scope
- Threshold values; the capacity vocabulary; the adapter's store-less branch; the stores in `factory.py` and `session_persister.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — |  |
| 2 | Add or update tests per Validation plan | Completed | — | — |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — |  |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`
- **Source issue**: issues/20261223-003108_wfref001_wire-workflow-capacity-gate.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-012341_wfref001_wire-workflow-capacity-gate.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-103535
- **Related target files**: `scripts/agent/orchestrator.py`, `tests/agent/test_orchestrator.py`
