## Goal
Give the in-flight turn the graceful window before it is cancelled in the shutdown-first race branch of `ReplInputLoop._await_turn` (`REQ-001`: window before cancel), so the timeout report is reachable for a cooperative turn (`REQ-002`: reachable timeout report).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Verified in Step 3a on Python 3.13.5: with the current order a cooperative turn ends with `CancelledError` at once and no report; with the window-first order it runs the whole window and ends with `TimeoutError` (Plan Assumptions).
- A turn that swallows every cancellation is unbounded in both orders; this is a pre-existing limit, not changed here (Plan Assumptions).

## Design decisions
- Remove the pre-emptive `dispatch_task.cancel()` and let `asyncio.wait_for(dispatch_task, timeout=window)` be the only owner of the timeout cancellation.
- Keep both handlers: `CancelledError` passes, `TimeoutError` logs through `_log_graceful_shutdown_timeout(window)`; the return value `_TurnFlow.BREAK` is unchanged.

## Alternatives considered
N/A: the Issue and the Plan fix the approach (`asyncio.wait_for` owns the timeout cancellation); no file-level alternative applies.

## Implementation
### Target file
`scripts/agent/repl_input_loop.py`

### Procedure
- In the `if dispatch_task in pending:` block of `_await_turn`, delete the `dispatch_task.cancel()` line.
- Keep `window = self._graceful_window()` and the `wait_for` with its two `except` clauses as they are.
- Add one comment line stating that `wait_for` cancels the task itself when the window expires.

### Method
- Edit the block at `scripts/agent/repl_input_loop.py:363-371` only; the already-set path at `:374-385` is the reference shape and is not edited.

### Details
- Do not touch the first race outcome (`dispatch_task in done`) or `_turn_cancel_pending` handling.

### Companion test files
- `tests/agent/test_repl_shutdown_machine.py`
  - Procedure: add `test_cooperative_turn_is_given_the_window_before_cancel` (new): a turn that awaits `asyncio.sleep(30)`, a `ShutdownBudget(0.3)` armed with the shutdown event set mid-turn; assert elapsed is at least about 0.25 s and below 1.5 s, and that a `timed out after` warning is logged with a reported window in `(0.0, 0.3]`. Add `test_turn_finishing_inside_the_window_is_not_a_timeout` (new): a turn that finishes after about 0.1 s with a 1.0 s budget; assert no `timed out after` warning and that the loop ends.
  - Validation: `uv run pytest tests/agent/test_repl_shutdown_machine.py -q`; the first new test must fail on the pre-fix code (no warning is logged there) and `test_uncooperative_turn_is_bounded_by_the_budget` stays green.

## Compatibility considerations
N/A: no public symbol changes; the behavior change (a cooperative turn runs up to the window at shutdown instead of ending at once) is the intended fix recorded in the Plan Risks.

## Security considerations
N/A: no input, path, or trust boundary is touched.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_repl_shutdown_machine.py -q`
- `uv run ruff check` and the CI mypy form on the changed files, and the fast gates of `rules/toolchain.md`; diff-scoped coverage `--fail-under=90`.

## Completion criteria
- The shutdown-first race branch no longer cancels before the wait.
- A cooperative turn is reported with the timeout warning after about the window; a turn that finishes inside the window produces no warning.

## Out of Scope
- Signal delivery, the window length, cancellation-handler work, `_guarded_turn` exceptions, a hard bound for turns that swallow cancellation.
- The two documentation pages (`seq` 03 and 04).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Remove the pre-emptive cancel in the race branch of `_await_turn` | Superseded | — | — | Superseded: Withdrawn: the plan premise was wrong. Cancel-first is the documented, test-pinned design (agent_02:158, agent_07_05:47, test_repl.py TestMidTurnSignalIsBounded); a cooperative turn ending without a timeout warning is correct. Window-first broke 4 test_repl.py tests. |
| 2 | Add the two race-branch tests and confirm the first fails on the old code | Superseded | — | — | Superseded: Withdrawn: the plan premise was wrong. Cancel-first is the documented, test-pinned design (agent_02:158, agent_07_05:47, test_repl.py TestMidTurnSignalIsBounded); a cooperative turn ending without a timeout warning is correct. Window-first broke 4 test_repl.py tests. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Superseded | — | — | Superseded: Withdrawn: the plan premise was wrong. Cancel-first is the documented, test-pinned design (agent_02:158, agent_07_05:47, test_repl.py TestMidTurnSignalIsBounded); a cooperative turn ending without a timeout warning is correct. Window-first broke 4 test_repl.py tests. |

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
- **Requirement ID**: `REQ-001` (window before cancel), `REQ-002` (reachable timeout report), `REQ-003` (tests lock the order)
- **Source issue**: issues/20261221-010539_replrev002_graceful-window-cancel-first.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-095651_replrev002_graceful-window-cancel-first.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-101726
- **Related target files**: `scripts/agent/repl_input_loop.py`, `tests/agent/test_repl_shutdown_machine.py`
