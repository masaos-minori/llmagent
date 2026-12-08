## Goal
- Create the audit store's restore path: validate a backup generation before anything is activated, refuse while the Writer is live, activate atomically with a rollback path, and preserve the original file when a failure is not understood (REQ-007; AC-2, AC-5).

## Scope
**Release unit**: N/A: not part of a release unit

- `scripts/audit_store/maintenance_restore.py` (new): candidate validation, the live-Writer refusal, the rename-aside step, atomic activation, post-activation verification, rollback, and the audited record. `scripts/audit_store/identity.py` and `scripts/audit_store/integrity.py` are read as authorities and MUST NOT be modified.

## Assumptions
- Restore is an offline operation: it runs through the maintenance connection only when the Writer is not answering on the maintenance socket (AC-5), so no other process can hold the file while it is swapped. The liveness check is a connect attempt on the configured maintenance socket path, not a lock. The socket path is passed by the caller, because importing `MAINTENANCE_SOCKET_SUFFIX` from `scripts/audit_store/writer_server.py` here would create an import cycle (owner decision of 2026-12-08).
- `restore` is not a maintenance socket kind, so `run_restore()` takes no `MaintenanceRequest`: the arguments are `config`, `backup_id`, `append` and `socket_path` (owner decision of 2026-12-08). An offline run has no job id, so its `event_id` is a fresh `uuid4` rather than a run id.
- A `-wal` sibling of the live store path means the store was not closed cleanly, so its frames could belong to the store being replaced; validation refuses before any filesystem change while a `-wal` sibling exists. This is this procedure's choice and needs owner confirmation.
- The activation must not read the store through the runtime connection, which is insert-only (`scripts/audit_store/store.py`); this module never writes to the live store directly, it appends its completion record through the passed `append` callable after activation, as `scripts/audit_store/retention.py:192` does.
- Refusal is the policy for a shape mismatch: a candidate whose `PRAGMA user_version` or fingerprint differs is refused, never migrated (`rules/persisted-schema-change.md`), matching the `schema_mismatch` state in `scripts/audit_store/identity.py:126` (pre-schema) and `scripts/audit_store/identity.py:167` (against the marker).
- The original file is kept, not deleted: rename-aside means the pre-restore file is moved to a sibling name in the same directory, so an unknown failure leaves both the activated candidate and the original present.
- The `replaced` state in `scripts/audit_store/identity.py:155` compares the file with the installation marker; after activation the marker must still describe the store, which is why the module does not create a marker for the restored file — the restored generation carries the same `store_uuid` as the live store by the validation rule.
- Manifest fields are the set pinned by row 14.
- Lineage is established through the manifest, not through the marker rule: `validate_candidate()` requires `source_store_path_hash` to equal sha256 of the live store path, which is what makes the candidate a generation of this store rather than a foreign file that happens to carry a matching identity row (owner decision of 2026-12-08).
- The module cannot stamp an identity, so an empty candidate — no `store_meta` table, or a table with no identity row — has nothing to compare and is refused at validation; automatic empty recreation is prohibited (REQ-007).
- The candidate is read through a connection that keeps the maintenance read grant without identity stamping. `MaintenanceStore` itself cannot be used because its `__init__` runs `verify_identity()` before the authorizer is installed, so the module uses `scripts/audit_store/maintenance_backup.py:open_granted()`, the granted connection shape, rather than restating it.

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
- `validate_candidate (new)`: read the manifest, compare `store_uuid`, `generation`, `user_version` and `schema_fingerprint` with the manifest values, confirm the manifest names a generation that exists in `config.backup_dir`, and confirm `source_store_path_hash` is sha256 of the live store path. A candidate without an identity row is refused here, so no later step can recreate an empty store.
- Refuse before any filesystem change when the maintenance socket accepts a connection (AC-5), and while a `-wal` sibling of the live store path exists.
- Rename the live store file to `<path>.pre-restore`, activate with `os.replace()`, then run `integrity.verify_all()` on the activated store.
- On a named verification failure, `os.replace()` the original back and report the rollback. On an unexpected failure, report the error with both paths and do not act further.

### Method
- One function per stage so a test can stop at each failure point: `validate_candidate()`, `refuse_live_writer()`, `rename_aside()`, `activate()`, `verify_activated()`, `rollback()`, and `run_restore(config, backup_id, append, socket_path)` that composes them and appends the record (owner decision of 2026-12-08). `run_restore()` takes no `MaintenanceRequest`, because `restore` is not a maintenance socket kind.

### Details
- Record fields: `op="restore"`, `backup_id` (the validated generation), `path_hash` (sha256 of the live store path through `carry_value()`), `rows_returned` the activated store's row count, `format` empty, `truncated` empty.
- The module never calls `verify_identity()`, on the candidate or on the activated file: the installation marker belongs to the live store's parent directory, and a restored generation carries the same `store_uuid` as the live store by the validation rule. The post-activation check is `integrity.verify_all()` plus the row count, nothing else.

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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-113337 | 20261208-113337 | Implemented as run_restore(config, backup_id, append, socket_path) (owner decision of 2026-12-08); the socket path is passed by the CLI to avoid an import cycle. Line refs corrected against current source: identity.py:126 and 167 for schema_mismatch, 155 for replaced, retention.py:192. MaintenanceStore cannot be used for the candidate read because its __init__ runs verify_identity(), so the module uses maintenance_backup.open_granted(). |
| 2 | Add or update tests per Validation plan | Completed | 20261208-113337 | 20261208-113337 | 12 cases pass: validation before any filesystem change, the live-writer refusal, activation as one atomic swap, rollback at a named verification failure, both files preserved on an unknown failure, and the record appended after activation. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261208-113337 | 20261208-113337 | Targeted run 12 passed; ruff, ruff format, mypy, bandit, check_docstrings and lint-imports clean. detect_stale_references.py reports new_target_exists, which is the completed-procedure state (Blocker Log). |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261208-113337 | 20261208-113337 | N/A: docs rows 26 and 28 are separate procedure documents in the plan's target-file table. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | Lineage cannot be established by the marker rule, because `verify_identity()` is prohibited on a candidate, so the module had no way to tell a generation of this store from a foreign file with a matching identity row. | Confirmed by the owner: lineage is the manifest's `source_store_path_hash` compared with sha256 of the live store path, and the post-activation check is `integrity.verify_all()` only. | 2026-12-08 |
| 1 | `run_restore()` had no defined signature, and a module-level socket-path constant would import `writer_server.py`, creating an import cycle. | Confirmed by the owner: `run_restore(config, backup_id, append, socket_path)`, the socket path passed by the CLI; `event_id` is a fresh `uuid4` because an offline run has no job id. | 2026-12-08 |
| 1 | The stale `-wal` sibling refusal is this procedure's choice, not a plan requirement. | Needs confirmation. A sidecar that belongs to the store being replaced can carry frames for it, so validation refuses before any filesystem change. | Needs confirmation |
| 3 | `detect_stale_references.py` reports `new_target_exists` for the target file. | Not a defect: the file was declared new by this procedure and now exists, which is the state a completed procedure is in. Recorded here rather than rewritten. | 2026-12-08 |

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
