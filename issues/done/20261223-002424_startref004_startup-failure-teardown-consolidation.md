# Consolidate MCP startup-failure teardown in the lifecycle manager

## Priority
Medium

## Summary
The confirm-or-retain teardown after a failed start is written three times, and `HealthChecker` performs two of them by calling private members of `HttpServerLifecycleManager`. Give the manager one method for it.

## Background
`HealthChecker.poll_until_ready` was extracted from the manager and receives the manager to call back into it.
Verification (2026-12-23, adversarial re-check): Corrected. The three sites and the private-member access are confirmed. The three are not identical: on a confirmed exit the two health-check sites raise, but _reterminate_recorded_failed_start returns so that start() launches a fresh process. A fourth terminate path, SubprocessLauncher.handle_getpgid_failure(), is different on purpose and is not part of this issue; note that it does not set failed_start, so start() would treat a retained unconfirmed process as reusable (not addressed by any filed issue found).

## Problem
`Explicit in code`: the shutdown-requested branch and the timeout branch of `poll_until_ready`, and `_reterminate_recorded_failed_start`, each terminate, then either clean up and raise or read the stderr tail and raise unconfirmed. `HealthChecker` calls `manager._raise_startup_failure`, `manager._raise_startup_failure_unconfirmed`, `manager._mark_health_checked`, and `manager._stderr_log_manager`.

## Reason for Change
A change to the teardown rule has to be made in several places, and the private calls make the module boundary nominal. One copy has already diverged (see the outcome issue).

## Implementation Intent
Move terminate-and-report into one manager method. Let the health checker report why polling ended and leave teardown to the manager, or give it a small public interface.

## Target Files or Areas
- scripts/agent/http_lifecycle.py
- scripts/agent/http_lifecycle_health_checker.py

## Required Changes
- Add one teardown method that takes the server key, process, and reason; it must allow the confirmed path to either raise or return.
- Use it from all three sites.
- Remove private-member access from `HealthChecker`, including `_mark_health_checked` and `_stderr_log_manager`.

## Constraints
Behavior must not change. Keep the no-masking rule: a terminator exception must not replace the startup error. The health checker must not import `http_lifecycle` at runtime. Keep the name `_health_poll_until_ready` (cited by ADR-004 and the startup document).

## Acceptance Criteria
- The teardown logic exists once.
- `http_lifecycle_health_checker.py` accesses no underscore-prefixed member of the manager.
- Startup-failure messages and retained-record behavior are unchanged.
- A confirmed re-termination still falls through to a fresh launch.

## Testing Expectations
Existing `test_http_lifecycle*.py` and `test_lifecycle.py` cases must pass; retarget patches that used the moved helper. `uv run pytest` on the affected test modules, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`.

## Documentation Impact
N/A: internal cleanup. Regenerate the generated API reference with `tools/generate_reference_table.py` if it lists a removed symbol.

## Out of Scope
Changing poll timings, readiness rules, or termination semantics.

## Dependencies
Depends on startref003 (filed in the same batch): fix the outcome handling first.

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Refactor only. Keep public behavior, keep the diff to the listed files and their tests, re-run the caller search before deleting a symbol, and stop and report if a production caller exists.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-002424
- **Related target files**: scripts/agent/http_lifecycle.py, scripts/agent/http_lifecycle_health_checker.py
