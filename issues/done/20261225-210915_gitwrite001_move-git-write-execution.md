# Move git write execution and remote authorization out of format_output

## Priority
Medium

## Summary
`git/format_output.py` holds read formatting together with remote authorization, subprocess execution and termination, and write reconciliation. Move the pull/push execution into its own module.

## Background
The module is 458 lines; its name says output formatting.

## Problem
`remote_identity`, `_authorize_remote`, `_run_git_write`, `_terminate_group`, `_fast_forward_ancestor`, `format_pull` and `format_push` are security and process-control code inside the formatting module.

## Reason for Change
A reviewer of the authorization boundary or the deadline handling has no reason to look in a formatter.

## Implementation Intent
Create one module for network writes (pull, push, their helpers and `remote_identity`) and let `git_service.py` import from it. Move code without editing it.

## Target Files or Areas
- `scripts/mcp_servers/git/format_output.py`
- `scripts/mcp_servers/git/git_service.py`
- `tests/mcp_servers/git`
- `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md`
- `docs/22_mcp/mcp_04_05_git.md`
- `docs/22_mcp/mcp_05_01_access-control-and-allowlists.md`

## Required Changes
- First add tests pinning that authorization refuses before any subprocess starts, with its check order; the existing `mock_repo.git.push.assert_not_called()` assertions are vacuous because the write uses `subprocess.Popen`.
- Add the new module and move the listed functions unchanged.
- Update the `write_reconciliation.py` docstring and comment that name `format_output.py` as the caller of the moved functions.
- Update imports and patch targets in tests.
- Ensure every test that scans or patches `format_output` for security properties also covers the new module.
- Update ADR-012 and the MCP git docs where they name `format_output.py` for moved functions.

## Constraints
No behaviour change. ADR-012 stage order, fixed argv, `shell=False`, process-group termination and the fail-closed remote allowlist stay as they are. Do not leave re-export aliases.

## Acceptance Criteria
- `format_output.py` no longer imports `subprocess` or `signal`.
- `rg 'format_output\.(subprocess|os|_run_git_write|remote_identity)' tests docs` finds nothing.
- Git server tests pass; `lint-imports` passes.

## Testing Expectations
`uv run pytest tests/mcp_servers/git`. Then the full suite, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`.

## Documentation Impact
`docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md`, `docs/22_mcp/mcp_04_05_git.md`, `docs/22_mcp/mcp_05_01_access-control-and-allowlists.md`.

## Out of Scope
Merging the duplicated reconcile blocks or changing `format_checkout`.

## Dependencies
Implement after `gitdead001`; overlaps test files with `issues/20261225-203646_tmmcp003_clear-mypy-errors-in.md`.

## Unresolved Questions
Resolved: the new module is `remote_write.py`.

## AI Implementation Instruction
Re-verify each cited fact with `rg` or a test before editing. Keep the diff to the listed files and their tests. Pure move; review the diff with `git diff --color-moved`.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-210915
- **Related target files**: `scripts/mcp_servers/git/format_output.py`, `scripts/mcp_servers/git/git_service.py`, `tests/mcp_servers/git`, `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md`, `docs/22_mcp/mcp_04_05_git.md`, `docs/22_mcp/mcp_05_01_access-control-and-allowlists.md`
