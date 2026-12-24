# Align the agent to mcp_servers layer description with the actual import

## Priority
Low

## Summary
The layer description says `agent` imports `mcp_servers` for installer use only. No installer exists, and the one remaining import is a tool schema version constant. Correct the description and the dead coverage exclusion.

## Background
N/A: covered by Summary

## Problem
`Explicit in code`: `rg -n "mcp_servers" scripts/agent` shows one import of the `mcp_servers` package, `MCP_TOOL_SCHEMA_VERSION` in `scripts/agent/services/mcp_tool_discovery_fetch.py`. `.importlinter` and `rules/env.md` describe the dependency as installer only. `scripts/mcp_servers/installer.py` does not exist (`ls`), yet `pyproject.toml` still omits it from coverage.

## Reason for Change
The description is used to judge whether a new import is allowed, and it names a use that does not exist.

## Implementation Intent
Describe the dependency as it is and remove the exclusion for the missing file. Keep the import contracts unchanged.

## Target Files or Areas
- `.importlinter`
- `rules/env.md`
- `pyproject.toml`

## Required Changes
- Replace the installer-only wording in the `.importlinter` comment and in `rules/env.md`.
- Remove the coverage omit entry for the missing installer module and its comment.

## Constraints
No change to import-linter contracts or to runtime code.

## Acceptance Criteria
- `rg -n "installer" .importlinter rules/env.md pyproject.toml` returns no match.
- `PYTHONPATH=scripts uv run lint-imports` keeps all contracts.
- `uv run python tools/run_validation_gates.py` passes.

## Testing Expectations
Run the import-linter and validation gates.

## Documentation Impact
Required: the layer boundary description in `rules/env.md`.

## Out of Scope
Moving the schema version constant to `shared`; changing contracts.

## Dependencies
N/A: none

## Unresolved Questions
Whether the dependency should instead be removed by moving the constant to `shared` needs confirmation. This issue assumes the import stays.

## AI Implementation Instruction
Change wording and the one dead config entry only.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-154126
- **Related target files**: `.importlinter`, `rules/env.md`, `pyproject.toml`
