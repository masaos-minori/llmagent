## Goal
- The REPL input loop leaves no shutdown-wait task pending after a read or a turn, using one private helper for both races (REQ-001 cancel the waiter on every path; REQ-002 one helper for both races; REQ-003 remove the dead state; REQ-004 behavior unchanged).

## Scope
**Release unit**: waiter helper
- In-Scope: a private helper used by `_read_input` and `_await_turn`, and removal of `_turn_active` with the watcher closure and `shutdown_done` locals it duplicates.
- Out-of-Scope: the signal handler, the input controller, `StartupOrchestrator._run_stage`, the graceful window, budget, Ctrl-C cancellation, and break or continue flow.

## Assumptions
- Implementation order: this Plan runs after the sessref001 Plan (its Scope records the dependency); sessref001 edits the degraded gate in another method of the same module.
- A cancelled waiter needs one loop iteration to finish; the leak test yields once before counting (Plan Assumptions).

## Design decisions
- One private helper owns the race: it creates the event waiter, runs `asyncio.wait` with `FIRST_COMPLETED`, returns whether the waiter is done, and cancels the waiter in `finally`; it does not cancel the raced task (Plan Design).
- `_read_input` keeps cancelling its own input task on shutdown, on a raising race, and when the await itself is cancelled; only the shutdown waiter's cleanup moves into the helper.
- `_await_turn` reads `dispatch_task.done()` immediately after the helper returns, with no await between, which preserves the both-completed branch (Plan Risks mitigation).

## Alternatives considered
- Recorded in the Plan: keeping the two hand-written races (rejected: each completed read leaves one pending task).

## Implementation
### Target file
`scripts/agent/repl_input_loop.py`

### Procedure
1. Add the helper method `_race_with_shutdown(task)` (new): it creates the shutdown-event waiter, awaits `asyncio.wait` with `FIRST_COMPLETED` over the task and the waiter, returns whether the waiter completed, and cancels the waiter in `finally`.
2. Rewrite the race in `_read_input` to use the helper: replace the nested `_shutdown_watcher` closure, the `shutdown_done` nonlocal, and the manual `shutdown_coro.cancel()`; keep the input-task cancellation on every failure path.
3. Rewrite the race in `_await_turn` to use the helper and then read `dispatch_task.done()` with no intervening await.
4. Delete `self._turn_active` and reword the class docstring bullets that name `_shutdown_watcher` and `shutdown_done`.
5. Confirm with the companion tests that the leak cases now pass.

### Method
- Private-helper extraction; branch conditions are kept, only their source changes from local flags to the helper's return value.

### Details
- In `_await_turn`, the existing shutdown branch (`shutdown_task in done`) and the both-completed branch must keep their current order; the helper's return value replaces the `shutdown_task in done` check (verify with the existing shutdown cases, which cover both orders).
- `rg -n "_turn_active|shutdown_done|_shutdown_watcher" scripts tests` must print nothing after the change (Plan AC-3).

### Companion test files
- `tests/agent/test_repl.py`
  - Procedure: add a case that runs several completed reads plus one raising turn with an unset shutdown event, yields once, and asserts no shutdown-wait task remains pending (write it first and confirm it fails); drop the `repl._turn_active` assignments from the shutdown-handler case, keeping the case itself.
  - Validation: `uv run pytest tests/agent/test_repl.py tests/agent/test_repl_error_handling.py tests/agent/test_repl_shutdown_machine.py`; the leak case fails before the helper lands and passes after it.

## Compatibility considerations
- No public symbol changes; the helper is private (Plan Assumptions).
- The graceful window, budget, Ctrl-C cancellation, and break or continue flow are unchanged (REQ-004), covered by the existing shutdown, interrupt, and error-handling tests.

## Security considerations
- N/A: internal task-lifecycle change.

## Rollback considerations
- Revert the commit; the leak tests revert with it (release unit: leak cases fail without the helper, so land tests and helper in one unit).

