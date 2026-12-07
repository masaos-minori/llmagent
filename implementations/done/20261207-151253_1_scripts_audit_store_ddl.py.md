## Goal
- Give the audit store a per-stream retention anchor and per-run retention counters in its canonical shape, so a purged prefix is provable from the store itself (REQ-005, per-stream anchor).

## Scope
**Release unit**: N/A: not part of a release unit

- `AUDIT_CANONICAL_DDL`, `AUDIT_USER_VERSION` and the module docstring of this file only.

## Assumptions
- No audit store is deployed on any host, so no migration step is written; an old-shape file is refused as `schema_mismatch` by `scripts/audit_store/identity.py` (Plan Background).
- New columns carry defaults, so no table rebuild and no NOT NULL migration is needed (`rules/persisted-schema-change.md` items 3 to 5).
- The Plan names the retention totals as facts, not as identifiers; the column names below are this procedure's choice and are the names the companion test pins.

## Design decisions
- The anchor is per stream, not one global number: chains are per stream (`UNIQUE (stream_id, event_seq)`, `audit_stream_heads` per stream), so `audit_retention_state.earliest_available_seq` cannot record a purged prefix. It is dropped.
- The run counters stay in `audit_retention_state` because they are store-level aggregates of the runs, not per-stream facts.
- `AUDIT_USER_VERSION` becomes 2. The value is stamped at creation only and any other value is refused, so the bump is the whole migration story.
- `audit_legal_holds` keeps its existing shape; the hold scope grammar (`all` or `stream:<stream_id>`) is a value, not a schema fact.

## Alternatives considered
- Keep `earliest_available_seq` and add the anchor table: rejected, two sources of truth for the same fact, and the counter would go stale after every prefix purge.
- Add an in-place migration: rejected, `rules/persisted-schema-change.md` and this repository's behavior — the audit store has no migration runner and a shape deviation is refused, never upgraded.

## Implementation
### Target file
`scripts/audit_store/ddl.py`
### Procedure
- `AUDIT_USER_VERSION`: 1 to 2 (line 22).
- `audit_retention_state`: drop `earliest_available_seq`; add `rows_deleted` (new), `rows_blocked` (new) and `batches_failed` (new), each `INTEGER NOT NULL DEFAULT 0`.
- Add the anchor table `audit_retention_anchors` (new), whose columns `stream_id` (new), `anchor_seq` (new) and `anchor_record_hash` (new) are the DDL text shown in Method.
- Keep `audit_events`, `audit_stream_heads`, `audit_legal_holds` and `store_meta` byte-identical, including the indexes.
- Update the docstring: six tables instead of five, the first stamped value becomes 2, and the sentence that defers the maintenance connection to this issue now points at the retention work rather than a future issue.

