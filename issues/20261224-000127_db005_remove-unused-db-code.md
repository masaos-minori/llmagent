# Remove unused and unreachable database helpers

## Priority
Low

## Summary
Two helper methods have only test callers and one branch cannot run.

## Background
- `SQLiteHelper.begin_exclusive` and `WriteGate.close_now` have no production caller.
- Both members of `_MANDATORY_LOGICAL_TARGETS` have verifiers, so the missing-verifier branch cannot run.

## Problem
Unused surface.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Delete them and adjust tests.

## Target Files or Areas
- `scripts/db/helper.py`
- `scripts/db/write_gate.py`
- `scripts/db/recovery_verification.py`

## Required Changes
- Delete the methods, constant, and branch; update tests and documents.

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
- **Related target files**: `scripts/db/helper.py`, `scripts/db/write_gate.py`, `scripts/db/recovery_verification.py`
