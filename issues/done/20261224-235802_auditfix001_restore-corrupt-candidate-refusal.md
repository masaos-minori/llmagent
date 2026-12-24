# audit restore fails with a traceback on a corrupt backup

## Priority
High

## Summary
Refuse a corrupt generation file or a malformed manifest with `RestoreError`.

## Background
Second, deeper pass of the non-agent code review requested by the repository owner.

## Problem
Observed: `validate_candidate` raises `sqlite3.DatabaseError` for a generation file that is not a database. It also converts manifest `generation` and `user_version` with `int()`, which raises `ValueError` or `TypeError`. `maintenance_cli.main` catches `RestoreError` but none of these, so the operator gets a traceback instead of a refusal.

## Reason for Change
The finding was confirmed against the current source in this pass.

## Implementation Intent
Change only the responsibility named here, with a test for each behaviour that changes.

## Target Files or Areas
- `scripts/audit_store/maintenance_restore.py`
- `tests/audit_store`

## Required Changes
- Convert `sqlite3.DatabaseError` from reading the candidate identity into `RestoreError`.
- Convert non-integer identity and manifest numbers into `RestoreError`.
- Split `validate_candidate` into manifest loading, identity reading and comparison.

## Constraints
Keep public signatures, messages and behaviour not named in Required Changes.

## Acceptance Criteria
- Each corrupt input raises `RestoreError` before any filesystem change.
- Existing refusal messages are unchanged.

## Testing Expectations
Unit tests per corrupt input; ruff, mypy, pytest.

## Documentation Impact
None.

## Out of Scope
The swap, verify and rollback sequence.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Keep the change minimal. Do not edit `scripts/agent/`; another session is changing it.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-235802
- **Related target files**: `scripts/audit_store/maintenance_restore.py`, `tests/audit_store`
