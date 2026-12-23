# Stop mapping every SQLite error to a missing session schema

## Priority
Medium

## Summary
`create_session` reports any generic SQLite error as a missing schema.

## Background
- A `sqlite_master` pre-flight already detects a missing table. The fallback also converts any error with code 1, for example a missing column, although the docstring says unrelated errors propagate.

## Problem
Operators are told to initialize the database for unrelated failures.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Keep the pre-flight and remove the broad fallback.

## Target Files or Areas
- `scripts/agent/session_store_repo.py`

## Required Changes
- Remove the code-1 mapping and correct the docstring.
- Adjust tests that relied on the fallback.

## Constraints
- Keep observable behavior other than what Required Changes names.

## Acceptance Criteria
- A missing table still raises `SchemaMissingError`.
- An unrelated operational error propagates unchanged.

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
- **Generated at**: 20261223-234644
- **Related target files**: `scripts/agent/session_store_repo.py`
