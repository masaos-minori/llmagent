# Merge `shell_tools` into its only production importer

## Priority
Low

## Summary
`scripts/mcp_servers/shell/shell_tools.py` (1492 B) has one production importer, `scripts/mcp_servers/shell/shell_server.py`. Merge it there after owner approval.

## Background
ADR-019 records this file as an approved candidate pending per-candidate owner approval. `Explicit in code`: the only production importer is `scripts/mcp_servers/shell/shell_server.py`. `tools/_contract_manifests.py` names the source path.

Verification (2026-12-23, adversarial re-check): Refuted; closed without implementation. The size and single importer are correct, but the merge contradicts a written module rule and would silently remove a check.

- `docs/22_mcp/mcp_07_tool_schema_export_policy.md` states that all tool schema modules are `<server_name>_tools.py` and export `TOOL_LIST`; `plans/20261222-222246_mcpconv006_file-server-naming-docs.md` (in flight) keeps that rule.
- `tests/mcp_servers/test_input_schema_source.py` (from `plans/done/20261222-221723_mcpconv004_input-schema-source-rule.md`) scans only `*_tools.py` and `tools_*.py`. After the merge the shell schema would leave the scan with no failure.
- `tools/_contract_manifests.py`, `tests/agent/_producer_registry.py` and schema tests import the tool module without loading the server.
- ADR-019 lists the file only as a candidate and requires a per-candidate approval that does not exist.
- Recommended option (taken, per the owner's instruction to proceed with recommendations): do not approve the merge.

## Problem
A very small module adds a file and an import for code with a single consumer.

## Reason for Change
The owner asked for small-file merge proposals.

## Implementation Intent
Move the contents into the importer unchanged and repoint tests and tooling references.

## Target Files or Areas
- `scripts/mcp_servers/shell/shell_tools.py`
- `scripts/mcp_servers/shell/shell_server.py`
- `tools/_contract_manifests.py`
- `tests/agent/_producer_registry.py`
- `tests/mcp_servers/conftest.py`
- `tests/shared/test_tool_constants.py`

## Required Changes
- Move the definitions and delete the source file.
- Repoint test imports and patch targets.
- Remove the file's row from `tools/check_docstrings_baseline.txt` and update other path references found by a repository search.

## Constraints
- ADR-019 (`docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`) lists this file as a candidate but executes nothing: owner approval is required before the merge.
- Re-run the import-graph scan and `PYTHONPATH=scripts lint-imports` after the merge.
- Contract manifest extraction must still find the shell tool list.

## Acceptance Criteria
- The source file is gone and no reference to it remains.
- Behavior and published tool schemas are unchanged.
- The importer stays under the module size limit.

## Testing Expectations
- Run `ruff`, `mypy`, `PYTHONPATH=scripts lint-imports`, and `pytest tests/mcp_servers tests/shared`. Include `uv run python tools/check_module_size.py`.

## Documentation Impact
N/A: no documentation change is expected

## Out of Scope
- Behavior changes in the moved code.
- Other merge candidates.

## Dependencies
N/A: none

## Unresolved Questions
N/A: decided by the recommended option recorded in Background (do not merge)

## AI Implementation Instruction
Do not implement. This issue is closed as refuted.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-004358
- **Related target files**: `scripts/mcp_servers/shell/shell_tools.py`, `scripts/mcp_servers/shell/shell_server.py`, `tools/_contract_manifests.py`, `tests/agent/_producer_registry.py`, `tests/mcp_servers/conftest.py`, `tests/shared/test_tool_constants.py`
