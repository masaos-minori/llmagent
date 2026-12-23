# Remove the unreachable sqlite handler in purge_corrupt_archives

## Priority
Low

## Summary
`purge_corrupt_archives` has a second `except sqlite3.Error` clause for code that only touches the filesystem.

## Background
Verification (2026-12-23, adversarial re-check): Confirmed. The `try` body only calls `_stopped_result` checks and the two corrupt-archive helpers, which glob, stat and unlink; nothing opens SQLite. The `"prune"` label occurs only in this clause and looks copied from the session purge handlers. No test raises `sqlite3.Error` through this function.

## Problem
`Explicit in code`: the `try` body globs, stats and unlinks files through `_delete_corrupt_archives_by_age` and `_beyond_limit`; no SQLite call is made. The clause returns `_stopped_or_error("prune", ...)`, an action name that matches nothing else in the function.

## Reason for Change
Dead error handling suggests a database step that does not exist.

## Implementation Intent
Delete the clause and keep the `OSError` handling.

## Target Files or Areas
- `scripts/db/maintenance.py`

## Required Changes
- Remove the `sqlite3.Error` clause.

## Constraints
- STRICT and BEST_EFFORT behavior on `OSError` is unchanged.

## Acceptance Criteria
- The function has one exception path, for `OSError`.

## Testing Expectations
- Run `ruff`, `mypy`, `PYTHONPATH=scripts lint-imports`, and `pytest tests/db`.

## Documentation Impact
N/A: no documentation change is expected

## Out of Scope
- Retention logic.

## Dependencies
- `issues/20261223-004401_dbref002_split-capacity-from-maintenance.md`, `issues/20261223-004402_dbref003_retention-delete-duplication.md`, `issues/20261223-004403_dbref004_private-helper-cross-imports.md` also edit `maintenance.py`; do this one first.

## Unresolved Questions
N/A: none

## AI Implementation Instruction
One-clause removal.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-004400
- **Related target files**: `scripts/db/maintenance.py`
