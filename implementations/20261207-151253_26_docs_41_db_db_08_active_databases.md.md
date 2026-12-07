## Goal
- Record in the store inventory that the audit store's rows leave the store through operator retention, and that a second connection and socket serve maintenance, so the inventory row matches the enforced behavior (REQ-009, AC-9).

## Scope
**Release unit**: N/A: not part of a release unit

- `docs/41_db/db_08_active_databases.md`: the audit entry's `Lifecycle` and `Permissions` lines. The Owner, Config source, Schema authority, Recovery classification, Role and Status lines are not changed.

## Assumptions
- English is the document language here, per `rules/skill-runtime.md` Output language.
- The inventory row does not list tables, so the new table is not named here; the shape stays owned by `scripts/audit_store/ddl.py` and described in [db_10](db_10_audit_store.md).
- The `Recovery classification` line stays as it is: retention is not a backup or restore path, and the Recovery Policy Matrix entry is owned by [ADR-008](../10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md).

## Design decisions
- Two lines only, in the inventory's line style, with links to [db_10](db_10_audit_store.md) for the mechanism rather than restating it: the inventory records what the store is, the architecture document records how it works.
- `Lifecycle` gains the retention fact as an operator action, not as a scheduled process, because nothing schedules retention today.
- `Permissions` records that deletion capability exists only on the maintenance connection, which is the boundary AC-1 proves.

## Alternatives considered
- Add a `Retention` line to the inventory entry: rejected, the inventory's field set is fixed by `tools/check_docs_consistency.py`'s inventory checks, and the mechanism belongs in the architecture document.

## Implementation
### Target file
`docs/41_db/db_08_active_databases.md`
### Procedure
- `Lifecycle` line for `audit.sqlite`: keep the creation and refused-state sentences, and add that rows are removed only by an operator-run retention command within the configured window, with what was removed recorded by the per-stream anchor in [db_10](db_10_audit_store.md).
- `Permissions` line: keep the existing statement that file-permission separation is a convention plus the enforced no-SQL API, and add that `DELETE` is granted only on the maintenance connection and to peers on its own allow-list, so an append-capable peer cannot delete.
- Leave the `NC-004` reference in place; nothing here resolves it.
### Method
- Prose edits within the existing bullet lines; no new bullet is added, so the inventory structure the docs checker reads does not change.
### Details
- The single write owner sentence stays: the Writer remains the only write owner, and the maintenance connection is the same process.

## Compatibility considerations
- `uv run python tools/check_docs_consistency.py --domain db` must pass, including the cross-reference checks that link `db_10`.
- `tools/check_db_separation.py`'s config-key scan is unaffected: no path key is added.

## Security considerations
- `N/A: documentation only.`

## Rollback considerations
- Revert the commit; the two lines return to their previous wording.

## Validation plan
- `uv run python tools/check_docs_consistency.py --domain db` — passes.
- `uv run python tools/run_validation_gates.py` for the changed path.

## Completion criteria
- The audit entry states operator retention with the anchor as the record of removal, and the maintenance connection as the only DELETE path, and the db-domain check passes (AC-9).

## Out of Scope
- The architecture document's sections, the capacity and health mapping, and the recovery matrix.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update the Lifecycle and Permissions lines | Pending | — | — | |
| 2 | Run the db-domain docs check and the validation gates | Pending | — | — | |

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
- **Requirement ID**: `REQ-009` (the store inventory records retention and the maintenance socket)
- **Source issue**: `issues/20261207-100130_auditops001_audit-retention-integrity.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-112218_auditops001_audit-retention-integrity.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-151253
- **Related target files**: `docs/41_db/db_08_active_databases.md`, `docs/41_db/db_10_audit_store.md`
