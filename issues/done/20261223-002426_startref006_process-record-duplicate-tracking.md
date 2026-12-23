# Remove duplicate stderr handle tracking and unused record members

## Priority
Low

## Summary
The stderr log handle is tracked both in `ManagedProcessRecord.stderr_log` and in the manager's `_stderr_files` dict. Keep one owner and drop unused record members.

## Background
`http_lifecycle_process_record.py` states that the record replaced the parallel tracking dicts.
Verification (2026-12-23, adversarial re-check): Corrected. record.stderr_log is written but never read, and ManagedProcessRecord.confirmed has no reader (outcome.confirmed is a different member). Correction: documentation is affected, not N/A - agent_02_runtime-architecture.md says the record holds the stderr log and its internal path (the path is in fact held by StderrLogManager), and mcp_03_04 lists the stderr-log handle as a record member. Tests construct the record with stderr_log and read _stderr_files directly.

## Problem
`Explicit in code`: `HttpServerLifecycleManager` and `SubprocessLauncher` share `_stderr_files`, and the launcher also stores the same handle in `record.stderr_log`, which no production code reads. The `ManagedProcessRecord.confirmed` property has no reader by `rg`.

## Reason for Change
Two owners for one file handle make close and leak reasoning harder, and the record docstring overstates what it owns.

## Implementation Intent
Choose one owner. The handle exists before the record does, so either keep the dict as owner and drop the record field, or have the launcher own the pre-record window locally and make the record the owner afterwards.

## Target Files or Areas
- scripts/agent/http_lifecycle_process_record.py
- scripts/agent/http_lifecycle.py
- scripts/agent/http_lifecycle_subprocess_launcher.py
- tests/agent/test_lifecycle.py, test_http_lifecycle.py, test_http_lifecycle_integration.py, test_http_lifecycle_shutdown_coordinator.py, test_startup_mcp_starter.py
- docs/23_agent/agent_02_runtime-architecture.md
- docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md

## Required Changes
- Keep a single owner for the stderr handle.
- Remove `confirmed` if still unread.
- Update the record docstring.

## Constraints
Behavior must not change. No handle may leak on any spawn-failure path.

## Acceptance Criteria
- One structure owns the handle.
- Every spawn-failure path still closes it.
- Lifecycle tests pass after fixture updates.

## Testing Expectations
Keep or add handle-closure assertions for each failure path. `uv run pytest` on the affected test modules, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`.

## Documentation Impact
Required: the two ownership descriptions of the process record (agent_02 and mcp_03_04). Regenerate the generated API reference if it lists a removed symbol.

## Out of Scope
Stderr rotation (separate issue).

## Dependencies
startref002 (rotation, same batch) touches the same manager and launcher; do startref002 first.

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
- **Generated at**: 20261223-002426
- **Related target files**: scripts/agent/http_lifecycle_process_record.py, scripts/agent/http_lifecycle.py, scripts/agent/http_lifecycle_subprocess_launcher.py
