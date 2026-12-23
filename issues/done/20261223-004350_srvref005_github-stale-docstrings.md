# Remove the nonexistent file names from the github package docstrings

## Priority
Low

## Summary
Docstrings in the github package describe a file layout that does not exist.

## Background
Verification (2026-12-23, adversarial re-check): Corrected; the finding holds and was understated.

- `github_server.py` also lists about twenty `POST /<tool>` endpoints under "Available endpoints". The module registers only `GET /health`, `GET /v1/tools` and `POST /v1/call_tool`. This is the more misleading part.
- The entries `service_init`, `service_business` and `service_dispatch` in `__init__.py` are shortened names of existing `github_service_*` modules; only `formatter` has no counterpart.
- `tools/check_docstrings_baseline.txt` holds `empty description` rows for `github/__init__.py`, `github_server.py` and `github_tools.py`. The checker fails on a stale row, so a row must be removed when its violation is fixed.

## Problem
`Explicit in code`: `github_server.py` lists `server_repository.py`, `server_file.py`, `server_issues.py`, `server_pull_requests.py` and `server.py`; `github_tools.py` lists `tools_repository ... tools.py` with a combined `tools.py`; `github/__init__.py` lists `service_init`, `service_business`, `service_dispatch` and `formatter`. No `server_*.py`, `tools.py` or `formatter` module exists in the directory.

## Reason for Change
The docstrings send a reader to files that are not there.

## Implementation Intent
Rewrite the layout blocks to match the directory, or drop them.

## Target Files or Areas
- `scripts/mcp_servers/github/__init__.py`
- `scripts/mcp_servers/github/github_server.py`
- `scripts/mcp_servers/github/github_tools.py`

## Required Changes
- Correct or remove each layout block.
- Replace the endpoint list in `github_server.py` with the three real routes, or drop it.
- If a first line is rewritten so the violation disappears, delete the matching baseline row.

## Constraints
- Keep the module path header required by `tools/check_docstrings.py`.

## Acceptance Criteria
- Every file name and route in these docstrings exists.
- `uv run python tools/check_docstrings.py` passes.

## Testing Expectations
- Run `uv run python tools/check_docstrings.py` and `ruff`.

## Documentation Impact
N/A: no documentation change is expected

## Out of Scope
- Code changes.

## Dependencies
- `issues/done/20261223-004357_srvref012_merge-github-tools.md` was closed as refuted, so `github_tools.py` stays and its docstring is fixed here.
- `issues/20261223-004349_srvref004_github-eager-init-import.md` edits `github/__init__.py`; do not run in parallel.

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Documentation-only edit.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-004350
- **Related target files**: `scripts/mcp_servers/github/__init__.py`, `scripts/mcp_servers/github/github_server.py`, `scripts/mcp_servers/github/github_tools.py`
