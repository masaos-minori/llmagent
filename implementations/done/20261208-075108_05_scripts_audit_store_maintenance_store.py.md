## Goal
- Give the maintenance connection a read grant on `store_meta` so a backup generation's identity row can be read through the granted connection (REQ-006; AC-2, AC-5).

## Scope
**Release unit**: N/A: not part of a release unit

- `scripts/audit_store/maintenance_store.py`: the read entry of `MAINTENANCE_GRANTS`. `AUDIT_TABLES`, the other action grants, the passthrough codes, the pragmas and `MaintenanceStore` are not changed.

## Assumptions
- Only the read grant changes: `store_meta` is not granted for INSERT, UPDATE or DELETE, so the store's identity row still cannot be written through the maintenance connection.
- The divergence with the executed retention Plan (id `auditops001`), whose frozen statement is that READ is granted on `AUDIT_TABLES` only, is recorded by the Plan as `UNK-03` and is stated in `docs/41_db/db_10_audit_store.md` (docs row 26); a Frozen Plan cannot be amended, so this row is a divergence, not a correction.
- The identity stamp is read before the authorizer is installed at `scripts/audit_store/maintenance_store.py:106-109`; the new grant is for reading a copy's row after the authorizer is in place, not for the stamp path.
- Cross-plan overlap: this file is owned by `auditops001`; re-read it before editing.

## Design decisions
- The read grant is a separate named set (`IDENTITY_READ_TABLES (new)`) rather than adding `store_meta` to `AUDIT_TABLES`, because `AUDIT_TABLES` is the audit-table boundary the existing pin asserts and the comment at `scripts/audit_store/maintenance_store.py:46-47` explains.
- The comment at `scripts/audit_store/maintenance_store.py:46-47` must be rewritten in the same change: it currently states that `store_meta` is not listed, which stops being true for the read action.

## Alternatives considered
- Verifying a backup without a grant by comparing only the schema fingerprint: rejected by REQ-006, which names `store_uuid`, `generation`, `PRAGMA user_version` and the fingerprint.
- Running the copy verification on the runtime connection: rejected, the runtime connection is insert-only (`scripts/audit_store/store.py`) and is owned by the worker's append path.

## Implementation
### Target file
`scripts/audit_store/maintenance_store.py`

### Procedure
- Define `IDENTITY_READ_TABLES = AUDIT_TABLES | {"store_meta"}` beside `_MUTABLE_TABLES` at `scripts/audit_store/maintenance_store.py:58-62`.
- Change the `AUTH_READ` entry of `MAINTENANCE_GRANTS` at `scripts/audit_store/maintenance_store.py:71` from `AUDIT_TABLES` to `IDENTITY_READ_TABLES` (new); leave `AUTH_INSERT`, `AUTH_UPDATE` and `AUTH_DELETE` as they are.
- Rewrite the comment block at `scripts/audit_store/maintenance_store.py:46-47` to state that `store_meta` is granted for read only, and that the stamp is still read before the authorizer is installed.

### Method
- No change to `maintenance_authorizer()`: it resolves the action code against `MAINTENANCE_GRANTS`, so the widened read entry is the whole change.

### Details
- The probe of 2026-12-08 (`sqlite3` 3.53.4) shows `Connection.backup()` issues no authorizer callback, so the grant is needed only on the connection that reads the copy, which is this connection.

### Companion test files
- `tests/audit_store/test_maintenance_store.py`
  - Procedure: replace the pin at `tests/audit_store/test_maintenance_store.py:40` that asserts `store_meta` is not granted with a case that asserts read is granted on `store_meta` and that INSERT, UPDATE and DELETE on it are refused; keep the audit-table pin at `tests/audit_store/test_maintenance_store.py:31`.
  - Validation: `uv run pytest tests/audit_store/test_maintenance_store.py -q`.

## Compatibility considerations
- `tests/audit_store/test_maintenance_store.py:40` is the pin this change replaces; the docs statement that names `AUDIT_TABLES` only is rewritten by docs row 26.

## Security considerations
- The grant widens read only, on one table, for the maintenance connection: the runtime connection's insert-only boundary is unchanged, and no DDL code is granted.

## Rollback considerations
- Revert the commit; no persisted state is affected.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `scripts/audit_store/maintenance_store.py` | Unit | `uv run pytest tests/audit_store/test_maintenance_store.py -q` | Read on `store_meta` is granted, the other actions on it are refused |
| All changed Python files | Static | `uv run ruff format`, `uv run ruff check`, `uv run mypy`, `uv run lint-imports` | No new finding |

## Completion criteria
- A read of `store_meta` through `MaintenanceStore` succeeds, a write to it is refused, the audit-table grant is unchanged, and the rewritten comment matches the code.

## Out of Scope
- The copy verification itself (row 14) and the marker rule, which stays the authority for the live store only.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-101040 | 20261208-101040 | Verified against current source: AUDIT_TABLES and the comment block match the procedure; IDENTITY_READ_TABLES added, AUTH_READ entry widened. Divergence from auditops001 already recorded in the plan Blocker Log. |
| 2 | Add or update tests per Validation plan | Completed | 20261208-101040 | 20261208-101040 | 15 targeted tests pass. Pin at line 40 replaced: store_meta read granted, INSERT/UPDATE/DELETE refused; audit-table pin kept. New authorizer case uses the real store_meta columns (id, store_uuid, generation, schema_fingerprint, created_epoch). |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261208-101040 | 20261208-101040 | gates pass; ruff and mypy clean; lint-imports kept; tests/audit_store/ 387 passed; end-of-batch full suite pending |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261208-101040 | 20261208-101040 | N/A: the docs statement naming AUDIT_TABLES only is rewritten by procedure 26 |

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
- **Requirement ID**: `REQ-006` (backup verification reads the copy's identity row through the maintenance connection)
- **Source issue**: issues/20261207-100130_auditops003_audit-backup-restore-query.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-065410_auditops003_audit-backup-restore-query.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-075108
- **Related target files**: `scripts/audit_store/maintenance_store.py`, `tests/audit_store/test_maintenance_store.py`
