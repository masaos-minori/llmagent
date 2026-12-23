# Share one age-then-count deletion routine between the retention modules

## Priority
Low

## Summary
Corrupt-archive retention and artifact retention implement the same delete-by-age and delete-beyond-limit algorithm separately.

## Background
Verification (2026-12-23, adversarial re-check): Confirmed. The two pairs differ only in `min_keep`, the delete callable, and that the corrupt-archive pair logs inside the helper. With `min_keep=0` the general helpers select the same files. `episodic_retention.py` has no third copy.

## Problem
`Explicit in code`: `maintenance._delete_corrupt_archives_by_age` / `_beyond_limit` and `artifact_retention._delete_candidates_by_age` / `_beyond_limit` share the guard, the mtime ordering and the deletion loop. They differ in `min_keep`, the delete callable and logging.

## Reason for Change
A fix to retention ordering or guarding has to be made twice.

## Implementation Intent
Recommended option: move `_retention_guard` and the two general helpers into a new leaf module `db/retention.py` with public names; both `maintenance` and `artifact_retention` import it. The corrupt-archive sweep calls them with `min_keep=0` and an unlink callable and keeps its two log lines at the call site.

## Target Files or Areas
- `scripts/db/maintenance.py`
- `scripts/db/artifact_retention.py`
- `scripts/db/retention.py`
- `tests/db/`

## Required Changes
- Move the general helpers to one module both can import without a cycle.
- Replace the corrupt-archive copies.

## Constraints
- Disabled (`0`) and negative-value behavior, including the key named in the `ValueError`, is unchanged.
- `artifact_retention` already imports from `maintenance`, so the shared code must not create a cycle.

## Acceptance Criteria
- One implementation of each rule remains.
- Deletion results are identical for the existing test cases.

## Testing Expectations
- Run `ruff`, `mypy`, `PYTHONPATH=scripts lint-imports`, and `pytest tests/db`.

## Documentation Impact
N/A: no documentation change is expected

## Out of Scope
- Retention limits.

## Dependencies
- `issues/20261223-004403_dbref004_private-helper-cross-imports.md`: do this issue first; it makes the retention helpers public in their new module, and `dbref004` handles the remaining private imports.
- `issues/20261223-004400_dbref001_purge-archives-dead-except.md` and `issues/20261223-004401_dbref002_split-capacity-from-maintenance.md` also edit `maintenance.py`; do not run in parallel.

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Write a characterization test for the corrupt-archive sweep before replacing it.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-004402
- **Related target files**: `scripts/db/maintenance.py`, `scripts/db/artifact_retention.py`, `scripts/db/retention.py`, `tests/db/`
