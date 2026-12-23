# Remove the unused idempotency key state override

## Priority
Low

## Summary
The request context prefers a `request.state` value that nothing sets.

## Background
- `rg -n 'state.idempotency_key' scripts/mcp_servers` finds no setter; a test mock is the only injection.

## Problem
Dead precedence rule.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Read the header only.

## Target Files or Areas
- `scripts/mcp_servers/server.py`

## Required Changes
- Remove the override and fix the comments and the mock test.

## Constraints
- Keep observable behavior other than what Required Changes names.

## Acceptance Criteria
- The key comes from the header only.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
None.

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
- **Generated at**: 20261223-235346
- **Related target files**: `scripts/mcp_servers/server.py`
