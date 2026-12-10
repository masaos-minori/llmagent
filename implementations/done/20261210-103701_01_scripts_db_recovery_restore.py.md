## Goal

- `REQ-001` (restore sidecars on a staging failure): when archiving the corrupt database or staging the backup fails inside `_stage_restore`, the quarantined `-wal` and `-shm` sidecars are moved back to their live names before the error leaves the function.
- `REQ-002` (name the quarantine directory when the restoration fails): if that restoration also fails, the raised error names the quarantine directory and the cause, and the original failure stays chained.
- `REQ-003` (no other behavior change): the success return value, the caller, and every verification step stay as they are.

## Scope

**Release unit**: N/A: not part of a release unit

- In scope: the body and docstring of `_stage_restore` in `scripts/db/recovery_restore.py`.
- Out of scope: see the Out of Scope section.

## Assumptions

- `_stage_restore` has one production caller, the restore function in `scripts/db/recovery.py` (checked by `rg`); `scripts/db/artifact_retention.py` only mentions it in a comment.
- The caller binds its `quarantine_records` before the `try` and assigns it from the return value, so when `_stage_restore` raises, the caller's list stays empty and its handler restores nothing; this is the defect the change removes.
- A partial corrupt archive left by a failed archive copy stays in place as forensic evidence, and staged candidate sidecars that were already moved when a later step fails are existing behavior that this change does not touch.
- The generic `OSError` result of the caller keeps its current `active_db_state` (Plan UNK-01, non-blocking and out of scope).

## Design decisions

- Restore inside `_stage_restore` rather than in the caller: the function owns the quarantine step and holds the only complete record list at the moment of failure, and its quarantine helper already restores its own partial work the same way. No signature or caller change is needed.
- Guard only the two steps after the quarantine (archive the corrupt database, stage the backup unit). The quarantine step itself is already self-restoring, so wrapping it would duplicate that handling.
- Failure of the restoration is reported by raising an `OSError` whose message names the quarantine directory and chains the original error, so the caller's existing `str(e)` result detail carries the location without a new field.

## Alternatives considered

- Return or attach the partial records to the exception so the caller restores them: rejected because it changes the function's contract and the caller's handler for no benefit over restoring where the records are held.
- Have the caller call the quarantine helper itself and own the records: rejected because it moves staging responsibility out of the staging function and changes every caller path.
- Rebuild the live names in the caller by globbing the quarantine directory: rejected because reconstructing live names from quarantine file names is fragile and loses the recorded pairing.

## Implementation

### Target file
`scripts/db/recovery_restore.py`

### Procedure

1. Keep step 2 of `_stage_restore` (the quarantine call that returns the records) as it is.
2. Put the archive step and the backup-staging step in one guarded block that catches `OSError`.
3. In the handler, move the quarantined sidecars back with `_restore_quarantine_sidecars(quarantine_records, quarantine_dir)`, then re-raise the original error.
4. When that restoration raises `OSError`, log it and raise a new `OSError` that names the quarantine directory and the restoration cause, chained from the original error.
5. Update the docstring to state that a failure after the quarantine returns the sidecars before the error leaves.

### Method

- Pseudocode of the final shape: records = quarantine step; try: archive step; backup staging step; except OSError as exc: try: restore records into live names; except OSError as restore_exc: log; raise OSError(message with the quarantine directory and both causes) from exc; then re-raise exc; return the staged map and the records.
- The success path and its return value are unchanged.

### Details

- The change is limited to the region of `scripts/db/recovery_restore.py` that holds steps 3 and 4 of `_stage_restore` (the function spans the lines from its `def` to its return of the staged map and the records) and its docstring.
- Log message in the existing style of the module: `logger.error("Failed to restore quarantined sidecars after a staging failure: %s", restore_exc)`; it carries the exception text only and no file content.
- The raised message format: the original error text, then `; original sidecars retained in {quarantine_dir}: {restore_exc}`.
- Do not change `_quarantine_sidecar_files`, `_restore_quarantine_sidecars`, `_stage_backup_sidecars`, or any other function of the module.
- The caller in `scripts/db/recovery.py` MUST NOT be edited; its handler keeps calling the restoration with an empty record list, which is a no-op after this change.

## Compatibility considerations

- `_stage_restore`'s success contract (returns the staged sidecar map and the quarantine records) and its raised type (`OSError`) are unchanged; only the message grows when the restoration itself fails.
- The caller's result for an injected staging failure stays `action="error"` with the error text as its detail.
- No configuration key, persisted data, or other module is affected.

## Security considerations

- Quarantined sidecars are forensic evidence: they are moved back, never deleted, and kept in place when the move back fails.
- The log line and the error message carry paths and exception text only; no database content is written.

## Rollback considerations

- Revert the commit. There is no data migration and no persisted state change; a reverted change restores the previous behavior exactly.

## Validation plan

- `uv run ruff format scripts/db/recovery_restore.py` and `uv run ruff check scripts/db/recovery_restore.py --fix`, then confirm clean.
- `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` (CI invocation).
- `uv run bandit scripts/db/recovery_restore.py -c pyproject.toml` (no medium or high finding).
- `PYTHONPATH=scripts uv run lint-imports` (import layer unchanged).
- `uv run pytest tests/db/test_db_recovery.py -q`, including the new tests of the companion procedure for the test module, and the mutation check described there.
- `uv run python tools/check_module_size.py` and `uv run python tools/run_validation_gates.py --full`.
- Diff-scoped coverage per `rules/toolchain.md` section 7: `uv run diff-cover` reaches the threshold on the changed lines.

## Completion criteria

- A failure after a successful quarantine leaves the live sidecars at their live names with their original content and removes the emptied quarantine directory.
- A failing restoration raises an `OSError` that names the quarantine directory and keeps the original error as its cause, and the quarantined files remain.
- No function other than `_stage_restore` changed in the module, and `scripts/db/recovery.py` is untouched.
- The validation commands above pass and the new tests fail when the new handling is removed.

## Out of Scope

- The verification steps, the verified-backup rule, `DbCondition` handling, post-activation rollback, and the `active_db_state` of the generic `OSError` result.
- Cleaning staged candidate files after a partial backup staging, and removing a partial corrupt archive.
- Any `docs/*.md` change and any live-database fault injection.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Guard steps 3 and 4 of `_stage_restore`, restore the quarantine on failure, and update its docstring (Implementation > Procedure/Method/Details) | Completed | 20261210-104417 | 20261210-104512 | Step 2 stale check clean; freshness unchanged Files: scripts/db/recovery_restore.py; Step 5: N/A: matched DB spec docs do not describe restore staging failure handling |
| 2 | Run the existing and the new tests of the companion test procedure against this change | Completed | 20261210-105244 | 20261210-105244 | New tests are written by the procedure for the test module |
| 3 | Run the validation sequence (`rules/toolchain.md`) and the mutation check | Completed | 20261210-105244 | 20261210-105244 | 3e passed (ruff, mypy, bandit, lint-imports, fast gates); awaiting end-of-batch run |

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
- **Requirement ID**: `REQ-001` (restore sidecars on a staging failure), `REQ-002` (name the quarantine directory when restoration fails), `REQ-003` (no other behavior change)
- **Source issue**: issues/20261210-095413_recov001_restore-sidecar-stranding.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261210-100457_recov001_restore-sidecar-stranding.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261210-103701
- **Related target files**: `scripts/db/recovery_restore.py`
