# Remove the unused insert-only guard

## Priority
Low

## Summary
The insert-only guard functions are called only by tests, while docstrings claim they run.

## Background
- `ensure_insert_only` and `assert_insert_only_script` have no production caller; the enforcement is the authorizer in `store.py`.

## Problem
Documentation in code names the wrong enforcement point.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Delete the guard and its constant and name the authorizer.

## Target Files or Areas
- `scripts/audit_store/ddl.py`

## Required Changes
- Delete the functions, constant, and their tests.
- Fix the module docstring.

## Constraints
- `store._authorizer` is unchanged; append-only behavior is preserved.

## Acceptance Criteria
- Append-only tests of the store still pass.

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
- **Generated at**: 20261223-235644
- **Related target files**: `scripts/audit_store/ddl.py`
