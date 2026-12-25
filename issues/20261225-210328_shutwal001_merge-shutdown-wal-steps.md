# Share the authorize, wait and map sequence of the two shutdown WAL steps

## Priority
Medium

## Summary
`ResourceShutdownCoordinator._step_checkpoint` and `_step_backup` repeat the same sequence. Write it once.

## Background
Both steps authorize on the write gate, await a `WalCheckpointManager` worker under `window + _WORKER_REPORT_GRACE_S`, map `TimeoutError` and `Exception` to a `_StepResult`, then log each returned error and map the list with `wal_step_outcome`.

## Problem
The two methods differ only in the gate step name, the worker call, the words used in log messages, the reason-label prefix (`wal_checkpoint` / `wal_backup`), their skip conditions and where the first tuple element goes.

## Reason for Change
A change to the timeout or error mapping of shutdown WAL work has to be made twice, and a one-sided edit would not be noticed.

## Implementation Intent
Add one private helper that runs a WAL worker coroutine and returns its value together with the `_StepResult`. Keep each step's skip condition and state update in the step.

## Target Files or Areas
- `scripts/agent/resource_shutdown_coordinator.py`
- `tests/agent/test_resource_shutdown_coordinator.py`

## Required Changes
- Add the helper, parameterised by gate step name, display word and label prefix.
- Rewrite both steps to call it.
- `checkpoint_truncated` is set only when the checkpoint worker returned, as today.

## Constraints
- Same log messages, reason labels, detail strings and `ShutdownOutcome` values.
- The writer-unsettled skip of the checkpoint step and the authorization on the write gate stay.
- `asyncio.CancelledError` is not caught.

## Acceptance Criteria
- The `TimeoutError` / `Exception` / error-list mapping occurs once in the module.
- `tests/agent/test_resource_shutdown_coordinator.py` passes without edits to its expectations.

## Testing Expectations
`uv run pytest` on the affected test modules, then the full suite, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`.

## Documentation Impact
None: internal cleanup.

## Out of Scope
Step order, deadlines, `_WORKER_REPORT_GRACE_S`, and `WalCheckpointManager`.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Re-verify each cited fact with `rg` before editing. Keep the diff to the listed files and their tests. Behavior-preserving: stop and report if a production caller or an observable difference appears.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-210328
- **Related target files**: `scripts/agent/resource_shutdown_coordinator.py`, `tests/agent/test_resource_shutdown_coordinator.py`
