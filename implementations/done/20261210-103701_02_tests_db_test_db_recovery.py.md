## Goal

- `REQ-004` (pin each failure point): add failure-injection tests that fail without the new handling of the procedure for `scripts/db/recovery_restore.py` and pass with it; they cover the archive copy, the backup copy, the backup sidecar staging, a failing restoration, and one caller-level case.
- `REQ-001` (restore sidecars on a staging failure) and `REQ-002` (name the quarantine directory when restoration fails) are the behaviors the tests assert; `REQ-003` (no other behavior change) is guarded by leaving every existing assertion untouched.

## Scope

**Release unit**: N/A: not part of a release unit

- In scope: new tests and one new test helper in `tests/db/test_db_recovery.py`, plus the import of `_stage_restore` in the module's existing import of the restore helpers.
- Executed after the procedure for `scripts/db/recovery_restore.py` (`seq` 01), which the tests depend on.

## Assumptions

- The new tests exercise the behavior added by the procedure for `scripts/db/recovery_restore.py`; run before that change they fail, which is the intended mutation check.
- Scratch directories (`tempfile.TemporaryDirectory`, as the neighboring tests do) are the only place any file is written; no live database is touched.
- The caller-level test reuses the `mock_db_cfg` and `mock_sqlite_helper` fixtures and the patching pattern of the existing pre-activation failure tests.

## Design decisions

- One parametrized test covers the three post-quarantine failure points (archive copy, backup copy, backup sidecar staging) through a predicate that decides which `shutil.copy2` destination fails, so each case shares one setup and one set of assertions.
- The caller-level case drives the real restore function with only the integrity and logical checks patched, so it proves the end result the operator sees rather than the helper alone.

## Alternatives considered

N/A: test addition following the pattern of the neighboring quarantine and pre-activation tests.

## Implementation

### Target file
`tests/db/test_db_recovery.py`

### Procedure

1. Extend the module's existing import of the restore helpers (the block that already imports `_quarantine_sidecar_files` and `_stage_backup_sidecars`) with `_stage_restore`.
2. Add one helper `_stage_restore_case` (new) next to `_write_stale_sidecars`: it builds, in a given scratch directory, a corrupt database with stale `-wal` and `-shm` sidecars, a backup file with a `-wal` sidecar, and the four paths `_stage_restore` takes (corrupt archive, temp restore, quarantine directory), and returns them.
3. Add the tests below after `test_preactivation_logical_failure_restores_whole_unit`, inside the whole-unit reassembly section.

### Method

- `test_stage_restore_failure_after_quarantine_restores_sidecars` (new), parametrized over the three failure points named archive, backup, and backup sidecar: patch `db.recovery_restore.shutil.copy2` with a wrapper that raises `OSError("injected")` when the destination matches the case's predicate (the archive path, the temp restore path, or the staged backup `-wal` name) and otherwise calls the real function; assert `pytest.raises(OSError)`, the live `-wal` and `-shm` contents equal the stale text, the quarantine directory does not exist, and the database bytes are unchanged.
- `test_stage_restore_failed_restoration_names_quarantine_dir` (new): fail the archive copy as above and also patch `db.recovery_restore.shutil.move` to raise `OSError("move failed")`; assert the raised message contains the quarantine directory path and `move failed`, `__cause__` is the injected archive error, the quarantined files remain in the directory, and the live sidecars are absent.
- `test_staging_failure_through_restore_returns_whole_unit` (new): call `_restore_from_backup` with `mock_db_cfg` and `mock_sqlite_helper`, patch the integrity check to return `(DbCondition.HEALTHY, None)` and the logical verification to return `(True, None)`, and fail the corrupt-archive copy by destination name; assert `success` is false, `action == "error"`, the detail contains the injected text, the live sidecars are back with their content, and no quarantine directory or temp restore file remains.

### Details

- A failure predicate for the caller-level case must match the corrupt-archive name built by `build_restore_paths` (`{stem}_corrupt_{ts}{suffix}`) and must not match the quarantine copies, which are named `{db_name}{suffix}_corrupt_{ts}` inside the quarantine directory.
- Reuse `_write_stale_sidecars` for the stale sidecars; do not edit any existing test or assertion.
- Keep the module's style: plain functions with docstrings that name the requirement, `tempfile.TemporaryDirectory`, and `patch` as a context manager.

## Compatibility considerations

N/A: tests only; no production behavior and no existing assertion changes.

## Security considerations

N/A: scratch files only; no credentials or live data.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run ruff format tests/db/test_db_recovery.py` and `uv run ruff check tests/db/test_db_recovery.py --fix`, then confirm clean.
- `uv run pytest tests/db/test_db_recovery.py -q` passes with the new tests included and no existing assertion changed.
- Mutation check: temporarily remove the restoration in the handler added by the procedure for `scripts/db/recovery_restore.py`, run the new tests and confirm they fail, then restore the handling.
- `uv run python tools/run_validation_gates.py --full`.

## Completion criteria

- The five new test cases (three parametrized cases, the failed-restoration test, the caller-level test) pass with the handling in place and fail without it.
- The existing tests of the module pass with their assertions unchanged.
- Every file the tests write is inside a scratch directory.

## Out of Scope

- Changes to `scripts/db/recovery.py` and to any production module.
- Tests of the post-activation rollback and of the verification steps, which exist already.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Extend the import, add the scratch-setup helper, and add the three tests (Implementation > Procedure/Method/Details) | Completed | 20261210-104512 | 20261210-104613 | Run after the procedure for `scripts/db/recovery_restore.py` Step 2 stale check clean; freshness unchanged Files: tests/db/test_db_recovery.py; mutation check: 5 new tests failed without the handling, passed after restore; Step 5: N/A: tests only |
| 2 | Run the validation sequence and the mutation check (`rules/toolchain.md`) | Completed | 20261210-105244 | 20261210-105244 | targeted tests 109 passed; awaiting end-of-batch run |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-004` (pin each failure point), with `REQ-001`, `REQ-002`, and `REQ-003` as the behaviors it asserts
- **Source issue**: issues/20261210-095413_recov001_restore-sidecar-stranding.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261210-100457_recov001_restore-sidecar-stranding.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261210-103701
- **Related target files**: `tests/db/test_db_recovery.py`
