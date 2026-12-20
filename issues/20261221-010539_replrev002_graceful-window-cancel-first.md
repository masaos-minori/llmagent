# Fix the shutdown-race branch that cancels a turn before granting it the graceful window

## Priority
Medium

## Summary
In `ReplInputLoop._await_turn`, the branch where shutdown fires while a turn is in flight cancels the dispatch task first and only then waits with the graceful window, so the window never bounds the turn and the timeout-report branch cannot be reached. Invert the order so the turn is given the window before it is cancelled.

## Background
`scripts/agent/repl_input_loop.py` `_await_turn` races the dispatch task against the shutdown event. When the shutdown event completes first and the dispatch task is still pending, the code runs `dispatch_task.cancel()` and then `await asyncio.wait_for(dispatch_task, timeout=window)`. A probe of that exact call shape returns `CancelledError` with elapsed time 0.000: awaiting an already-cancelled task cannot time out, so the sibling `except TimeoutError: self._log_graceful_shutdown_timeout(window)` handler is dead in this branch. The other path (shutdown already set before the wait) does the reverse correctly via `asyncio.wait_for(dispatch_task, timeout=bounded)`. `_graceful_window` documents "How long a running turn may finish for once shutdown began".

## Problem
The graceful window is unimplemented on the branch that actually races shutdown: the turn is cancelled with no chance to finish, and the operator-facing "shutdown timeout" report this path exists to produce can never appear. A turn that could have completed within the window is destroyed instead.

## Reason for Change
The bounded-shutdown design recorded in `plans/done/20261124-095950_cliplc004_bounded-shutdown-machine.md` specifies a bounded finishing window; the cancel-first ordering silently removes that bound on the main race path, and the dead report branch hides the removal.

## Implementation Intent
In the shutdown-first race branch, await the dispatch task with `asyncio.wait_for(dispatch_task, timeout=window)` and report via `_log_graceful_shutdown_timeout` on `TimeoutError` (wait_for cancels the awaited task on timeout); treat `CancelledError` as the turn already finishing its cancellation. Keep `wait_for(dispatch_task, timeout=window)` as the single mechanism so the window is spent on the turn, not on an already-cancelled future.

## Target Files or Areas
- `scripts/agent/repl_input_loop.py` (`_await_turn` shutdown-first branch)
- `tests/agent/test_repl_shutdown_machine.py`

## Required Changes
- Remove the pre-emptive `dispatch_task.cancel()` from the race branch and let `asyncio.wait_for` own the timeout cancellation.
- Make the `TimeoutError` report reachable and assert in a test that a turn still running when shutdown fires gets the window, is cancelled at its end, and produces the timeout log line.
- Keep the already-cancelled case (turn cancellation requested by the input controller) reporting via the `CancelledError` path unchanged.

## Constraints
- The `_TurnFlow.BREAK` decision after the race is unchanged: shutdown-first always exits the loop.
- `ShutdownInterrupted` / `_turn_cancel_pending` semantics elsewhere in the file unchanged.
- The window value continues to come from the shared shutdown clock (`_graceful_window`), per `plans/done/20261124-095950_cliplc004_bounded-shutdown-machine.md`.

## Acceptance Criteria
- A test with a turn in flight at shutdown asserts: the turn ran for up to the window (not zero), and `_log_graceful_shutdown_timeout` was called when it did not finish.
- A turn that finishes inside the window after shutdown fires is not reported as a timeout.
- Existing shutdown-machine tests stay green.

## Testing Expectations
Targeted pytest on `tests/agent/test_repl_shutdown_machine.py` plus the new case; no full-suite run.

## Documentation Impact
If the operations or REPL documentation describes the graceful window as "the turn may finish within the window", confirm the wording matches the shipped behavior; no new documentation content.

## Out of Scope
Signal delivery to the loop, the duration of the window itself, and cancellation-handler work extending the window (`issues/done/20261118-141420_toolrun001_round-completion-cancellation-window.md`).

## Dependencies
- `plans/done/20261124-095950_cliplc004_bounded-shutdown-machine.md` (landed) — defines the bounded window this branch must actually honor.

## Unresolved Questions
- None for the mechanism. Whether any turn-cancellation timing test relies on the current cancel-first order must be re-checked when the test is updated (`Needs confirmation`: inspect `tests/agent/test_repl_shutdown_machine.py` before implementing).

## AI Implementation Instruction
Change only the shutdown-first race branch of `_await_turn` and the shutdown-machine tests. Do not change `_guarded_turn`'s exception taxonomy. If an existing test asserts the current zero-latency cancel, update the test to the windowed behavior rather than special-casing the old order.

## Traceability
- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-010539
- **Related target files**: `scripts/agent/repl_input_loop.py`, `tests/agent/test_repl_shutdown_machine.py`
