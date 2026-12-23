## Goal
- A `critical` capacity level of `workflow.sqlite` refuses task creation on the production turn path.

## Priority
High

## Scope
- **In-Scope**: Pass the capacity monitor's tracker to the `StateStore` that `Orchestrator.__init__` builds; make the test subclasses of `StateStore` accept the argument; add a test through the production construction path.
- **Out-of-Scope**: Threshold values; the capacity vocabulary; the adapter's store-less branch (issue wfref002); the stores built in `factory.py` and `session_persister.py`, which never create tasks.
- **Dependencies**: This change is implemented before issue wfref002, which deletes the adapter branch that holds the current `capacity=` wiring; it has no dependency of its own.

## Background
The amem006 Plan added the refusal in `task_ops`; the capthr001 Plan required the Agent to pass its tracker to the workflow create path and wired only the adapter's store-less branch.

## Problem
`Orchestrator.__init__` builds `StateStore(db_config=ctx.cfg.db)` without `capacity=`. `WorkflowEngineAdapter.execute_turn()` passes that store to `_init_workflow_task()`, so `task_ops._refuse_if_critical()` receives `None` and returns.

## Reason for Change
A documented production safety guard on `workflow.sqlite` is inactive.

## Implementation Intent
Supply the capacity monitor's tracker where the orchestrator builds the store. The adapter already refreshes the monitor before `create_task()`.

## Requirements
- `REQ-001`: The orchestrator's `StateStore` receives `ctx.capacity_monitor.tracker`.
- `REQ-002`: At a `critical` workflow level, a turn through `Orchestrator` and the adapter creates no task and the refusal reaches the caller of `handle_turn()`.
- `REQ-003`: Non-critical levels behave as before, and read paths and startup recovery keep working at a `critical` level.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/orchestrator.py` | Modify the `StateStore(...)` call in `Orchestrator.__init__` to pass `capacity=ctx.capacity_monitor.tracker`. | The production store has no tracker. | `REQ-001`, `REQ-003` / `AC-1`, `AC-2` | `scripts/agent/orchestrator.py` `self._state_store = StateStore(db_config=ctx.cfg.db)` (checked in Step 2) | `tests/agent/test_orchestrator.py` | Verified |
| `tests/agent/test_orchestrator.py` | Modify the nine `StateStore` subclasses whose `__init__` takes only `db_config` to accept `capacity`, and add the critical-level and ok-level turn cases. | The new keyword raises `TypeError` in those subclasses, and no test covers the production construction path. | `REQ-002`, `REQ-003` / `AC-1`, `AC-3` | `tests/agent/test_orchestrator.py` `def __init__(self, *, db_config: DbConfig)` in `TempStateStore`, `FailingHaltStore`, `SpyStateStore` (nine definitions) (checked in Step 3) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/workflow/state_store.py` | The constructor already accepts `capacity`; no change is needed, although the issue lists the file. | `REQ-001` |
| `scripts/agent/workflow/task_ops.py` | Only `create_task()` calls `_refuse_if_critical()`. | `REQ-002`, `REQ-003` |
| `scripts/agent/workflow_engine_adapter.py` | Refreshes the monitor and creates the task with the injected store. | `REQ-002` |
| `scripts/agent/capacity_monitor.py` | `CapacityMonitor` and its `tracker` property. | `REQ-001` |
| `tests/agent/test_capacity_monitor.py` | Shows how to build a monitor with synthetic critical and ok pairs; no change is needed. | `REQ-002` |
| `tests/agent/workflow/test_adapter_store_ownership.py` | Builds a real orchestrator with a mock context; confirms the mock tracker refuses nothing. | `REQ-003` |

## Acceptance Criteria
- `AC-1` (`REQ-001`, `REQ-002`): With a monitor that reports `critical` for `workflow`, `Orchestrator.handle_turn()` raises `RuntimeError` naming the refusal and the `tasks` table stays empty.
- `AC-2` (`REQ-003`): With the same critical monitor, constructing the orchestrator still runs stale-attempt recovery and event purge.
- `AC-3` (`REQ-003`): With an `ok` level the turn creates its task, and the existing orchestrator, workflow, and capacity tests pass.

