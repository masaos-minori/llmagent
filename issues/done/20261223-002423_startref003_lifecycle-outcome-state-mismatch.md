# Keep termination outcomes accurate after failed-start and restart

## Priority
Low

## Summary
Two paths lose the `SIGNAL_NOT_DELIVERED` outcome: re-termination of a failed start overwrites it, and a blocked restart always reports `EXIT_UNCONFIRMED`. Carry the real outcome through both.

## Background
`TerminationOutcome` distinguishes a signal that was never delivered from an unconfirmed exit, and `LifecycleState` has a state for each.
Verification (2026-12-23, adversarial re-check): Confirmed both paths in current source. Scope of the effect: in the re-termination path only the snapshot's termination_outcome is wrong (the router reports FAILED for that HttpStartupError); in the restart path record.last_outcome is already correct and only the router's transport state is wrong. /mcp status gives the same restart_recommended and operator_action_required for both unconfirmed states, so the difference is the label. Priority lowered from Medium for that reason.

## Problem
`Explicit in code`: `HttpServerLifecycleManager._reterminate_recorded_failed_start` stores the outcome in `record.last_outcome` and then calls `_raise_startup_failure_unconfirmed` without it, which sets `EXIT_UNCONFIRMED`. `restart()` assigns `record.state = EXIT_UNCONFIRMED` directly instead of using `ManagedProcessRecord.settle()`, and `_ServerLifecycleRouter._run_lifecycle_transition` maps every `RestartBlockedError` to `EXIT_UNCONFIRMED`.

## Reason for Change
Process snapshots and transport state tell the operator a signal was sent when none was.

## Implementation Intent
Pass the outcome into the unconfirmed-failure helper, use `settle()` in `restart()`, and let the blocked-restart error carry the outcome so the router selects the matching state.

## Target Files or Areas
- scripts/agent/http_lifecycle.py
- scripts/agent/http_lifecycle_errors.py
- scripts/agent/lifecycle_router.py
- tests/agent/test_lifecycle.py
- tests/agent/test_http_lifecycle.py

## Required Changes
- Pass the re-termination outcome to `_raise_startup_failure_unconfirmed`.
- Settle the record through `settle()` in `restart()`.
- Map a blocked restart to the state matching its outcome.

## Constraints
Records stay retained until exit is confirmed. Cooldown behavior is unchanged.

## Acceptance Criteria
- After a failed re-termination with `SIGNAL_NOT_DELIVERED`, the snapshot reports that outcome.
- A blocked restart with `SIGNAL_NOT_DELIVERED` yields that transport state from `get_transport_state()`, and `record.state` matches it.
- Existing `EXIT_UNCONFIRMED` cases are unchanged.

## Testing Expectations
Add one test per outcome for both paths. `uv run pytest` on the affected test modules, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`.

## Documentation Impact
Check the lifecycle notes in `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md`.

## Out of Scope
Consolidating the teardown code (separate issue).

## Dependencies
startref004 (teardown consolidation, filed in the same batch) depends on this issue.

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Fix the two outcome paths only; do not restructure the teardown here.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-002423
- **Related target files**: scripts/agent/http_lifecycle.py, scripts/agent/http_lifecycle_errors.py, scripts/agent/lifecycle_router.py
