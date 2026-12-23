# Trim unused members of the tool transport invoker

## Priority
Low

## Summary
The shared tool invoker exposes members that no production code calls.

## Background
N/A: covered by Summary
Verification (2026-12-23, adversarial re-check): Corrected; the scope shrinks.
- invoke() has no production caller, but it is documented as a component surface: ADR-007 (Implementation Notes and Implementation References) and docs/22_mcp/mcp_03_01_dispatch-and-routing.md describe it as the general-purpose entry, and ADR-007's INV-07 test evidence (tests/shared/test_tool_transport_invoker.py) drives it at about 50 call sites. Removing it is not justified.
- get_error_counters() needs no decision: ToolExecutor inherits it from ToolTransportInvoker, so deleting the forwarding override keeps the method documented in mcp_06_06.
- The isinstance check in set_session_id() is redundant for production (_transports is typed dict[str, HttpTransport] and only HttpTransport is constructed). Tests inject mocks into _transports, none of which also call set_session_id().

## Problem
- Explicit in code (rg over scripts/): ToolTransportInvoker.invoke() has no production caller; ToolExecutor calls _run_precall_gates() directly.
- Explicit in code: ToolExecutor.get_error_counters() only returns super().get_error_counters(), and no production code calls either.
- Explicit in code: set_session_id() checks isinstance(transport, HttpTransport) on a dict that holds only HttpTransport.

## Reason for Change
A second public entry point and a redundant override widen the surface tests and mocks follow.

## Implementation Intent
Delete the forwarding override and the redundant check. Keep invoke() and get_error_counters().

## Target Files or Areas
- scripts/shared/tool_executor.py
- scripts/shared/tool_transport_invoker.py

## Required Changes
- Remove ToolExecutor.get_error_counters().
- Remove the isinstance check in set_session_id().
- Regenerate reference tables if the generator lists the removed override.

## Constraints
Counter updates, health recording and gate order must not change.

## Acceptance Criteria
- ToolExecutor defines no method that only forwards to super().
- ToolExecutor.get_error_counters() is still callable through inheritance.

## Testing Expectations
uv run pytest on the affected test modules, uv run ruff check, uv run mypy --no-namespace-packages scripts/ tests/eventbus tools, PYTHONPATH=scripts uv run lint-imports, and uv run python tools/run_validation_gates.py.

## Documentation Impact
N/A: documented methods keep their names and behavior.

## Out of Scope
Retry and health behavior.

## Dependencies
N/A: none

## Unresolved Questions
Resolved (recommended option, proceed): keep invoke() (recorded in ADR-007 and mcp_03_01) and keep get_error_counters() as the inherited inspection method.

## AI Implementation Instruction
Do not remove invoke() or get_error_counters().

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-003819
- **Related target files**: scripts/shared/tool_executor.py, scripts/shared/tool_transport_invoker.py
