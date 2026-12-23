# Remove unreachable service guards from McpServerStarter

## Priority
Low

## Summary
`McpServerStarter._require_mcp_services` checks for `None` services that cannot be `None`, and `start_servers` returns a list no production caller reads.

## Background
`issues/done/20261021-220228_star001_clarify-mcp-subprocess-termination-ownership-and-remove-unused-spawned-subprocess-list-return.md` made the lifecycle manager the termination owner.
Verification (2026-12-23, adversarial re-check): Corrected. The guard is unreachable (AppServices.__init__ rejects None for both services) and StartupOrchestrator (scripts/agent/startup.py) ignores the returned list. Correction: far more than one test reads the return value or the list - several cases in test_startup_mcp_lifecycle.py (retry, shutdown-event and failed-start cases) and one in test_startup_mcp_starter.py. test_startup_rollback.py only mocks a return value and does not require a change.

## Problem
`Explicit in code`: `AppServices.__init__` raises when `tools` or `lifecycle` is `None`, so both branches of `_require_mcp_services` are reachable only with a mock. `StartupOrchestrator.run` ignores the return of `start_servers`, and `_spawned_subprocesses` serves only that return.

## Reason for Change
The guard and the list suggest that services can be partially built and that the caller owns processes.

## Implementation Intent
Delete the guard and its two tests. Remove the return value and list, changing every test that reads them to assert on the lifecycle manager calls or state.

## Target Files or Areas
- scripts/agent/startup_mcp_starter.py
- tests/agent/test_startup_mcp_lifecycle.py
- tests/agent/test_startup_mcp_starter.py
- tests/agent/test_startup_rollback.py

## Required Changes
- Remove `_require_mcp_services`.
- Make `start_servers` return `None` and drop `_spawned_subprocesses`.
- Update the affected tests.

## Constraints
Start order, stagger, retry, and interruption behavior are unchanged.

## Acceptance Criteria
- No unreachable service check remains.
- Starter and rollback tests pass.

## Testing Expectations
`uv run pytest` on the affected test modules, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`.

## Documentation Impact
N/A: internal cleanup. Regenerate the generated API reference with `tools/generate_reference_table.py` if it lists a removed symbol.

## Out of Scope
Changing health verification.

## Dependencies
N/A: none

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
- **Generated at**: 20261223-002429
- **Related target files**: scripts/agent/startup_mcp_starter.py, tests/agent/test_startup_mcp_lifecycle.py, tests/agent/test_startup_mcp_starter.py, tests/agent/test_startup_rollback.py
