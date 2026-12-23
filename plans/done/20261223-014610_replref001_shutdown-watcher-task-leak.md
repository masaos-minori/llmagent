## Goal
- The REPL input loop leaves no shutdown-wait task pending after a read or a turn.

## Priority
Low

## Scope
- **In-Scope**: One private helper that awaits a task against the shutdown event and cancels its waiter in `finally`, used by both races; removal of `shutdown_done`, the watcher closure, and `_turn_active`; tests.
- **Out-of-Scope**: The signal handler, the input controller, `StartupOrchestrator._run_stage`, the graceful window, budget, Ctrl-C cancellation, and break or continue flow.
- **Dependencies**: Runs after the degraded-gate Plan (sessref001), which edits another method of the same module.
  - **Depends on**: plans/20261223-014541_sessref001_degraded-flag-transition.md | phase all | same module; keeps the two edits sequential

## Background
Startup, input reading, and turn waiting each implement the same race separately. The startup one already cancels its waiter on every path.

## Problem
`_read_input` cancels `shutdown_coro` only on the exception path, so each completed read leaves one pending task. In `_await_turn`, `dispatch_task.result()` can raise before `shutdown_task.cancel()`. `_turn_active` is written and never read by production code.

## Reason for Change
Pending tasks and event waiters accumulate for the whole session, one per input line.

## Implementation Intent
Add one helper that returns whether the event won the race and always cancels the waiter; replace both hand-written races with it.

## Requirements
- `REQ-001`: A shutdown waiter is cancelled on every path of `_read_input` and `_await_turn`, including a raising turn and cancellation of the awaiting method.
- `REQ-002`: Both races use one private helper.
- `REQ-003`: `_turn_active`, `shutdown_done`, and the watcher closure are removed, and the class docstring no longer describes them.
- `REQ-004`: The graceful window, budget, Ctrl-C cancellation, and break or continue flow are unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/repl_input_loop.py` | Modify the module to add the helper, use it in `_read_input` and `_await_turn`, and delete `_turn_active`. | The waiters leak. | `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004` / `AC-1`, `AC-2`, `AC-3` | `scripts/agent/repl_input_loop.py` `async def _shutdown_watcher() -> None:`, `shutdown_task: asyncio.Future[Any] = asyncio.ensure_future(`, `self._turn_active: bool = False` (checked in Step 2) | `tests/agent/test_repl.py` | Verified |
| `tests/agent/test_repl.py` | Add pending-task cases after several reads and after a raising turn, and drop the `_turn_active` assignments. | No leak coverage; the assignments set an unused attribute. | `REQ-001`, `REQ-003` / `AC-1`, `AC-3` | `tests/agent/test_repl.py` `repl._turn_active = True`, `async def test_shutdown_during_input_cancels_input_coro` (checked in Step 2) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tests/agent/test_repl_error_handling.py` | Exercises `_repl_loop` error paths that reach `_await_turn`. | `REQ-004` |
| `tests/agent/test_repl_shutdown_machine.py` | Exercises the shutdown paths. | `REQ-004` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): After several completed reads and one raising turn with an unset shutdown event, no shutdown-wait task remains pending once the loop has run one cycle.
- `AC-2` (`REQ-004`): The existing REPL shutdown, interrupt, and error-handling tests pass.
- `AC-3` (`REQ-002`, `REQ-003`): `rg -n "_turn_active|shutdown_done|_shutdown_watcher" scripts tests` finds nothing.

## Tests
- `REQ-001`: Regression case counting pending tasks; write it first.
- `REQ-004`: Existing REPL tests.
- `REQ-002`, `REQ-003`: Search.

## Documentation Impact
N/A: internal behavior.

## Assumptions
- A cancelled waiter needs one loop iteration to finish; the test yields once before counting.
- Overlap judgment: sequencing dependency on the degraded-gate Plan (recorded in Scope); it edits the gate in another method of the same module.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/repl_input_loop.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/test_repl.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
- Path A: two files, private helper only.
- The helper takes the task, creates the event waiter, runs `asyncio.wait` with `FIRST_COMPLETED`, returns whether the waiter is done, and cancels the waiter in `finally`. It does not cancel the raced task.
- `_read_input` keeps cancelling its input task on shutdown and on an error from the race, and also when the await is cancelled.
- `_await_turn` reads `dispatch_task.done()` right after the helper returns, with no await between, which preserves the both-completed branch.

## Implementation steps
1. **Phase 1: Failing test**
   - [ ] Add the cases and confirm they fail; drop the `_turn_active` assignments (`REQ-001`, `REQ-003`; `tests/agent/test_repl.py`).
2. **Phase 2: Helper**
   - [ ] Add the helper, use it, and remove the dead state (`REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`; `scripts/agent/repl_input_loop.py`).
3. **Phase 3: Verification and deployment hand-off**
   - [ ] Run the Validation plan commands (`REQ-004`; `scripts/agent/repl_input_loop.py`).
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` after commit and push; deploying is the user's decision (`REQ-001`; `scripts/agent/repl_input_loop.py`).

### Release units
**Unit**: waiter helper | **Phases**: 1, 2 | **Reason**: the leak cases fail until the helper lands

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| REPL tests | Unit | `uv run pytest tests/agent/test_repl.py tests/agent/test_repl_error_handling.py tests/agent/test_repl_shutdown_machine.py` | All pass | Pass (existing cases) |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |

## Risks
- **Risk**: The shutdown and completion race changes order. → **Mitigation**: The branch conditions are kept and read with no intervening await; the existing shutdown cases cover both orders.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the leak cases | Completed | — | 20261223-153340 |  |
| 2 | Replace both races | Completed | — | 20261223-153340 |  |
| 3 | Validate and hand off | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-093841_01_scripts_agent_repl_input_loop.py.md | 2,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-002435_replref001_shutdown-watcher-task-leak.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-014610
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/agent/repl_input_loop.py`, `tests/agent/test_repl.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/repl_input_loop.py` | 2, 3 | AC-1, AC-2, AC-3 | `tests/agent/test_repl.py` | Explicit in issue |
| REQ-002 | Implementation Intent | `scripts/agent/repl_input_loop.py` | 2, 3 | AC-1, AC-2, AC-3 | `tests/agent/test_repl.py` | Explicit in issue |
| REQ-003 | Required Changes | `scripts/agent/repl_input_loop.py` | 2, 3 | AC-1, AC-2, AC-3 | `tests/agent/test_repl.py` | Confirmed by repository evidence |
| REQ-004 | Constraints | `scripts/agent/repl_input_loop.py` | 2, 3 | AC-1, AC-2, AC-3 | `tests/agent/test_repl.py` | Explicit in issue |
| REQ-001 | Required Changes | `tests/agent/test_repl.py` | 1 | AC-1, AC-3 | `tests/agent/test_repl.py` | Explicit in issue |
| REQ-003 | Required Changes | `tests/agent/test_repl.py` | 1 | AC-1, AC-3 | `tests/agent/test_repl.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-093841 -->
