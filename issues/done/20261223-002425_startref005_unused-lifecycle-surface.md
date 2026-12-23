# Remove unused lifecycle router and protocol surface

## Priority
Low

## Summary
Several lifecycle members have no production caller. Remove them and fix the stale protocol docstring.

## Background
Verification (2026-12-23, adversarial re-check): Corrected. The listed members have no production caller (searched scripts/, tools/, deploy/, init.d/, config/, docs/, including string references). Corrections: many tests besides test_agent_factory.py use them, including every positional _ServerLifecycleRouter(configs, executor) construction in test_lifecycle.py; the original name-search criterion for `tool_executor` could never pass (factory._build_tool_executor and shared.tool_executor keep that text). list_processes() tests also serve as the visibility check for retained records.

## Problem
`Explicit in code`, by `rg` over `scripts/`, `tests/`, `tools/`: `shutdown_idle` (no-op on the protocol, router, and subprocess manager), `get_subprocess_server_configs`, `list_processes`, and `HttpServerLifecycleManager.remove_process_entry` are called only by tests or by each other. The `tool_executor` argument of `_ServerLifecycleRouter` and `_SubprocessLifecycleManager` is never used. The module docstring of `lifecycle_protocol.py` names an `HttpLifecycleProtocol` that does not exist.

## Reason for Change
Dead members widen the protocol every implementation and mock must satisfy, and the docstrings describe a stdio mode and a second protocol that are not there.

## Implementation Intent
Delete the members, the unused constructor parameter, and the tests that only exercise them. Keep the two-class router and collaborator split.

## Target Files or Areas
- scripts/agent/lifecycle_router.py
- scripts/agent/lifecycle_protocol.py
- scripts/agent/http_lifecycle.py
- scripts/agent/factory.py
- docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md
- tests/agent/test_agent_factory.py
- tests/agent/test_lifecycle.py
- tests/agent/test_http_lifecycle_integration.py
- tests/agent/test_http_lifecycle_shutdown_coordinator.py

## Required Changes
- Remove the listed members and the `tool_executor` parameter (and the `ToolExecutor` import it leaves unused).
- Retarget tests that used `list_processes()` to check retained records to `get_process_info()`.
- Update the router class docstring that names `list_processes()`.
- Correct the `lifecycle_protocol.py` docstring.
- Remove `shutdown_idle` from the shutdown-guard sentence in the MCP lifecycle document.

## Constraints
Behavior must not change.

## Acceptance Criteria
- `rg -w "shutdown_idle|get_subprocess_server_configs|list_processes|remove_process_entry|HttpLifecycleProtocol" scripts tests docs` finds nothing after regenerating generated files.
- Neither router class takes a `tool_executor` argument.
- All lifecycle tests pass.

## Testing Expectations
`uv run pytest` on the affected test modules, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`.

## Documentation Impact
Required: the lifecycle document sentence that names `shutdown_idle`.

## Out of Scope
Merging `_SubprocessLifecycleManager` into the router (it was narrowed deliberately by an earlier issue).

## Dependencies
startref003 and startref008 also edit lifecycle_router.py; do them first to avoid conflicts.

## Unresolved Questions
`list_processes` may be wanted for a future status surface: `Needs confirmation`.

## AI Implementation Instruction
Refactor only. Keep public behavior, keep the diff to the listed files and their tests, re-run the caller search before deleting a symbol, and stop and report if a production caller exists.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-002425
- **Related target files**: scripts/agent/lifecycle_router.py, scripts/agent/lifecycle_protocol.py, scripts/agent/http_lifecycle.py, scripts/agent/factory.py, docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md, tests/agent/test_agent_factory.py
