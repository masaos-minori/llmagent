# Remove unused members and parameters of the HTTP lifecycle collaborators

## Priority
Low

## Summary
Remove one unused wait method, two test-only or unused parameters, one ignored return value and one test-only method from the `http_lifecycle_*` modules.

## Background
`issues/done/20261223-002425_startref005_unused-lifecycle-surface.md` removed unused router and protocol members. It did not cover these collaborator members.

## Problem
Checked with `rg` over `scripts/`, `tests/`, `tools/`, `docs/`:
- `ProcessTerminator.wait_exited` is called only by `tests/agent/test_http_lifecycle_process_terminator.py`; termination uses `_wait_for_group_exit`, a second copy of the same poll loop.
- `ShutdownCoordinator.shutdown_all` has `terminator` and `fields` parameters that no caller passes.
- `SubprocessLauncher.create_and_validate_proc` returns the stderr handle, and `HttpServerLifecycleManager.start` ignores it (the launcher already stores it in its `stderr_files` map).
- `StderrLogManager.open_log` takes a `cfg: object` argument it never reads, although its docstring states required attributes.
- `StderrLogManager.clear` is called only by tests.

## Reason for Change
The duplicate poll loop has to be kept in step with the one that actually runs on shutdown, and its tests suggest coverage of behavior production does not use.

## Implementation Intent
Delete the members and parameters. Move the liveness, deadline and interrupt cases of `wait_exited` onto `terminate_with_timeout` where no equivalent case exists.

## Target Files or Areas
- `scripts/agent/http_lifecycle_process_terminator.py`
- `scripts/agent/http_lifecycle_shutdown_coordinator.py`
- `scripts/agent/http_lifecycle_subprocess_launcher.py`
- `scripts/agent/http_lifecycle_stderr_log_manager.py`
- `scripts/agent/http_lifecycle.py`
- `tests/agent/test_http_lifecycle_process_terminator.py`
- `tests/agent/test_http_lifecycle_stderr_log_manager.py`
- `tests/agent/test_http_lifecycle_integration.py`
- `tests/agent/test_startup_mcp_lifecycle.py`
- `tests/agent/test_lifecycle.py`

## Required Changes
- Remove `wait_exited` and correct the comment on the poll-interval constant that names it.
- Remove `terminator` and `fields` from `shutdown_all`; use `manager.process_terminator`.
- Return only the process from `create_and_validate_proc`.
- Remove `cfg` from `open_log` and fix its docstring.
- Remove `StderrLogManager.clear`.
- Update mocks and tests accordingly, keeping their termination assertions.

## Constraints
- SIGTERM/SIGKILL sequence, outcomes, deadline clamping and interrupt handling do not change.
- Server-key validation and the 0o700 / 0o600 log permissions do not change.

## Acceptance Criteria
- `rg -w wait_exited scripts tests` finds nothing.
- Every behavior that only a `wait_exited` test covered is asserted through `terminate_with_timeout`.
- All HTTP lifecycle tests pass.

## Testing Expectations
`uv run pytest` on the affected test modules, then the full suite, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`.

## Documentation Impact
Regenerate the generated API reference if it lists a changed signature.

## Out of Scope
The record registry, the SIGINT guard, and startup failure handling.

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
- **Related target files**: `scripts/agent/http_lifecycle_process_terminator.py`, `scripts/agent/http_lifecycle_shutdown_coordinator.py`, `scripts/agent/http_lifecycle_subprocess_launcher.py`, `scripts/agent/http_lifecycle_stderr_log_manager.py`, `scripts/agent/http_lifecycle.py`, `tests/agent/test_http_lifecycle_process_terminator.py`, `tests/agent/test_http_lifecycle_stderr_log_manager.py`, `tests/agent/test_http_lifecycle_integration.py`, `tests/agent/test_startup_mcp_lifecycle.py`, `tests/agent/test_lifecycle.py`
