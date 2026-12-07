## Goal
- Give retention its own connection to the audit store with an authorizer that permits deletion on the audit tables and nothing else, so the runtime connection stays insert-only (REQ-001, AC-1).

## Scope
**Release unit**: N/A: not part of a release unit

- The new module `scripts/audit_store/maintenance_store.py` (new): the connection, its authorizer, and the durability settings.
- `scripts/audit_store/store.py` is read-only for this row: its `_authorizer` and `_DENIED_ACTIONS` are not changed.

## Assumptions
- The action code constants in `scripts/audit_store/store.py` (for example `_AUTH_DELETE`, `_AUTH_SELECT`) are private to that module, so the maintenance authorizer defines its own code constants rather than importing private names; the values are the same SQLite action codes and a test compares them.
- The maintenance connection is opened by the Writer worker thread only, so the thread-bound connection rule of the Plan holds.

## Design decisions
- A separate module, not a flag on `AuditStore`: the runtime authorizer is the enforcement point of AC-5, and a second authorizer in the same class would make the append-only guarantee conditional on a parameter.
- Allow-list authorizer: `SELECT`, `INSERT`, `UPDATE` and `DELETE` are granted per table, everything else is denied. Denying by default means a future table is refused until it is named here.
- Grants exactly as the Plan states: `DELETE` on `audit_events`; `INSERT`, `UPDATE` and `DELETE` on `audit_retention_state`, the anchor table and `audit_legal_holds`; `INSERT` on `audit_events` and `audit_stream_heads` for the append path; transaction control statements pass through as they do in the runtime authorizer.
- Durability settings are read from `scripts/audit_store/store.py` (`BUSY_TIMEOUT_MS`) and applied as the same pragmas, so both connections behave the same way under contention.

## Alternatives considered
- Triggers that allow deletion on a named connection: rejected, `rules/coding.md` and the existing design put enforcement in code, not in schema objects.
- A single connection with a switchable authorizer: rejected, the runtime denial must hold even when maintenance is running (AC-1).

## Implementation
### Target file
`scripts/audit_store/maintenance_store.py` (new)
### Procedure
- Module docstring: what this connection may do, that it is the only connection with `DELETE`, and that the runtime authorizer is untouched.
- Action code constants for the actions the grants use, named the same as in `scripts/audit_store/store.py`.
- `MAINTENANCE_GRANTS` (new): action code to the set of tables it is granted on.
- `maintenance_authorizer` (new): the `set_authorizer` callback; returns 1 for anything not in the grant map.
- `MaintenanceStore` (new): opens the connection with `isolation_level=None`, runs `verify_identity` before the authorizer as `AuditStore` does, installs the authorizer, applies the pragmas, and closes.
- No statement builder and no raw SQL string constants beyond the pragmas.
### Method
- Import `audit_store.identity.verify_identity` and `audit_store.store.BUSY_TIMEOUT_MS`; the `.importlinter` contract holds because `audit_store` is a leaf that imports `shared` only and modules inside the package.
- The authorizer is a plain function of five arguments, the shape `set_authorizer` requires; the transaction pass-through branch mirrors the runtime authorizer, because CPython reports `BEGIN` and `COMMIT` under the `UPDATE` code.
### Details
- The connection is created once and held by the object; `close()` is the only release path.
- Identity verification runs before the authorizer is installed, matching the order in `AuditStore.__init__` so the creation stamp is not refused.

## Compatibility considerations
- `tools/check_db_separation.py` compares the canonical DDL against `TABLE_OWNERSHIP["audit"]`, so the new anchor table must also be added to that inventory. That file is not a target row of this Plan; recorded as a blocker in the Plan's Blocker Log.
- `tests/audit_store/test_store.py` already asserts the runtime denials; it must keep passing unchanged.

