# Move StartupInterrupted to agent.shared.exceptions to remove the startup circular import

## Priority
Medium

## Summary
Relocate the `StartupInterrupted` exception class from `scripts/agent/startup.py` to `scripts/agent/shared/exceptions.py`, then replace the seven function-local lazy imports of `agent.startup` in `startup_mcp_starter.py` and `shared/retry_helper.py` with normal top-level imports. The `agent.startup` <-> `agent.startup_mcp_starter` import cycle disappears.

## Background
`StartupInterrupted` is defined at `scripts/agent/startup.py:30` (as `class StartupInterrupted(BaseException)`; the rebase onto `BaseException` was completed by `issues/done/20261021-220332_star002_make-startupinterrupted-distinguishable-from-ordinary-runtimeerror-in-broad-startup-handlers.md`). `startup.py:22` imports `McpServerStarter` from `agent.startup_mcp_starter` at module level, while `startup_mcp_starter.py` needs `StartupInterrupted` from `agent.startup`. `scripts/agent/shared/exceptions.py` currently holds only a placeholder docstring ("No public exceptions") listing canonical error homes for commands, services, memory, and tools.

## Problem
The cycle forces lower-level modules to import `agent.startup` from inside functions (Explicit in code):
- `startup_mcp_starter.py` lines 66, 70, 84, 148, 192: `from agent.startup import StartupInterrupted`.
- `shared/retry_helper.py` lines 53, 58: same import inside `retry_once_with_delay`.

`PLC0415` (import-outside-top-level) is intentionally excluded in `pyproject.toml`, so this pattern is invisible to lint. Every new raise site of `StartupInterrupted` in the startup path must repeat the lazy import, and readers cannot see the dependency direction. (Confidence: High.)

## Reason for Change
The exception is a startup-path shared vocabulary type, not a member of `StartupOrchestrator`. Housing it in a dedicated leaf module removes the cycle, lets the consumers import it at module level, and turns `agent.shared.exceptions` from a placeholder into its documented purpose.

## Implementation Intent
Move the class verbatim (name, `BaseException` base, docstring) into `agent.shared.exceptions`, update that module's docstring to declare it, and convert all lazy imports to top-level imports. Update every `from agent.startup import StartupInterrupted` (or `agent.startup.StartupInterrupted` attribute use) in tests to the new location.

## Target Files or Areas
- `scripts/agent/startup.py` (class definition; its own uses of `StartupInterrupted`)
- `scripts/agent/shared/exceptions.py` (new home)
- `scripts/agent/startup_mcp_starter.py` (five lazy imports become one top-level import)
- `scripts/agent/shared/retry_helper.py` (two lazy imports become one top-level import)
- `tests/agent/test_startup_rollback.py`, `tests/agent/test_startup_component_init.py`, `tests/agent/test_repl.py`, `tests/agent/test_startup_mcp_lifecycle.py`, `tests/agent/test_retry_helper.py`, `tests/agent/test_startup_mcp_starter.py` (import sites)

## Required Changes
- Define `StartupInterrupted` in `agent.shared.exceptions` with the same `BaseException` base and message semantics.
- Delete the class from `startup.py`; import it there from `agent.shared.exceptions`.
- Replace the lazy imports in `startup_mcp_starter.py` and `shared/retry_helper.py` with module-level imports from `agent.shared.exceptions`.
- Update the test import sites listed above.
- Update the `agent.shared.exceptions` docstring: replace the "No public exceptions" line with the startup control-flow exception entry.

## Constraints
- No behavior change: same class name, same `BaseException` hierarchy (star002 decision), same message format used in logs.
- Import direction must stay acyclic: `agent.shared.exceptions` imports nothing from `agent` runtime modules.
- Python 3.13; `uv run ruff check`, `uv run mypy --no-namespace-packages`, and the import-linter contracts must pass.

## Acceptance Criteria
- `agent.startup` no longer defines `StartupInterrupted`; `agent.shared.exceptions` does.
- No `from agent.startup import` occurrence remains in `startup_mcp_starter.py` or `shared/retry_helper.py`.
- All existing startup/shutdown tests pass, including the `except StartupInterrupted` branch in `AgentREPL.run()`.

## Testing Expectations
- No new test behavior required; existing `tests/agent/test_startup_rollback.py`, `test_startup_mcp_lifecycle.py`, `test_startup_mcp_starter.py`, `test_retry_helper.py`, `test_repl.py` pass after the import updates.
- `uv run ruff check` and `uv run mypy --no-namespace-packages` on the edited files.
- Regression test (optional): assert `agent.startup_mcp_starter` imports cleanly without importing `agent.startup` (cycle guard).

## Documentation Impact
`docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` describes `StartupInterrupted` behavior without a module path; no change expected. Regenerate `docs/23_agent/agent_13_reference-api-generated.md` per the docs gate so the class shows under its new module.

## Out of Scope
- Changing the exception hierarchy, message format, or raise sites.
- The duplicated guards and health-probe code in `startup_mcp_starter.py` (separate issue).
- Moving any other exception class into `agent.shared.exceptions`.

## Dependencies
- Depends on (already completed): `issues/done/20261021-220332_star002_make-startupinterrupted-distinguishable-from-ordinary-runtimeerror-in-broad-startup-handlers.md` fixed the base class this issue moves unchanged.
- Recommended order: file before `issues/20261214-092809_startuprev003_dedup-mcpserverstarter-internals.md` (both edit `startup_mcp_starter.py`).

## Unresolved Questions
- None for the move itself. Whether a cycle-guard test (import `agent.startup_mcp_starter` standalone) is worth adding is a judgment call for the implementing plan.

## AI Implementation Instruction
Move the class verbatim; do not touch exception semantics or messages. Keep `startup.py`'s local uses working via a top-level import from `agent.shared.exceptions`. Do not convert any other lazy import in these files unless it imports `agent.startup`.

## Traceability
- **Workflow phase**: `python-code-review` review of the `scripts/agent` startup path, filed via `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-092807
- **Related target files**: `scripts/agent/startup.py`, `scripts/agent/shared/exceptions.py`, `scripts/agent/startup_mcp_starter.py`, `scripts/agent/shared/retry_helper.py`, `tests/agent/test_startup_rollback.py`, `tests/agent/test_startup_component_init.py`, `tests/agent/test_repl.py`, `tests/agent/test_startup_mcp_lifecycle.py`, `tests/agent/test_retry_helper.py`, `tests/agent/test_startup_mcp_starter.py`
