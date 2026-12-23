## Goal
- `WorkflowEngineAdapter` never constructs or closes a `StateStore` and takes no unused constructor parameters.

## Priority
Low

## Scope
- **In-Scope**: Make the store a required input of task initialization; delete the local construction and ownership tracking; remove the `diagnostic_store` and `tracer` constructor parameters and the orchestrator's matching arguments; rewrite the store-less tests.
- **Out-of-Scope**: Capacity wiring; the resume branch (kept by the wfref004 decision); `WorkflowEngineWiringError`.
- **Dependencies**: The tracker wiring of wfref001 lands first, because this change deletes the branch that holds the current `capacity=` argument. The wfref004 Plan keeps the resume branch of the same function. Issue sessref005 edits the same orchestrator construction block.
  - **Depends on**: plans/20261223-012341_wfref001_wire-workflow-capacity-gate.md | phase all | the only `capacity=` wiring must exist on the production path before the branch is deleted

## Background
The wfaudit006 Plan required deleting `_owns_state_store` but kept a store-less local path for a direct CLI `task-init` caller. No such caller exists in `scripts/`, `deploy/`, `init.d/`, or `tools/`.

## Problem
`execute_turn()` always passes `self._state_store` to `_init_workflow_task()`, so the `store is None` branch, `_owns_state_store`, and the store close in the `execute_turn()` cleanup are dead. `diagnostic_store` and `tracer` are stored and never read.

## Reason for Change
The dead branch hides where the capacity tracker must be wired.

## Implementation Intent
Require the store and delete ownership tracking.

