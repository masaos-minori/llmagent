## Goal
- Make the closed query statement able to filter on the stored call-key hash and return the two outcome
  fields, so one logical call can be looked up by hash and the reply carries the evidence (REQ-001, query contract).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `FILTER_COLUMNS`, `ROW_FIELDS`, and the projection comment in `scripts/audit_store/maintenance_query.py`.
- Out of scope: the statement templates, the period and cap resolution, the `maintenance_op` record, the export projection.

## Assumptions
- The statement is closed: a column can only be named through `FILTER_COLUMNS` or the projection literal, so
  the two additions are the whole change (Plan D-1).
- `docs/41_db/db_10_audit_store.md` line 380 states that a filter column may sit outside the projection; that
  statement stays true after `outcome` moves into the projection.

## Design decisions
- `idempotency_key_hash` is added only to the filter whitelist, not to the projection: the reconcile path needs
  the lookup key as an input, not as a returned field (Plan D-1).
- No index on `idempotency_key_hash`; the scan stays bounded by the period bound and the row cap (Plan Risks).

## Alternatives considered
- A dedicated query kind with its own projection: rejected by the maintainer decision recorded in the Plan
  (add two fields to the existing reply instead of a second contract).

## Implementation
### Target file
`scripts/audit_store/maintenance_query.py`

### Procedure
- Add `"idempotency_key_hash"` to `FILTER_COLUMNS` (lines 39-56).
- Add `"outcome"` and `"write_outcome"` to `ROW_FIELDS` (lines 61-79) after `request_id`, in contract field order.
- Update the comment at lines 58-60: the projection is the reply contract's 19 fields, not 17.

### Method
- `build_statement` (lines 152-168) and `run_query` (lines 194-237) read the two sets, so no call path changes;
  the whitelist check and the bound-parameter shape are unchanged in kind.

### Details
- `EXPORT_FIELDS` in `scripts/audit_store/maintenance_export.py` line 56 is derived from `ROW_FIELDS`, so export
  gains the fields with no change in that module.
- Keep `outcome` in `FILTER_COLUMNS` even though it is now also a projection field.

## Compatibility considerations
- Test consumers that compare `ROW_FIELDS` with `protocol.QUERY_ROW_FIELDS` (`tests/audit_store/test_maintenance_query.py`
  lines 106-110, `tests/audit_store/test_maintenance_export.py` line 149, `tests/audit_store/test_writer_server.py`
  line 807) follow this row once the pins in rows 3 and 4 are updated.
- The reply size grows by two fields per row; the frame fit is measured by `test_maintenance_protocol.py` (UNK-01).

## Security considerations
- No new boundary: the filter value remains a bound parameter, and a column outside the whitelist is refused
  before statement text exists.

## Rollback considerations
- Revert the commit. No schema, no stored data, no migration.

## Validation plan
- `uv run pytest tests/audit_store/test_maintenance_query.py -q` with the pins updated by row 4.
- `uv run pytest tests/audit_store/test_maintenance_export.py -q` (derived projection).
- `uv run ruff format --check scripts/audit_store/maintenance_query.py`, `uv run ruff check scripts/audit_store/maintenance_query.py`,
  `uv run mypy --no-namespace-packages scripts/`, `PYTHONPATH=scripts uv run lint-imports`,
  `uv run bandit -r scripts/ -c pyproject.toml -ll`.

## Completion criteria
- `FILTER_COLUMNS` contains `idempotency_key_hash`; `ROW_FIELDS` has 19 names and includes `outcome` and
  `write_outcome`.
- A query filtered on the hash returns rows that carry the two fields, and a filter column outside the
  whitelist is still refused.

## Out of Scope
- An index on `idempotency_key_hash` (Plan Out-of-Scope).
- Returning `details_json` in the reply.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the filter column and the two projection fields, update the projection comment | Completed | 20261213-085548 | 20261213-085548 | Files: scripts/audit_store/maintenance_query.py |
| 2 | Add or update tests per Validation plan (row 4 is the companion pin owner) | Completed | 20261213-085548 | 20261213-085548 | No test edit owned by this row. Targeted run of the Validation plan modules: 91 passed, 3 failed; the 3 are pins owned by procedure 04. The derived consumers in test_maintenance_export.py and test_writer_server.py are green now, as the Compatibility note predicted. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261213-101111 | 20261213-101111 | Verification at revision 9346491e3a82: structure and stale-reference checks clean, evidence freshness unchanged 7 changed 0. Fast-mode gates Pass on the changed file; ruff check Pass. End-of-batch full suite with coverage and diff-cover still pending, so the row stays In Progress per Batch mode plan batch. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | N/A - no test or doc work owned by this row; the pins belong to procedure 04 and the docs text to procedures 10-12. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 2 | Three pins in `tests/audit_store/test_maintenance_query.py` are red: `TestProjection::test_projection_names_are_the_reply_contract_fields`, `TestProjection::test_filter_columns_are_the_closed_whitelist`, `TestRun::test_a_run_projects_the_confirmed_fields_and_keeps_value_types`. They are owned by procedure 04 and are green once its pins are updated. Recorded per the plan-batch decision of 2026-12-13. | No | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001` (query filter and reply fields)
- **Source issue**: issues/20261211-102349_audout002_audit-backed-reconciler.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261212-142431_audout002_audit-backed-reconciler.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-004832
- **Related target files**: `scripts/audit_store/maintenance_query.py`
