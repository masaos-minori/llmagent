# Share one predicate for HTTP subprocess MCP servers

## Priority
Low

## Summary
`startup_mcp_starter.py` and `lifecycle_router.py` each define the same HTTP-subprocess predicate. Define it once.

## Background
`plans/done/20261214-174533_startuprev003_dedup-mcpserverstarter-internals.md` introduced the starter copy.
Verification (2026-12-23, adversarial re-check): Confirmed. TransportType has the single member HTTP (scripts/shared/mcp_config.py), so using the shared predicate in restart() does not change behavior for a real config. No test or document references either helper by name.

## Problem
`Explicit in code`: `_is_subprocess_http` and `_is_http_subprocess_server` test the same two conditions. `_ServerLifecycleRouter.restart` additionally tests only `startup_mode`.

## Reason for Change
Startup spawn selection and lifecycle routing must agree on which servers they own.

## Implementation Intent
Keep one function in the lifecycle module that both import, or make it a property of the server config if that suits `shared/mcp_config.py`.

## Target Files or Areas
- scripts/agent/lifecycle_router.py
- scripts/agent/startup_mcp_starter.py

## Required Changes
- Define the predicate once and use it at every site.
- Decide whether `restart` should use it too, and keep its current warning.

## Constraints
Behavior must not change.

## Acceptance Criteria
- One definition exists.
- Starter and router tests pass.

## Testing Expectations
`uv run pytest` on the affected test modules, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`.

## Documentation Impact
N/A: internal cleanup. Regenerate the generated API reference with `tools/generate_reference_table.py` if it lists a removed symbol.

## Out of Scope
Changing startup modes or transports.

## Dependencies
startref003 and startref005 also edit lifecycle_router.py.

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
- **Generated at**: 20261223-002428
- **Related target files**: scripts/agent/lifecycle_router.py, scripts/agent/startup_mcp_starter.py
