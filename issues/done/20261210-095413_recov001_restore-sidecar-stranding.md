# Return the original WAL and SHM sidecars when restore staging fails after the sidecars were quarantined

## Priority
High

## Summary
When a database restore quarantines the live `-wal` and `-shm` sidecars and a later staging step fails (archiving the corrupt database or copying the backup), the sidecars stay in the quarantine directory and the live database is left without them. The caller's failure handler holds an empty record list and cannot move them back. Make every staging failure leave the original database unit reassembled, and pin each failure point with a test.

## Background
- `_stage_restore` runs three steps in order: quarantine the live sidecars, archive the current database with `shutil.copy2`, then copy the backup and move its sidecars into place (`scripts/db/recovery_restore.py:185-205`). Only the quarantine helper restores its own records when it fails mid-way (`_quarantine_sidecar_files`, `scripts/db/recovery_restore.py:62-89`); the later steps have no such handling (Explicit in code).
- The caller binds `quarantine_records` to an empty list before the `try` and assigns it from the return value of `_stage_restore`; the code comment states that a failure inside `_stage_restore` leaves the unpacking unexecuted (`scripts/db/recovery.py:383-390`). The `OSError` handler then calls `_restore_quarantine_sidecars(quarantine_records, quarantine_dir)` with that empty list, which moves nothing back (`scripts/db/recovery.py:466-472`) (Explicit in code).
- Reproduced this cycle in a scratch directory with `rag.sqlite`, `rag.sqlite-wal`, `rag.sqlite-shm`, and a backup file: with `shutil.copy2` made to fail for the archive copy only, `_stage_restore` raised `OSError`, the live sidecars were gone from `rag.sqlite-*`, and both were present under `rag_sidecar_quarantine` (Operationally observed).
- Existing tests cover the mid-quarantine failure (`test_quarantine_sidecar_files_self_rolls_back_mid_failure`, `tests/db/test_db_recovery.py:835`), pre-activation integrity and logical failures (`:1373`, `:1411`), and post-activation rollback (`:1046`, `:1080`, `:1197`, `:1253`). None injects a failure between a successful quarantine and the end of `_stage_restore` (Explicit in tests).
- This is a reproduced code-path defect, not evidence that production data was lost. The main database file stays in place; the unit it belonged to (its uncommitted write-ahead log) is what is stranded.

## Problem
A recoverable filesystem error during staging (a full disk, a permission error, an interrupted copy) turns a safe `preserved_original` outcome into a database whose WAL and SHM files are not at their live names. The operator is told the restore failed, but the original unit is no longer whole, and the files that would reassemble it are in a directory the failure report does not point to.

## Reason for Change
The restore path is the last-resort recovery for a corrupt database and is documented as fail-closed with the original preserved (ADR-008 Recovery Policy Matrix: "atomic replacement leaves the original intact if a restore fails"). A failure inside that path must not make the original less recoverable than before the attempt. The behavior is reproducible and affects data integrity, which sets the priority.

## Implementation Intent
Guarantee, at the responsibility of the staging step, that any exception leaves the live sidecars restored from the quarantine records, or reports a non-serviceable state with the evidence retained. Prefer making `_stage_restore` restore its own quarantine on failure, in the same way its quarantine helper already does, so the caller's handler stays unchanged. Keep the integrity check, the logical verification, the verified-backup policy, and the Archive/Recreate policy as they are.

## Target Files or Areas
- `scripts/db/recovery_restore.py`
- `scripts/db/recovery.py`
- `tests/db/test_db_recovery.py`

## Required Changes
- Add failure-injection tests (scratch directory only) for: archive copy failure after a successful quarantine, backup copy failure, and backup sidecar staging failure; each asserts the live sidecars are back at their live names and no quarantine record is lost.
- Make the staging step return the sidecars to their live names when any of those steps raises, and log (not raise) a failure of that restoration, as the quarantine helper does.
- Check the other caller paths that rely on `quarantine_records` (`_rollback_or_non_serviceable`, the integrity and logical failure branches) still receive the records they need.
- Report a restoration failure in the result so the operator is told where the quarantined files are.

## Constraints
- Never use a live database for fault injection; use `tmp_path` fixtures only.
- `DbCondition` handling, the integrity and logical verification, the verified-backup requirement, `non_serviceable` reporting, and the Archive/Recreate policy do not change.
- Quarantined sidecars are forensic evidence: no deletion of a quarantine file that was not restored.
- ADR-008 is an approved decision; no design change without the owner's approval.

## Acceptance Criteria
- For each injected failure after a successful quarantine, the live `-wal` and `-shm` files exist at their live names with their original content, and the result is a failure with `active_db_state` `preserved_original`.
- The new tests fail before the fix and pass after it.
- When the restoration itself fails, the result reports that state and the quarantine directory is retained.
- `uv run pytest tests/db/test_db_recovery.py -q` passes with no existing assertion changed.

## Testing Expectations
- Unit tests with injected `OSError` at each step in `tests/db/test_db_recovery.py`, following the existing quarantine tests.
- Mutation check: revert the restoration and confirm the new tests fail.
- `uv run python tools/run_validation_gates.py --full`, and the module size and docstring gates for `scripts/db/`.

## Documentation Impact
No `docs/*.md` change is required if the behavior already matches the documented policy. If the result reporting changes, state the operator-visible outcome in `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` as behavior only.

## Out of Scope
- Changing the verified-backup, integrity, or logical-verification rules.
- Post-activation rollback (already tested).
- EventBus or Audit Writer recovery paths.
- Any live-database fault injection.

## Dependencies
- N/A: none. No open issue or plan touches `scripts/db/recovery*.py`; re-verify the line numbers against current source before editing.

## Unresolved Questions
- Whether the fix belongs in `_stage_restore` or in the caller's handler (`不明`; the recommendation is the staging step, so every caller is covered).
- Whether `_rollback_or_non_serviceable` also needs the quarantine records when staging succeeded but activation failed before the swap (`Needs confirmation`; it already receives them in the traced path).
- Whether a failure after the corrupt archive was written should remove the partial archive (`不明`; the staging comment says the caller owns the half-written temp file).

## AI Implementation Instruction
Reproduce each failure point with a test first. Keep the diff to the target files. Do not change verification, backup policy, or `DbCondition` handling. Use scratch directories only. Stop and report if a fix would require changing an approved ADR-008 decision. Report commands and exit codes.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261210-095413
- **Related target files**: `scripts/db/recovery_restore.py`, `scripts/db/recovery.py`, `tests/db/test_db_recovery.py`