## Tests
- `REQ-002`, `REQ-003`: New cases in `tests/agent/test_orchestrator.py` with a real `StateStore` on a temporary `workflow.sqlite` (not a subclass that replaces the arguments) and a real `CapacityMonitor` on `ctx.capacity_monitor`. The critical case MUST fail before the source change. A test that builds the store with a tracker directly does not satisfy this.

## Documentation Impact
N/A: `docs/41_db/db_08_active_databases.md` already states that a critical level refuses task creation.

## Assumptions
- A refusal surfaces as the exception of `handle_turn()`; the REPL's per-turn handler keeps the session usable.
- Every turn creates a task, so a `critical` level refuses every user turn until the store is maintained. This is the documented behavior.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | None. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/orchestrator.py` | Modify | Medium | N/A | N/A | not applicable (rsynced) |
| `tests/agent/test_orchestrator.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
- Path A: two files, no interface or schema change.
- Module size: `scripts/agent/orchestrator.py` is 11658 B (gate 32768 B).

## Implementation steps
1. **Phase 1: Wire the tracker**
   - [ ] Pass `capacity=ctx.capacity_monitor.tracker` to the `StateStore` call (`REQ-001`, `REQ-003`; `scripts/agent/orchestrator.py`).
2. **Phase 2: Tests**
   - [ ] Update the nine subclass signatures to accept and forward `capacity`, and add the two turn cases (`REQ-002`, `REQ-003`; `tests/agent/test_orchestrator.py`).
3. **Phase 3: Verification and deployment hand-off**
   - [ ] Run the Validation plan commands (`REQ-001`; `scripts/agent/orchestrator.py`).
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` after commit and push; deploying is the user's decision (`REQ-001`; `scripts/agent/orchestrator.py`).

### Release units
**Unit**: orchestrator-capacity | **Phases**: 1, 2 | **Reason**: the new keyword breaks the existing test subclasses until they accept it.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Orchestrator, workflow, capacity tests | Unit / Integration | `uv run pytest tests/agent/test_orchestrator.py tests/agent/test_capacity_monitor.py tests/agent/workflow tests/integration/test_orchestrator_integration.py` | All pass | 198 passed (without `tests/agent/workflow`); 255 passed (`tests/agent/workflow`) |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed lines against master; orchestrator.py 98% |

## Risks
- **Risk**: After the fix a `critical` workflow store refuses every user turn. → **Mitigation**: This is the documented behavior; the refusal message names the store, and the startup readiness display already reports the level.
- **Risk**: A test context without `capacity_monitor` fails at construction. → **Mitigation**: The callers found use `MagicMock` contexts, whose mock level is not `CRITICAL`; run the listed suites.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Wire the tracker | Completed | — | 20261223-104408 |  |
| 2 | Tests | Completed | — | 20261223-104408 |  |
| 3 | Verification and deployment hand-off | Completed | — | — |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-103535_01_scripts_agent_orchestrator.py.md | 1,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-003108_wfref001_wire-workflow-capacity-gate.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-012341
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/agent/orchestrator.py`, `tests/agent/test_orchestrator.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/orchestrator.py` | 1, 3 | AC-1, AC-2 | `tests/agent/test_orchestrator.py` | Explicit in issue |
| REQ-003 | Acceptance Criteria; Constraints | `scripts/agent/orchestrator.py` | 1, 3 | AC-1, AC-2 | `tests/agent/test_orchestrator.py` | Explicit in issue |
| REQ-002 | Required Changes; Acceptance Criteria | `tests/agent/test_orchestrator.py` | 2 | AC-1, AC-3 | `tests/agent/test_orchestrator.py` | Explicit in issue |
| REQ-003 | Acceptance Criteria; Constraints | `tests/agent/test_orchestrator.py` | 2 | AC-1, AC-3 | `tests/agent/test_orchestrator.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-103535 -->
