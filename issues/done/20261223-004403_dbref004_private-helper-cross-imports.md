# Make the helpers shared across db modules public

## Priority
Low

## Summary
Several modules and `deploy/init_db.sh` import underscore-prefixed helpers from other db modules.

## Background
Verification (2026-12-23, adversarial re-check): Corrected. The listed cross-imports exist (`artifact_retention`, `recovery_drill`, `deploy/init_db.sh`). The scope needed two fixes:

- `rag_consistency` imports ten private names from `rag_consistency_queries`, and `recovery` imports private names from `recovery_classification`, `recovery_restore` and `recovery_verification`. These are splits of one module and stay out of scope; the acceptance criterion now says which imports are meant.
- `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` names `_archive_db_file()`, so a rename does need a documentation edit.
- Test patch strings include `db.recovery_drill._archive_db_file` and `db.artifact_retention._resolve_archive_dir`.

## Problem
`Explicit in code`: `artifact_retention` imports `_handle_maintenance_error` and `_retention_guard` from `maintenance` and `_resolve_archive_dir` from `rotation`; `recovery_drill` imports `_archive_db_file` and `_resolve_archive_dir`; the Python heredoc in `deploy/init_db.sh` imports `_resolve_archive_dir`.

## Reason for Change
A private name used by a deploy script can be renamed without anyone noticing the break until deployment.

## Implementation Intent
Rename the shared helpers to public names (or move them to one small module) and update all users together.

## Target Files or Areas
- `scripts/db/maintenance.py`
- `scripts/db/rotation.py`
- `scripts/db/artifact_retention.py`
- `scripts/db/recovery_drill.py`
- `deploy/init_db.sh`
- `docs/41_db/db_07_api_and_operations-recovery-and-reference.md`
- `tests/db/`

## Required Changes
- Give `_handle_maintenance_error`, `_retention_guard`, `_resolve_archive_dir` and `_archive_db_file` public names.
- Update importers, the heredoc, test imports and patch strings, and the `db_07` mention.

## Constraints
- No behavior change.
- Private imports inside one split module family (`recovery` with `recovery_*`, `rag_consistency` with `rag_consistency_queries`) are out of scope.

## Acceptance Criteria
- `artifact_retention`, `recovery_drill` and the `deploy/init_db.sh` heredoc import no private name from `maintenance`, `rotation` or `retention`.
- No old name remains in `scripts/`, `deploy/`, `tests/` or `docs/`.

## Testing Expectations
- Run `ruff`, `mypy`, `PYTHONPATH=scripts lint-imports`, and `pytest tests/db`. Also run `bash -n deploy/init_db.sh`.

## Documentation Impact
Update the `_archive_db_file()` mention in `db_07`.

## Out of Scope
- Recovery split internals.

## Dependencies
- `issues/20261223-004402_dbref003_retention-delete-duplication.md`: do first; it moves `_retention_guard`.
- `issues/20261223-004405_dbref006_drill-reuse-logical-verification.md` edits `recovery_drill.py`, `issues/20261223-004407_dbref008_unused-rotate-db.md` edits `rotation.py`; do not run in parallel.

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Rename only; no aliases for the old names.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-004403
- **Related target files**: `scripts/db/maintenance.py`, `scripts/db/rotation.py`, `scripts/db/artifact_retention.py`, `scripts/db/recovery_drill.py`, `deploy/init_db.sh`, `docs/41_db/db_07_api_and_operations-recovery-and-reference.md`, `tests/db/`
