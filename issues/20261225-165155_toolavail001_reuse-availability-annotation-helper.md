# Use `with_availability()` for every MCP `/v1/tools` annotation

## Priority
Low

## Summary
Replace the hand-written `enabled`/`disabled_reason` dictionary builds in six `list_tools` handlers with the existing `server.with_availability()` helper.

## Background
`server.with_availability()` was added to share this step. `rg -n with_availability scripts` shows it is used by the git and three file servers only.

## Problem
`shell`, `cicd`, `web_search`, `rag_pipeline`, `mdq` and `github` servers build `{**t, "enabled": ..., "disabled_reason": ...}` themselves, several through a one-element-list comprehension trick (`for enabled, reason in [...]`) that is hard to read.

## Reason for Change
One wire-shape rule has seven implementations.

## Implementation Intent
Call the helper from each handler with that server's existing availability function. Keep each availability rule where it is.

## Target Files or Areas
- `scripts/mcp_servers/shell/shell_server.py`
- `scripts/mcp_servers/cicd/cicd_server.py`
- `scripts/mcp_servers/web_search/web_search_server.py`
- `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`
- `scripts/mcp_servers/mdq/mdq_server.py`
- `scripts/mcp_servers/github/github_server.py`

## Required Changes
- Use `with_availability()` in the six handlers.
- Remove the manual dictionary builds.

## Constraints
The `/v1/tools` body, including `include_disabled` filtering and field values, must be unchanged.

## Acceptance Criteria
- `rg -n '"disabled_reason":' scripts/mcp_servers` matches only `server.py`.
- `tests/mcp_servers/test_tools_endpoint_annotation.py` and the per-server endpoint tests pass without edits.
- `uv run ruff check scripts/`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, and `uv run lint-imports` pass.

## Testing Expectations
`tests/mcp_servers/`.

## Documentation Impact
Not required: the response is unchanged.

## Out of Scope
Availability rules, `build_tools_response()`, and `call_tool` handlers.

## Dependencies
Edits the same server modules as `plans/done/20261224-144430_mcpsrv001_audit-skeleton-unification.md` (unimplemented, different functions) and the `shellavail001` issue; do `shellavail001` first.

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Touch only the `list_tools` functions and their imports.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-165155
- **Related target files**: `scripts/mcp_servers/shell/shell_server.py`, `scripts/mcp_servers/cicd/cicd_server.py`, `scripts/mcp_servers/web_search/web_search_server.py`, `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`, `scripts/mcp_servers/mdq/mdq_server.py`, `scripts/mcp_servers/github/github_server.py`