## Security considerations
- The grant map is the capability boundary: a peer outside the maintenance allow-list never reaches this connection, and a granted action on an unlisted table is refused.
- No statement text crosses this boundary: the caller passes typed arguments resolved by `scripts/audit_store/maintenance_protocol.py`.

## Rollback considerations
- Revert the commit; the module is new, so removal is one file deletion and no deployed store is affected.

## Validation plan
- `uv run pytest tests/audit_store/test_maintenance_store.py -q` — grants pass, every other action is refused, the runtime authorizer still denies `DELETE` and `UPDATE` on `audit_events`.
- `uv run ruff format`, `uv run ruff check`, `uv run mypy` on this file; `uv run bandit -r scripts/ -c pyproject.toml` reports no new finding.
- `uv run lint-imports` keeps the layer contract.

## Completion criteria
- The maintenance connection performs the granted actions and refuses everything else, the runtime connection refuses `DELETE` and `UPDATE`, and no statement string is built anywhere in this module (AC-1, AC-8).

## Out of Scope
- The purge algorithm, verification, the second listener, and the operator commands.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-07 | 2026-12-07 | Created the module: action-code constants, AUDIT_TABLES, _MUTABLE_TABLES, TRANSACTION_NAMES, MAINTENANCE_GRANTS, PASSTHROUGH_CODES, maintenance_authorizer, MaintenanceStore (open, identity property, connection property, close). Verification finding: the Assumptions row says the code values are the same as in store.py. They are not for DELETE and UPDATE. Measured on this build (CPython 3.13, SQLite 3.53.4) the callback reports DELETE as 9 and UPDATE as 23, one higher than store.py records (8 and 22); INSERT 18, PRAGMA 19, CREATE_TABLE 2, CREATE_INDEX 1, ALTER_TABLE 26 agree. store.py denies by set so the offset is harmless there, but an allow-list grant must use the reported values, so the module uses 9 and 23 and records the offset in its comment. The grant map holds no REINDEX entry: an ON CONFLICT DO UPDATE statement was measured to report INSERT, READ and UPDATE, so the UPDATE grant on the retention tables covers the anchor and counter upsert. |
| 2 | Add or update tests per Validation plan | Completed | 2026-12-07 | 2026-12-07 | Created tests/audit_store/test_maintenance_store.py, modelled on test_store.py: one accepted case per grant, refused cases (UPDATE on audit_events, a granted action on the unlisted store_meta, every DDL code), the runtime denial assertion, the pragma comparison, and an AST check that the module builds no statement string. The code-comparison test asserts only the codes that agree with store.py, per the finding above. 13 tests. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-07 | 2026-12-07 | ruff format/check pass; mypy clean on the new module; pytest 13 passed. lint-imports and bandit run once at the end of the batch. check_db_separation.py exits 0 (row 27 resolved the blocker). One test first listed ROLLBACK with the other grants and failed because no transaction was active; it now runs ROLLBACK after BEGIN. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | `tools/check_db_separation.py` `TABLE_OWNERSHIP["audit"]` does not list the anchor table, so the gate fails after the DDL row; the file is not a target row of this Plan. Resolution: resolved by the Plan's fallout row 27, whose procedure added `audit_retention_anchors` to the inventory before row 1; the checker exits 0 and its test suite passes. | Yes | 2026-12-07 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001` (maintenance connection with a DELETE-capable authorizer)
- **Source issue**: `issues/20261207-100130_auditops001_audit-retention-integrity.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-112218_auditops001_audit-retention-integrity.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-151253
- **Related target files**: `scripts/audit_store/maintenance_store.py`, `tests/audit_store/test_maintenance_store.py`

### Companion test files
- `tests/audit_store/test_maintenance_store.py` (new)
  - Procedure: model it on `tests/audit_store/test_store.py`; for each grant one accepted case and one refused case, and the runtime denial assertion copied from `test_store.py` so the unchanged authorizer is proven in the same run.
  - Validation: `uv run pytest tests/audit_store/test_maintenance_store.py -q` passes.
