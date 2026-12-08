## Goal
- Create the audit store's restore path: validate a backup generation before anything is activated, refuse while the Writer is live, activate atomically with a rollback path, and preserve the original file when a failure is not understood (REQ-007; AC-2, AC-5).

## Scope
**Release unit**: N/A: not part of a release unit

- `scripts/audit_store/maintenance_restore.py` (new): candidate validation, the live-Writer refusal, the rename-aside step, atomic activation, post-activation verification, rollback, and the audited record. `scripts/audit_store/identity.py` and `scripts/audit_store/integrity.py` are read as authorities and MUST NOT be modified.

## Assumptions
- Restore is an offline operation: it runs through the maintenance connection only when the Writer is not answering on the maintenance socket (AC-5), so no other process can hold the file while it is swapped. The liveness check is a connect attempt on the configured maintenance socket path, not a lock.
- The activation must not read the store through the runtime connection, which is insert-only (`scripts/audit_store/store.py`); this module never writes to the live store directly, it appends its completion record through the passed `append` callable after activation, as `scripts/audit_store/retention.py:193` does.
- Refusal is the policy for a shape mismatch: a candidate whose `PRAGMA user_version` or fingerprint differs is refused, never migrated (`rules/persisted-schema-change.md`), matching the `schema_mismatch` state in `scripts/audit_store/identity.py:124-131`.
- The original file is kept, not deleted: rename-aside means the pre-restore file is moved to a sibling name in the same directory, so an unknown failure leaves both the activated candidate and the original present.
- The `replaced` state in `scripts/audit_store/identity.py:124-131` compares the file with the installation marker; after activation the marker must still describe the store, which is why the module does not create a marker for the restored file — the restored generation carries the same `store_uuid` as the live store by the validation rule.
- Manifest fields are the set pinned by row 14.

## Design decisions
- Validation happens before any filesystem change, so a rejected candidate leaves the target untouched; this is the same ordering `scripts/db/recovery_drill.py` and `scripts/db/recovery_restore.py` use, which are the structural model but do not own audit behavior.
- Activation is `os.replace()` on the same filesystem, so the swap is atomic and no partial file can be observed by a reader.
- Rollback is available only for a failure the module can name (verification failure after activation). An unknown failure stops the run with the original path recorded in the error, because the module cannot decide which file is trustworthy.

## Alternatives considered
- Restoring by copying content into the existing file: rejected, it cannot be atomic and would require write grants on the audit tables.
- Restoring while the Writer runs: rejected by AC-5, the Writer holds the connection and the marker relationship.

## Implementation
### Target file
`scripts/audit_store/maintenance_restore.py` (new)

### Procedure
- `validate_candidate (new)`: read the manifest, compare `store_uuid`, `generation`, `user_version` and `schema_fingerprint` with the manifest values, and confirm the manifest names a generation that exists in `config.backup_dir`.
- Refuse before any filesystem change when the maintenance socket accepts a connection (AC-5).
- Rename the live store file to `<path>.pre-restore`, activate with `os.replace()`, then run `integrity.verify_all()` on the activated store.
- On a named verification failure, `os.replace()` the original back and report the rollback. On an unexpected failure, report the error with both paths and do not act further.

### Method
- One function per stage so a test can stop at each failure point: `validate_candidate()`, `refuse_live_writer()`, `rename_aside()`, `activate()`, `verify_activated()`, `rollback()`, and `run_restore()` that composes them and appends the record.

### Details
- Record fields: `op="restore"`, `backup_id` (the validated generation), `path_hash` (sha256 of the live store path through `carry_value()`), `rows_returned` the activated store's row count, `format` empty, `truncated` empty.
- The module never calls `verify_identity()` on the activated file, since after activation the live path and the marker must agree; the identity check is what the post-activation verification compares.

### Companion test files
- `tests/audit_store/test_maintenance_restore.py` (new)
  - Procedure: cases for validation before activation, rollback at each failure point, the original preserved on an unknown failure, and the refusal while a maintenance socket is reachable. Model: the cases in `tests/db/test_db_recovery.py` for a rejected candidate leaving the target untouched.
  - Validation: `uv run pytest tests/audit_store/test_maintenance_restore.py -q`.

## Compatibility considerations
- The drill (row 23) exercises the full sequence, so the stage functions must stay individually callable.
- `deploy/deploy.sh` (row 24) creates the backup directory this module reads; no path is hard-coded here, both come from `WriterConfig`.

## Security considerations
- Owner-only files in the backup directory; the record stores a hashed path, not the path itself, so no absolute path enters `details_json`.

## Rollback considerations
- The module's own rollback is the rename back. Reverting the commit does not touch the store files: the module is the only writer of the `.pre-restore` name.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `scripts/audit_store/maintenance_restore.py` | Unit | `uv run pytest tests/audit_store/test_maintenance_restore.py -q` | Validation, refusal, activation, rollback and preservation cases pass |
| Full sequence | Integration | `uv run pytest tests/integration/test_audit_recovery_drill.py -q -m integration` | The drill restores and the chain verifies |
| Layer contract | Static | `uv run lint-imports` | `audit-store-is-leaf` holds |
| All changed Python files | Static | `uv run ruff format`, `uv run ruff check`, `uv run mypy`, `uv run bandit -r scripts/ -c pyproject.toml` | No new finding |

## Completion criteria
- No restore step runs before the candidate is validated; a live Writer is refused; activation is a single atomic replace; a named verification failure returns the store to the pre-restore file; an unknown failure leaves both files present and names them in the error.

## Out of Scope
- Backup generation and the manifest (row 14), the `store_meta` read grant (row 5), the drill (row 23).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | |
| 2 | Add or update tests per Validation plan | Pending | — | — | Companion row 17 |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Docs rows 26, 28 state the restore sequence; not this document's target |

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
- **Requirement ID**: `REQ-007` (the validated, offline restore sequence)
- **Source issue**: issues/20261207-100130_auditops003_audit-backup-restore-query.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-065410_auditops003_audit-backup-restore-query.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-075108
- **Related target files**: `scripts/audit_store/maintenance_restore.py`, `tests/audit_store/test_maintenance_restore.py`
