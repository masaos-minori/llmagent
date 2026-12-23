# Remove the unused disabled_code tool filter

## Priority
Low

## Summary
The `disabled_code` query filter of `/v1/tools` has no caller outside tests.

## Background
- `rg -n disabled_code scripts/agent scripts/shared config deploy` finds no client use.

## Problem
Unused API parameter in every server.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Delete the parameter and filter; keep `include_disabled`.

## Target Files or Areas
- `scripts/mcp_servers/`

## Required Changes
- Remove the parameter from the response builder and all handlers.
- Update the endpoint tests and documents.

## Constraints
- Keep observable behavior other than what Required Changes names.

## Acceptance Criteria
- No `disabled_code` query parameter remains.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
Update `mcp_02_01`, `mcp_03_06`, and `mcp_06_11` under `docs/22_mcp/`.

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
- **Generated at**: 20261223-235343
- **Related target files**: `scripts/mcp_servers/`
