# web_search keeps a text-prefix error classification for callers that no longer exist

## Priority
Low

## Summary
Remove the string-prefix fallback from `_classify_dispatch_error()` in the web search server.

## Background
Found by a `python-code-review` pass requested on 2026-12-24 (refactoring policy: remove unneeded and backward-compatibility-only code, merge files of 2 KB or less, keep documentation in step). Claims were checked against HEAD `323f8ae1e` with `rg` over `scripts/`, `tests/`, `docs/`, and `tools/`.

## Problem
The docstring says the prefix matching exists for backward compatibility with callers that give no `error_type`. Every error `DispatchResult` built by `scripts/mcp_servers/dispatch.py` and `scripts/mcp_servers/dedup_gate.py` sets `error_type`, so the fallback is reachable only from its own tests.

## Reason for Change
The owner asked for this refactoring pass; the code described above adds maintenance cost or misleads a reader.

## Implementation Intent
Classify by `error_type` alone; map a missing value to `dispatch_error`.

## Target Files or Areas
- `scripts/mcp_servers/web_search/web_search_server.py`
- `tests/mcp_servers/web_search/test_web_search_audit.py`

## Required Changes
- Remove the prefix matching and the `output` parameter.
- Update the tests that pin the fallback.

## Constraints
- Audit `error_code` values for real dispatch results must not change.

## Acceptance Criteria
- `rg -n 'startswith\("Unknown tool' scripts` finds nothing.
- Web search audit tests pass.
- `uv run ruff check scripts/`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, and `uv run lint-imports` pass.

## Testing Expectations
`tests/mcp_servers/web_search/`.

## Documentation Impact
Not required: no document describes the fallback.

## Out of Scope
- The audit emission structure, which `plans/20261224-144430_mcpsrv001_audit-skeleton-unification.md` changes.

## Dependencies
Shares `web_search_server.py` with `plans/20261224-144430_mcpsrv001_audit-skeleton-unification.md`; whichever runs second re-reads the file.

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Re-verify every unused claim with a repository-wide search, including `patch()` strings, before removing anything. Make the smallest change.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-191429
- **Related target files**: `scripts/mcp_servers/web_search/web_search_server.py`, `tests/mcp_servers/web_search/test_web_search_audit.py`
