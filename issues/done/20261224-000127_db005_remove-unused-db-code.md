# Remove unused and unreachable database helpers

## Priority
Low

## Summary
Two helper methods have only test callers.

## Background
- `SQLiteHelper.begin_exclusive` and `WriteGate.close_now` have no production caller.
- The missing-verifier branch for `_MANDATORY_LOGICAL_TARGETS` cannot run with the current table, but it is a deliberate fail-closed guard of recovery, pinned by `test_unknown_mandatory_target_fails_closed` and stated in `db_07`; it stays.

## Problem
Unused surface.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Delete them and adjust tests.

## Target Files or Areas
- `scripts/db/helper.py`
- `scripts/db/write_gate.py`

## Required Changes
- Delete the two methods; update tests and documents.

## Constraints
- Keep observable behavior other than what Required Changes names.

## Acceptance Criteria
- No reference remains.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
Update `docs/41_db/db_01*`.

## Out of Scope
- Behavior changes not named in Required Changes.
- The fail-closed missing-verifier branch in `scripts/db/recovery_verification.py`.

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
- **Generated at**: 20261224-000127
- **Related target files**: `scripts/db/helper.py`, `scripts/db/write_gate.py`