Corrected by Step 3a verification on 2026-12-07 (this document previously cited "the DDL text shown in Method" without stating it, and omitted the docstring's version sentence): the anchor table's `stream_id` is the primary key, matching `audit_stream_heads`, so one anchor row per stream. The docstring's "the first value is 1" sentence is stale after the bump and becomes 2, which is why the companion test's name `test_first_value_is_one` changes.
### Method
- The file is a string constant plus two module-level names read by `tools/check_db_separation.py` and `tools/generate_reference_table.py`; the change is a text edit inside `AUDIT_CANONICAL_DDL`, no symbol rename, so both gates keep working.
- The anchor table text is:

  ```sql
  CREATE TABLE IF NOT EXISTS audit_retention_anchors (
      stream_id            TEXT PRIMARY KEY,
      anchor_seq           INTEGER NOT NULL,
      anchor_record_hash   TEXT NOT NULL
  );
  ```

- Statement order in the constant: `audit_events`, its indexes, `audit_stream_heads`, `audit_retention_state`, the anchor table, `audit_legal_holds`, `store_meta` — the fingerprint is computed from the statement set, so adding a table changes it, which is expected.
- `tools/check_db_separation.py` checks the inventory in both directions, so the inventory name added by row 27 must land in the same change as this DDL; row 27's cycle runs first and its gate is re-run here.
### Details
- The INSERT-only guard `_ALLOWED_STATEMENT_PREFIXES` is not touched: deletion is enforced by the maintenance connection's authorizer (`scripts/audit_store/maintenance_store.py`), not by this file.
- `assert_insert_only_script` still refuses every non-INSERT statement in a post-creation script; the anchor table does not change that, because the guard is statement-prefix based.

## Compatibility considerations
- `registry/manifests/db_schema_versions.yaml` is generated from this file, so it must be regenerated in the same change (the Plan's row 3).
- `tests/audit_store/test_identity.py` pins the version; the companion of this row is `tests/audit_store/test_ddl.py`, and the version pin in the identity test is its own Plan row.
- `docs/41_db/db_10_audit_store.md` and `docs/41_db/db_08_active_databases.md` record the canonical shape; their rows are separate Plan rows.

## Security considerations
- No new access path: the shape change alone grants no write capability. Deletion capability comes from the maintenance authorizer, not from these tables.

## Rollback considerations
- Revert the commit. No deployed store exists, so no data rollback is required; a store created with the new shape is refused by an old-version check, which is the same refuse-not-upgrade behavior.

## Validation plan
- `uv run pytest tests/audit_store/test_ddl.py -q` — six tables, the new anchor table, the counters with defaults, version 2.
- `uv run python tools/generate_reference_table.py --check` — no manifest drift.
- `uv run ruff format`, `uv run ruff check`, `uv run mypy` on this file.

## Completion criteria
- The canonical DDL states exactly the six audit tables with the anchor table and the counters, `AUDIT_USER_VERSION` is 2, the manifest agrees, and the docs rows that describe the shape are updated by their own procedures.

## Out of Scope
- The maintenance connection, the purge algorithm, verification, the operator commands, and the new event type `retention_purged` (new) — other rows of this Plan.
- Migration or upgrade of an existing store.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-07 | 2026-12-07 | AUDIT_USER_VERSION 1 to 2; audit_retention_state gains rows_deleted/rows_blocked/batches_failed with DEFAULT 0 and drops earliest_available_seq; audit_retention_anchors added after audit_retention_state; docstring states six tables and value 2. |
| 2 | Add or update tests per Validation plan | Completed | 2026-12-07 | 2026-12-07 | test_first_value_is_one renamed to test_first_value_is_two; the module docstring says six tables; added test_anchor_is_one_row_per_stream_with_its_record_hash and test_retention_counters_start_at_zero_by_default. FIVE_TABLES renamed SIX_TABLES: the companion test procedure named only the test, not the constant, and was corrected on 2026-12-07. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-07 | 2026-12-07 | ruff format/check and mypy pass; pytest tests/audit_store/test_ddl.py 13 passed; generate_reference_table --check no drift; check_db_separation.py exit 0 with row 27's inventory name. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Docs rows 25 and 26 are separate Plan rows. |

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
- **Requirement ID**: `REQ-005` (canonical shape gains the per-stream anchor and the revised retention state)
- **Source issue**: `issues/20261207-100130_auditops001_audit-retention-integrity.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-112218_auditops001_audit-retention-integrity.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-151253
- **Related target files**: `scripts/audit_store/ddl.py`, `tests/audit_store/test_ddl.py`

### Companion test files
- `tests/audit_store/test_ddl.py`
  - Procedure: `test_first_value_is_one` pins `AUDIT_USER_VERSION == 2` and the read-back at line 96, and its name becomes `test_first_value_is_two` because the first stamped value is now 2; `test_ddl_builds_exactly_the_five_tables` becomes six tables and gains the anchor table and the three counters with their defaults; the module docstring and the `FIVE_TABLES` constant follow the same wording change.
  - Validation: `uv run pytest tests/audit_store/test_ddl.py -q` passes with the new shape.
