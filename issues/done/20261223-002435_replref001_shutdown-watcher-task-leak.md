# Cancel shutdown-wait tasks in the REPL input loop

## Priority
Low

## Summary
`ReplInputLoop` leaves a shutdown-watcher task pending after every completed read, and after a failed turn. Race against the shutdown event through one helper that always cancels its waiter.

## Background
Startup (`StartupOrchestrator._run_stage`), input reading, and turn waiting each implement the same race separately.
Verification (2026-12-23, adversarial re-check): Confirmed and reproduced: with a stub controller, five completed reads leave five pending tasks and one raising turn adds a sixth. StartupOrchestrator._run_stage already cancels its waiter on every path, so it does not leak. Corrections: tests that set _turn_active set it on an AgentREPL object, not on ReplInputLoop, so they have no effect on the loop; cancellation of _read_input itself also leaves both tasks running. Priority lowered from Medium: each leaked task is a small idle waiter that completes at shutdown.

## Problem
`Explicit in code` and reproduced: `_read_input` cancels `shutdown_coro` only on the exception path, so five completed reads with a stub controller leave five pending tasks. In `_await_turn`, `dispatch_task.result()` raises before `shutdown_task.cancel()`, so a turn that raises leaks its waiter too. `_turn_active` is written and never read by production code.

## Reason for Change
Pending tasks and event waiters accumulate for the whole session, one per input line.

## Implementation Intent
Add one private helper that awaits a task against the event and cancels the waiter in `finally`; use it in both places. Remove the `shutdown_done` flag and closure, and `_turn_active`.

## Target Files or Areas
- scripts/agent/repl_input_loop.py
- tests/agent/test_repl.py

## Required Changes
- Cancel the waiter on every path, including cancellation of the awaiting method.
- Replace the two hand-written races with the helper.
- Remove `_turn_active` and update tests that set it.

## Constraints
Keep the graceful window, budget, Ctrl-C cancellation, and break or continue flow unchanged.

## Acceptance Criteria
- After several reads and a failing turn, no shutdown-wait task remains pending.
- Existing REPL shutdown tests pass.

## Testing Expectations
Add a regression test counting pending tasks after reads and after a raising turn. `uv run pytest` on the affected test modules, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`.

## Documentation Impact
N/A: internal behavior.

## Out of Scope
Signal handler and input controller changes.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Write the failing test first. Do not move `_run_stage` in `startup.py` unless the helper fits it without behavior change.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-002435
- **Related target files**: scripts/agent/repl_input_loop.py, tests/agent/test_repl.py
