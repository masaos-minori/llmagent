# The file-read server exposes allowlist paths through a route with no caller

## Priority
Low

## Summary
Remove `GET /list_allowed_directories` from the file-read server.

## Background
Found by a `python-code-review` pass requested on 2026-12-24 (refactoring policy: remove unneeded and backward-compatibility-only code, merge files of 2 KB or less, keep documentation in step). Claims were checked against HEAD `323f8ae1e` with `rg` over `scripts/`, `tests/`, `docs/`, and `tools/`.

## Problem
The route returns resolved allowlist paths. No code under `scripts/` calls it (`rg -n list_allowed_directories scripts`), and both the module and `docs/22_mcp/mcp_02_01_endpoints-and-transport.md` record that its disposition still awaits a maintainer decision.

## Reason for Change
The owner asked for this refactoring pass; the code described above adds maintenance cost or misleads a reader.

## Implementation Intent
Decide for removal (recommended under the owner instruction to delete unneeded features): delete the route, its module docstring line, its route-inventory approval, and its documentation.

## Target Files or Areas
- `scripts/mcp_servers/file/read_server.py`
- `tests/mcp_servers/test_route_inventory.py`
- `tests/mcp_servers/_route_inventory.py`
- `docs/22_mcp/mcp_02_01_endpoints-and-transport.md`
- `docs/22_mcp/mcp_04_01_web-search-file-read-github.md`

## Required Changes
- Remove the route and its docstring entry.
- Remove it from the approved route set and adjust tests that call it.
- Update both documents.

## Constraints
- `/health` and `/v1/tools` must not change.

## Acceptance Criteria
- `rg -n list_allowed_directories scripts docs` finds nothing.
- Route inventory tests pass.
- `uv run ruff check scripts/`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, and `uv run lint-imports` pass.

## Testing Expectations
`tests/mcp_servers/` route inventory and file-read server tests.

## Documentation Impact
Remove the route from the endpoint and server documents.

## Out of Scope
- Other file server routes.
- `allowed_dirs` configuration.

## Dependencies
N/A: none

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
- **Generated at**: 20261224-191430
- **Related target files**: `scripts/mcp_servers/file/read_server.py`, `tests/mcp_servers/test_route_inventory.py`, `tests/mcp_servers/_route_inventory.py`, `docs/22_mcp/mcp_02_01_endpoints-and-transport.md`, `docs/22_mcp/mcp_04_01_web-search-file-read-github.md`
