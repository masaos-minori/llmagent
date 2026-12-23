# Merge single-importer MCP server modules

## Priority
Low

## Summary
Four modules of 2 KB or less have one production importer.

## Background
- `github_tools.py`, `shell_tools.py`, and `index_delete.py` are approved candidates in ADR-019; `cicd_credential.py` meets the rule but is not listed.
- `github_models_base.py` and `mdq/auth.py` have several importers and stay.

## Problem
Extra files with a single consumer.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Merge each into its importer. The owner's 2026-12-23 instruction to merge small files is the per-candidate approval.

## Target Files or Areas
- `scripts/mcp_servers/github/github_tools.py`
- `scripts/mcp_servers/github/github_server.py`
- `scripts/mcp_servers/shell/shell_tools.py`
- `scripts/mcp_servers/shell/shell_server.py`
- `scripts/mcp_servers/mdq/index_delete.py`
- `scripts/mcp_servers/mdq/indexer.py`
- `scripts/mcp_servers/cicd/cicd_credential.py`
- `scripts/mcp_servers/cicd/cicd_server.py`

## Required Changes
- Merge and delete the four modules.
- Point the shell tool source in `tools/_contract_manifests.py` at `shell_server.py`.
- Keep `shell_server.py` inside the static `inputSchema` scan of `tests/mcp_servers/test_input_schema_source.py`.
- Retarget test imports, drop the two docstring baseline rows, and update the ADR inventory.
- Amend the rule in `mcp_07` that tool lists live in `*_tools.py` modules.

## Constraints
- If a merge would create an import cycle or breach the module size limit, skip it and record why.

## Acceptance Criteria
- `uv run lint-imports` and module size checks pass.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
Update `mcp_07`, `mcp_04_04`, and ADR-019. The generated tool matrix scans whole server directories and is unaffected.

## Out of Scope
- Behavior changes not named in Required Changes.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Re-verify every unused claim with a repository-wide search, including mock patch strings, before removing anything. Make the smallest change.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-235344
- **Related target files**: `scripts/mcp_servers/github/github_tools.py`, `scripts/mcp_servers/github/github_server.py`, `scripts/mcp_servers/shell/shell_tools.py`, `scripts/mcp_servers/shell/shell_server.py`, `scripts/mcp_servers/mdq/index_delete.py`, `scripts/mcp_servers/mdq/indexer.py`, `scripts/mcp_servers/cicd/cicd_credential.py`, `scripts/mcp_servers/cicd/cicd_server.py`
