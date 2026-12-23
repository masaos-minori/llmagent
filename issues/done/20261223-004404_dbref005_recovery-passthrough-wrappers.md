# Delete the unused recovery.backup_is_usable

## Priority
Low

## Summary
`recovery.backup_is_usable` has no caller. Delete it.

## Background
Verification (2026-12-23, adversarial re-check): Corrected. Only the dead function is confirmed; collapsing the other two wrapper pairs is rejected.

- Confirmed: `backup_is_usable` has no caller in `scripts/`, `tests/`, `deploy/`, `tools/` or `docs/`.
- Rejected: `run_integrity_check` and `verify_domain_identity` are the cross-module entry points used by `maintenance`, `rotation` and `recovery_drill`. `run_integrity_check` exists to fix `read_only=True` for those callers, while the private function keeps `read_only` as a required keyword for the staged-candidate check. Collapsing them needs a default on that safety argument and a rewrite of the many `db.recovery._run_integrity_check` test patches, for no behavior gain.
- The earlier claim that `db_07` names `_backup_is_usable` is wrong for the current text; `db_07` names `_run_integrity_check`.

## Problem
`Explicit in code`: a public one-line function exists for a use that never appeared.

## Reason for Change
An unused entry point adds surface without behavior.

## Implementation Intent
Delete the public function only.

## Target Files or Areas
- `scripts/db/recovery.py`

## Required Changes
- Delete `backup_is_usable`.

## Constraints
- `_backup_is_usable`, `run_integrity_check` and `verify_domain_identity` stay.

## Acceptance Criteria
- `backup_is_usable` (without underscore) is not defined or referenced.

## Testing Expectations
- Run `ruff`, `mypy`, `PYTHONPATH=scripts lint-imports`, and `pytest tests/db`.

## Documentation Impact
N/A: no document names the function

## Out of Scope
- The other wrapper functions.
- Recovery policy.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
One function removal.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-004404
- **Related target files**: `scripts/db/recovery.py`
