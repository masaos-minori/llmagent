# MCPServer.dispatch and its ten overrides have no production caller

## Priority
Low

## Summary
Remove the `dispatch()` method from `MCPServer` and from every server subclass.

## Background
Found by a `python-code-review` pass requested on 2026-12-24 (refactoring policy: remove unneeded and backward-compatibility-only code, merge files of 2 KB or less, keep documentation in step). Claims were checked against HEAD `323f8ae1e` with `rg` over `scripts/`, `tests/`, `docs/`, and `tools/`.

## Problem
No code under `scripts/` calls `.dispatch()` on a server instance (`rg -n '\.dispatch\(' scripts` finds only the agent command registry). The HTTP handlers call module-level dispatch helpers. The base method and each override are exercised only by tests, and `skills/mcp-server-add` and three MCP documents still tell an author to override it.

## Reason for Change
The owner asked for this refactoring pass; the code described above adds maintenance cost or misleads a reader.

## Implementation Intent
Delete the base method and the overrides; point endpoint tests at the module-level helpers; update the authoring guidance.

## Target Files or Areas
- `scripts/mcp_servers/server.py`
- `scripts/mcp_servers/file/read_server.py`
- `scripts/mcp_servers/file/write_server.py`
- `scripts/mcp_servers/file/delete_server.py`
- `scripts/mcp_servers/github/github_server.py`
- `scripts/mcp_servers/cicd/cicd_server.py`
- `scripts/mcp_servers/shell/shell_server.py`
- `scripts/mcp_servers/mdq/mdq_server.py`
- `scripts/mcp_servers/git/git_server.py`
- `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`
- `scripts/mcp_servers/web_search/web_search_server.py`

## Required Changes
- Remove the methods.
- Update tests and the authoring guidance.

## Constraints
- The HTTP request path must not change.

## Acceptance Criteria
- `rg -n 'def dispatch\(' scripts/mcp_servers` finds nothing.
- MCP server tests pass.
- `uv run ruff check scripts/`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, and `uv run lint-imports` pass.

## Testing Expectations
`tests/mcp_servers/` and `tests/integration/`.

## Documentation Impact
Update `mcp_03_05`, `mcp_06_11`, `mcp_06_12`, and `skills/mcp-server-add/workflow.md`.

## Out of Scope
- `dispatch_tool()` and the dedup gate.

## Dependencies
Shares server modules with `plans/20261224-144430_mcpsrv001_audit-skeleton-unification.md`, `plans/20261224-152626_mcpsrv002_git-server-rejection-helper.md`, and `plans/20261224-154601_mcpsrv004_server-bootstrap-extraction.md`.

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
- **Generated at**: 20261224-191431
- **Related target files**: `scripts/mcp_servers/server.py`, `scripts/mcp_servers/file/read_server.py`, `scripts/mcp_servers/file/write_server.py`, `scripts/mcp_servers/file/delete_server.py`, `scripts/mcp_servers/github/github_server.py`, `scripts/mcp_servers/cicd/cicd_server.py`, `scripts/mcp_servers/shell/shell_server.py`, `scripts/mcp_servers/mdq/mdq_server.py`, `scripts/mcp_servers/git/git_server.py`, `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`, `scripts/mcp_servers/web_search/web_search_server.py`
