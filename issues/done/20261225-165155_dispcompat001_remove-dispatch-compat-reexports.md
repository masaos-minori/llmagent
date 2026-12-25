# Remove test-only re-exports and aliases from the MCP dispatcher

## Priority
Low

## Summary
Drop the names `dispatch.py` keeps only so tests can import them from their old location.

## Background
The dedup gate was split from `dispatch.py` into `dedup_gate.py`, and the dispatcher re-exports the moved names.

## Problem
`dispatch.py` imports `_IDEMPOTENCY_CACHE_MAX_ENTRIES` and `_IDEMPOTENCY_CACHE_TTL_SECONDS` without using them, and defines `_write_tools = ALL_SIDE_EFFECTING_TOOLS`, an alias with one internal use. `rg -n "_IDEMPOTENCY_CACHE|_write_tools" scripts tests` shows the only outside importers are `tests/mcp_servers/test_mcp_dispatch.py` and `tests/shared/test_http_transport.py`.

## Reason for Change
Backward-compatibility remnants obscure which module owns the dedup constants and the side-effect set.

## Implementation Intent
Tests import the constants from `dedup_gate` and the side-effect set from `shared.tool_constants`; `_is_side_effecting()` reads the set directly. Keep the test seams the dispatcher itself uses (`_duplicate_cache`, `_idem_now`).

## Target Files or Areas
- `scripts/mcp_servers/dispatch.py`
- `tests/mcp_servers/test_mcp_dispatch.py`
- `tests/shared/test_http_transport.py`

## Required Changes
- Remove the two constant re-exports and `_write_tools`.
- Re-point the two test modules.
- Adjust the comment that describes the re-exports.

## Constraints
Side-effect membership, the fail-closed audit and idempotency gates, and dedup behavior must not change.

## Acceptance Criteria
- `rg -n "_write_tools" scripts` finds nothing, and `dispatch.py` no longer imports `_IDEMPOTENCY_CACHE_*`.
- The transport/dispatcher side-effect set equality stays tested against `ALL_SIDE_EFFECTING_TOOLS`.
- `uv run pytest tests/mcp_servers/test_mcp_dispatch.py tests/shared/test_http_transport.py` passes.
- `uv run ruff check scripts/`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, and `uv run lint-imports` pass.

## Testing Expectations
The two named test modules.

## Documentation Impact
Not required: no document names these symbols.

## Out of Scope
`dispatch_tool()` structure and `DispatchResult` exports.

## Dependencies
N/A: none. Verified: the mcpsrv006 plan (`dispatch_tool()` body helpers, still unimplemented) shares `dispatch.py` and `test_mcp_dispatch.py` but none of the lines or symbols changed here (import block, `_write_tools`, `_is_side_effecting`), so there is no ordering dependency.

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Do not remove `_duplicate_cache`, `_idem_now` or `_idem_store`.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-165155
- **Related target files**: `scripts/mcp_servers/dispatch.py`, `tests/mcp_servers/test_mcp_dispatch.py`, `tests/shared/test_http_transport.py`