## Validation plan
- `uv run pytest tests/agent/test_repl.py tests/agent/test_repl_error_handling.py tests/agent/test_repl_shutdown_machine.py`
- `uv run ruff check scripts/ tests/` and `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`
- `PYTHONPATH=scripts uv run lint-imports`

## Completion criteria
- After several completed reads and one raising turn no shutdown-wait task remains pending (Plan AC-1); the search in AC-3 prints nothing; the existing REPL shutdown, interrupt, and error-handling tests pass (AC-2).

## Out of Scope
- `StartupOrchestrator._run_stage`, which already cancels its waiter; the degraded gate edited by the sessref001 Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the failing leak cases and drop the `_turn_active` assignments (companion) | Completed | 20261223-140156 | 20261223-151103 | Release unit: tests and helper land together Added TestShutdownWaiterLeak (recording Event subclass counts unfinished wait(); detects the leak without naming the pre-fix closures). Fail-before evidence: with the pre-fix module the case reports 4 pending waits (3 reads + 1 raising turn); with the helper it reports 0. Dropped the two dead turn-state assignments from TestSigtermHandlerShutdownCoordination; the cases are kept, renamed, and the pair now covers a single and a repeated handler call. Changed files: scripts/agent/repl_input_loop.py, tests/agent/test_repl.py. Helper _race_with_shutdown added and used by both races; dead state and docstring mentions removed (AC-3 rg prints nothing). Targeted pytest (test_repl.py, test_repl_error_handling.py, test_repl_shutdown_machine.py) 125 passed; ruff clean; mypy 707 files clean; lint-imports 10 kept 0 broken; fast run_validation_gates.py Pass. |
| 2 | Add the helper, use it in both races, remove the dead state and docstring mentions | Completed | 20261223-140156 | 20261223-151103 | Run after the sessref001 Plan (same module) Added TestShutdownWaiterLeak (recording Event subclass counts unfinished wait(); detects the leak without naming the pre-fix closures). Fail-before evidence: with the pre-fix module the case reports 4 pending waits (3 reads + 1 raising turn); with the helper it reports 0. Dropped the two dead turn-state assignments from TestSigtermHandlerShutdownCoordination; the cases are kept, renamed, and the pair now covers a single and a repeated handler call. Changed files: scripts/agent/repl_input_loop.py, tests/agent/test_repl.py. Helper _race_with_shutdown added and used by both races; dead state and docstring mentions removed (AC-3 rg prints nothing). Targeted pytest (test_repl.py, test_repl_error_handling.py, test_repl_shutdown_machine.py) 125 passed; ruff clean; mypy 707 files clean; lint-imports 10 kept 0 broken; fast run_validation_gates.py Pass. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-140156 | 20261223-151103 | Added TestShutdownWaiterLeak (recording Event subclass counts unfinished wait(); detects the leak without naming the pre-fix closures). Fail-before evidence: with the pre-fix module the case reports 4 pending waits (3 reads + 1 raising turn); with the helper it reports 0. Dropped the two dead turn-state assignments from TestSigtermHandlerShutdownCoordination; the cases are kept, renamed, and the pair now covers a single and a repeated handler call. Changed files: scripts/agent/repl_input_loop.py, tests/agent/test_repl.py. Helper _race_with_shutdown added and used by both races; dead state and docstring mentions removed (AC-3 rg prints nothing). Targeted pytest (test_repl.py, test_repl_error_handling.py, test_repl_shutdown_machine.py) 125 passed; ruff clean; mypy 707 files clean; lint-imports 10 kept 0 broken; fast run_validation_gates.py Pass. |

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
- **Requirement ID**: REQ-001, REQ-002, REQ-003, REQ-004
- **Source issue**: issues/20261223-002435_replref001_shutdown-watcher-task-leak.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-014610_replref001_shutdown-watcher-task-leak.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-093841
- **Related target files**: `scripts/agent/repl_input_loop.py`, `tests/agent/test_repl.py`
