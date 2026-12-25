# Remove the pass-through _SubprocessLifecycleManager layer

## Priority
Medium

## Summary
Let `_ServerLifecycleRouter` hold `HttpServerLifecycleManager` directly and delete the intermediate class.

## Background
`agent/lifecycle_router.py` has three layers: the router, `_SubprocessLifecycleManager`, and `HttpServerLifecycleManager`. Only the router implements `LifecycleManagerProtocol`.

## Problem
`Explicit in code`: every method of `_SubprocessLifecycleManager` forwards to `HttpServerLifecycleManager`. The only added logic is a `server_configs` lookup in `restart` (the router already holds and checks the same mapping) and a record lookup after `start` in `start_http_subprocess`.

## Reason for Change
The layer adds indirection to every start and restart path and makes tests reach through `router._subprocess_mgr._http_mgr`.

## Implementation Intent
Move the two small pieces of logic into the router, call the HTTP manager directly, and update the tests' patch points.

## Target Files or Areas
- `scripts/agent/lifecycle_router.py`
- `scripts/agent/lifecycle_protocol.py`
- `scripts/agent/factory.py`
- `tests/agent/test_agent_factory.py`
- `tests/agent/test_lifecycle.py`
- `tests/agent/test_startup_mcp_starter.py`

## Required Changes
- Replace `_subprocess_mgr` with an `HttpServerLifecycleManager` attribute built with the injected `process_terminator`.
- Keep the returned `Popen` behavior of `start_http_subprocess` in the router.
- Remove the class and its mentions in the docstrings of the three modules.
- Update test patch points.

## Constraints
- Cooldown, shutdown suppression, state transitions, and exception types must not change.
- The public methods of the router must not change.

## Acceptance Criteria
- `rg -n '_SubprocessLifecycleManager|_subprocess_mgr' scripts tests docs` returns nothing.
- The lifecycle, factory, and MCP starter tests pass with the same assertions on behavior.

## Testing Expectations
`uv run ruff check scripts/ tests/`, `uv run ruff format --check scripts/ tests/`, `uv run mypy scripts/`, `PYTHONPATH=scripts uv run lint-imports`, and `uv run pytest tests/agent`.

## Documentation Impact
Update any document that names the removed class; Regenerate the generated reference tables; `uv run python tools/generate_reference_table.py --check` and `uv run python tools/run_validation_gates.py` must pass.

## Out of Scope
- Changes to `HttpServerLifecycleManager`.
- Changes to cooldown logic.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Refactor only. Change patch targets in tests, not their expectations.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-164424
- **Related target files**: scripts/agent/lifecycle_router.py, scripts/agent/lifecycle_protocol.py, scripts/agent/factory.py, tests/agent/test_agent_factory.py, tests/agent/test_lifecycle.py, tests/agent/test_startup_mcp_starter.py