## Requirements
- `REQ-001`: `_init_workflow_task()` requires a `store` argument, and the adapter never constructs or closes a `StateStore`.
- `REQ-002`: The adapter has no `diagnostic_store` or `tracer` parameter or attribute, and the orchestrator passes neither.
- `REQ-003`: The injected store stays usable after a turn, and `WorkflowEngineWiringError` is kept.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/workflow_engine_adapter.py` | Modify `_init_workflow_task()` to take a required keyword-only `store`, pass `store=` from the settled wrapper, and delete ownership tracking and the two unused parameters. | The branch and the parameters are dead. | `REQ-001`, `REQ-002`, `REQ-003` / `AC-1`, `AC-2` | `scripts/agent/workflow_engine_adapter.py` `if store is None:`, `self._owns_state_store`, `self._diagnostic_store = diagnostic_store`, `self._tracer = tracer` with no other read (checked in Step 2) | `tests/agent/workflow/test_adapter_store_ownership.py` | Verified |
| `scripts/agent/orchestrator.py` | Delete the `diagnostic_store=` and `tracer=` arguments of the `WorkflowEngineAdapter(...)` call. | The parameters no longer exist. | `REQ-002` / `AC-2` | `scripts/agent/orchestrator.py` `self._workflow_adapter = WorkflowEngineAdapter(` (checked in Step 2) | `tests/agent/workflow/test_adapter_store_ownership.py` | Verified |
| `tests/agent/workflow/test_adapter_store_ownership.py` | Rewrite the two store-less cases into one case that keeps the injected store open after a turn, and update the module docstring. | Both cases call `_init_workflow_task()` without a store. | `REQ-001`, `REQ-003` / `AC-3` | `tests/agent/workflow/test_adapter_store_ownership.py` `adapter._init_workflow_task(orch._ctx, "ownership-session")` in both cases (checked in Step 3) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tests/agent/test_orchestrator.py` | Calls `_init_workflow_task()` with `store=` and patches it; no change is needed. | `REQ-001` |
| `tests/integration/test_orchestrator_integration.py` | Patches the adapter module's `StateStore` name, which must stay importable; calls with `store=`. | `REQ-001` |
| `tests/agent/workflow/test_no_workflow_bypass.py` | Constructs the adapter without the two removed parameters. | `REQ-002` |
| `tests/agent/workflow/test_adapter_alias_surface.py` | Constructs the adapter without the two removed parameters. | `REQ-002` |
| `scripts/shared/store_offload.py` | `run_store_call()` forwards keyword arguments. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `scripts/agent/workflow_engine_adapter.py` contains no `StateStore(` call, no `store.close()`, no `self._state_store.close()`, and no `_owns_state_store`.
- `AC-2` (`REQ-002`): The adapter signature has neither parameter, and `mypy` passes.
- `AC-3` (`REQ-003`): After a turn the injected store still answers queries; the adapter guard tests pass.

## Tests
- `REQ-001`, `REQ-003`: Rewritten case in `tests/agent/workflow/test_adapter_store_ownership.py`.
- `REQ-002`: Existing adapter, orchestrator, and integration tests.

## Documentation Impact
N/A: `rg` over `docs/` found no wording about adapter-owned stores.

## Assumptions
- The overlap with the wfref003 Plan on `scripts/agent/workflow_engine_adapter.py` is compatible: that Plan adds a retirement call to the `execute_turn()` cleanup, this one removes the store close from it. Either order works; the later one rebases.
- This change supersedes the store-less requirements (REQ-002, REQ-004) of the wfaudit006 Plan.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | The wfref001 Plan is not implemented yet. It orders the work but decides no row of this Plan. | Its Execution Status rows are Pending | Implement it first (`Depends on` bullet) | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/workflow_engine_adapter.py` | Modify | Medium | 9 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/orchestrator.py` | Modify | Low | 6 | High (96% single author) | not applicable (rsynced) |
| `tests/agent/workflow/test_adapter_store_ownership.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B: changes a class constructor used across modules.
- Signature: `_init_workflow_task(ctx, session_id, existing_task_id=None, *, store: StateStore)`. Keeping the parameter leaves the existing tests that pass `store=` unchanged. Alternative rejected: drop the parameter and read `self._state_store`, which rewrites every such test.
- `StateStore` stays imported at module level: it annotates the constructor and tests patch the name.
- Consumers: `scripts/agent/orchestrator.py` is the only production constructor of the adapter.

## Implementation steps
1. **Phase 1: Adapter and caller**
   - [ ] Require the store and remove the branch, the ownership flag, the close, and the two parameters (`REQ-001`, `REQ-002`, `REQ-003`; `scripts/agent/workflow_engine_adapter.py`).
   - [ ] Remove the two arguments (`REQ-002`; `scripts/agent/orchestrator.py`).
2. **Phase 2: Tests**
   - [ ] Rewrite the store-ownership cases, keeping the injected-store assertion (`REQ-001`, `REQ-003`; `tests/agent/workflow/test_adapter_store_ownership.py`).
3. **Phase 3: Verification and deployment hand-off**
   - [ ] Run the Validation plan commands (`REQ-001`; `scripts/agent/workflow_engine_adapter.py`).
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` after commit and push; deploying is the user's decision (`REQ-002`; `scripts/agent/orchestrator.py`).

### Release units
**Unit**: adapter-store | **Phases**: 1, 2 | **Reason**: the required argument breaks the two store-less tests until they are rewritten.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Adapter and orchestrator tests | Unit / Integration | `uv run pytest tests/agent/workflow tests/agent/test_orchestrator.py tests/integration/test_orchestrator_integration.py` | All pass | Pass (255 passed for `tests/agent/workflow`; the orchestrator modules within 198 passed) |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed lines against master |

## Risks
- **Risk**: The branch is deleted before the tracker is wired on the production path. → **Mitigation**: The `Depends on` bullet orders wfref001 first.
- **Risk**: A test patching a removed name fails at patch time. → **Mitigation**: `StateStore` stays imported; run the listed suites.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Adapter and caller | Completed | — | 20261223-152215 |  |
| 2 | Tests | Completed | — | 20261223-152215 |  |
| 3 | Verification and deployment hand-off | Completed | — | 20261223-152215 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-150600_01_scripts_agent_workflow_engine_adapter.py.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261223-150600_02_scripts_agent_orchestrator.py.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261223-150600_03_tests_agent_workflow_test_adapter_store_ownership.py.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-003109_wfref002_adapter-dead-store-branch.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-012825
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/agent/workflow_engine_adapter.py`, `scripts/agent/orchestrator.py`, `tests/agent/workflow/test_adapter_store_ownership.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes; Acceptance Criteria | `scripts/agent/workflow_engine_adapter.py` | 1, 3 | AC-1, AC-2 | `tests/agent/workflow/test_adapter_store_ownership.py` | Explicit in issue |
| REQ-002 | Required Changes | `scripts/agent/workflow_engine_adapter.py` | 1, 3 | AC-1, AC-2 | `tests/agent/workflow/test_adapter_store_ownership.py` | Explicit in issue |
| REQ-003 | Acceptance Criteria; Constraints | `scripts/agent/workflow_engine_adapter.py` | 1, 3 | AC-1, AC-2 | `tests/agent/workflow/test_adapter_store_ownership.py` | Explicit in issue |
| REQ-002 | Required Changes | `scripts/agent/orchestrator.py` | 1, 3 | AC-2 | `tests/agent/workflow/test_adapter_store_ownership.py` | Explicit in issue |
| REQ-001 | Required Changes; Acceptance Criteria | `tests/agent/workflow/test_adapter_store_ownership.py` | 2 | AC-3 | `tests/agent/workflow/test_adapter_store_ownership.py` | Explicit in issue |
| REQ-003 | Acceptance Criteria; Constraints | `tests/agent/workflow/test_adapter_store_ownership.py` | 2 | AC-3 | `tests/agent/workflow/test_adapter_store_ownership.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-150600 -->
