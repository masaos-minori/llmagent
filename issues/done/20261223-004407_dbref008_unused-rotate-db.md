# Remove the unused rotate_db function

## Priority
Low

## Summary
`rotation.rotate_db` has no production or test caller and duplicates part of `rotate_all_dbs`.

## Background
Verification (2026-12-23, adversarial re-check): Confirmed. No caller of `rotate_db` exists in `scripts/`, `tests/`, `deploy/`, `tools/` or `init.d/`. The operator procedures (`db_07` section 11, `deployment_01`) use `rotate_all_dbs()` only. The function is mentioned once in `db_06` as a listing. Older plans kept its signature for callers that existed then.

## Problem
`Explicit in code`: a repository search finds `rotate_db` only in its definition, the `db/__init__.py` re-export and `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`. Its body repeats the rag and session steps of `rotate_all_dbs`.

## Reason for Change
An untested rotation entry point can silently break.

## Implementation Intent
Recommended option: delete the function, its re-export and the `db_06` clause.

## Target Files or Areas
- `scripts/db/rotation.py`
- `scripts/db/__init__.py`
- `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`

## Required Changes
- Delete the function and re-export.
- Update the rotation section.

## Constraints
- Other rotation functions are unchanged.

## Acceptance Criteria
- No reference to `rotate_db` remains.

## Testing Expectations
- Run `ruff`, `mypy`, `PYTHONPATH=scripts lint-imports`, and `pytest tests/db`.

## Documentation Impact
Update the rotation section of `db_06`.

## Out of Scope
- Archive naming and retention.

## Dependencies
- `issues/20261223-004408_dbref009_db-package-facade.md`: removes the re-export too; if it lands first, only the function and the document remain.
- `issues/20261223-004403_dbref004_private-helper-cross-imports.md` also edits `rotation.py`; do not run in parallel.

## Unresolved Questions
N/A: recommended option is deletion, because no procedure tells an operator to call it and `rotate_all_dbs()` archives a superset

## AI Implementation Instruction
Delete only `rotate_db`; keep the other rotation functions.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-004407
- **Related target files**: `scripts/db/rotation.py`, `scripts/db/__init__.py`, `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`
