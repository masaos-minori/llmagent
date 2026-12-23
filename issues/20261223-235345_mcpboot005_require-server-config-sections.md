# Fail closed when an MCP server config or key is missing

## Priority
Medium

## Summary
`run_http` continues past a missing config file and an empty server key with a warning.

## Background
- Real server modules load the same file at import and fail there; the fallback is commented as serving test fixtures.

## Problem
A production code path exists only for test doubles.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Let the error propagate and require `server_key`; give the test fixtures a config.

## Target Files or Areas
- `scripts/mcp_servers/server.py`

## Required Changes
- Remove the fallback branches.
- Update fixture servers, tests, and the isolation document.

## Constraints
- Keep observable behavior other than what Required Changes names.

## Acceptance Criteria
- A missing file or key stops startup.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
Update `docs/22_mcp/mcp_06_01_*`.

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
- **Generated at**: 20261223-235345
- **Related target files**: `scripts/mcp_servers/server.py`
