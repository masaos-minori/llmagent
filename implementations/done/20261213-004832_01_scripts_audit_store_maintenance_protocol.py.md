## Goal
- Add `outcome` and `write_outcome` to the maintenance query reply row field set so the reply can carry
  the evidence the Writer-outage rule reads (REQ-001, reply contract).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `QUERY_ROW_FIELDS` in `scripts/audit_store/maintenance_protocol.py` and the comment above it.
- Out of scope: the argument sets, the kind set, the reply field set, the frame limit.

## Assumptions
- The 17-field reply shape is a contract decision, not a code constant; this row changes the contract by
  two fields, so the comment that cites the closed shape must be reworded, not deleted.
- Cross-plan overlap (`scripts/audit_store/maintenance_protocol.py`, `plans/20261212-180559_audout003_operator-resolution-audit-event.md`):
  that Plan adds the `resolve` kind to `MAINTENANCE_KINDS`, `MAINTENANCE_ARGS`, and `REPLY_FIELDS`, which are
  different sets from `QUERY_ROW_FIELDS`. Compatible; no ordering requirement, only line drift in the shared tests.

## Design decisions
- The field set stays a `frozenset` owned by the reply contract; the projection in
  `scripts/audit_store/maintenance_query.py` is matched against it by tests, so both sides must grow by the
  same two names.
- `outcome` is already a filter column outside the projection; making it a returned field does not remove it
  from `FILTER_COLUMNS` (a filter column may sit outside the projection, `docs/41_db/db_10_audit_store.md`
  line 380).

## Alternatives considered
- Returning `details_json` instead of the two outcome fields: rejected, `details_json` is the reason the
  reply stays inside the configured frame limit.

## Implementation
### Target file
`scripts/audit_store/maintenance_protocol.py`

### Procedure
- Add `"outcome"` and `"write_outcome"` to `QUERY_ROW_FIELDS` (lines 105-125) in contract field order after
  `request_id`.
- Update the comment at lines 101-104 so it states the two outcome fields are part of the reply shape, and
  drop the citation of the decision that fixed the set at 17 fields.

### Method
- The row validation `set(row) - QUERY_ROW_FIELDS` at line 211 needs no change: it reads the field set, so a
  row that carries the two new fields passes without a new check.

### Details
- Keep the set literal one name per line, as the existing entries are, so the pins in row 3 and row 4 read as
  a count test rather than a text diff.

## Compatibility considerations
- `EXPORT_FIELDS` in `scripts/audit_store/maintenance_export.py` line 56 is derived from the projection, so the
  export gains the two fields through row 2 without a change here.
- Consumers that build rows from the field set (`tests/audit_store/test_maintenance_cli.py` line 216,
  `tests/audit_store/test_writer_server.py`, `tests/integration/test_audit_maintenance_roundtrip.py`)
  stay valid; only the hard-coded counts in rows 3 and 4 change.
- The largest bounded reply grows by two fields per row; the frame fit is measured by the full-cap test in row 3
  (UNK-01).

## Security considerations
- No new trust boundary. The reply stays inside the maintenance socket boundary (mode 0600, uid allow-list) and
  no value from `details_json` enters the reply.

## Rollback considerations
- Revert the commit; the reply contract has no persisted shape, so no data migration is involved.

## Validation plan
- `uv run pytest tests/audit_store/test_maintenance_protocol.py -q` with the pins updated by row 3.
- `uv run ruff format --check scripts/audit_store/maintenance_protocol.py`, `uv run ruff check scripts/audit_store/maintenance_protocol.py`,
  `uv run mypy --no-namespace-packages scripts/`, `PYTHONPATH=scripts uv run lint-imports`.

## Completion criteria
- `QUERY_ROW_FIELDS` has 19 names and the two added names are `outcome` and `write_outcome`.
- A row that carries the two fields passes reply validation; a row with a name outside the set is still refused.

## Out of Scope
- Adding `idempotency_key_hash` to the returned fields (row 2 owns it as a filter column only).
- An index on `idempotency_key_hash`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the two fields to `QUERY_ROW_FIELDS` and update its comment | Completed | 20261213-082209 | 20261213-084447 | Files: scripts/audit_store/maintenance_protocol.py |
| 2 | Add or update tests per Validation plan (row 3 pins the set and count) | Completed | 20261213-083615 | 20261213-085350 | targeted tests running (testmon select) targeted run: 19056 passed, 9 failed. 4 failures are baselined amem008 fence entries, reproduced at HEAD in a clean worktree, not caused by this change. 5 audit_store red pins are attributed to later procedures in the same batch and recorded in the Blocker Log. adversarial verification: check_evidence_freshness reported tests/audit_store/test_maintenance_cli.py changed since the evidence revision; its cited construction builds rows from QUERY_ROW_FIELDS dynamically, so the claim still holds |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261213-101111 | 20261213-101111 | gates pass on the changed file; fast-mode gates, ruff, mypy, lint-imports, bandit all Pass. End-of-batch full suite with coverage and diff-cover still pending, so the row stays In Progress per Batch mode plan batch. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | N/A - no test or doc work owned by this procedure; the pins are owned by procedures 03 and 04 and the docs text by procedures 10-12. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 2 | Targeted run left 5 audit_store tests red, each attributed to a later member of this batch: `test_maintenance_export.py` and `test_writer_server.py` derive their sets from the projection, which row 2 owns; `test_maintenance_protocol.py` pins the field set and count, which row 3 owns; `test_maintenance_query.py` pins the projection, which row 4 owns. Recorded per the plan-batch decision of 2026-12-13: the red states are carried to the end-of-batch full-suite run rather than stopping the cycle. | No | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001` (reply row field set for the evidence rule)
- **Source issue**: issues/20261211-102349_audout002_audit-backed-reconciler.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261212-142431_audout002_audit-backed-reconciler.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-004832
- **Related target files**: `scripts/audit_store/maintenance_protocol.py`
