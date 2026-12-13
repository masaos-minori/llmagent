## Goal
- Recognize a persisted duplicate inside the append: a duplicate `event_id` whose contract content matches the stored
  row returns the stored record hash, while a duplicate with different content keeps the refusal (REQ-002; AC-2).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `AuditStore.append` (lines 188-240) in `scripts/audit_store/store.py`, its `IntegrityError` handler, and one
  new exception class.
- Out of scope: the hash-chain computation, the stream-head update, DDL and schema version, the canonical serialization
  rules.

## Assumptions
- The store connection is owned by the worker thread, so the comparison must run inside `append` in the open
  transaction; a Writer-level lookup would run on a different thread (Plan D-2).
- The contract content is the `AuditEvent` fields except the four the store stamps: `recorded_at`, `event_seq`,
  `previous_hash`, `record_hash` (REQ-002). `details_json` is compared in canonical form, the same form the row is
  stored in.
- Reading the stored row inside the transaction is safe: `BEGIN IMMEDIATE` already holds the write lock, and the read
  is by the primary key at `scripts/audit_store/ddl.py` line 26.
- The persisted duplicate must not advance the head. The head upsert runs after the insert, so a duplicate never
  reaches it, and the existing `except Exception` handler rolls the transaction back (AC-2 asserts the head is
  unchanged).

## Design decisions
- Raise a subclass of `AuditStoreError` carrying the stored hash, so every handler that catches `AuditStoreError`
  keeps working while the Writer can tell a persisted duplicate from a refusal. Name: `AuditPersistedDuplicateError` (new)
  (new), following the module's existing error naming.
- Keep the refusal path for a content mismatch unchanged, since a reused `event_id` with different content is a defect,
  not a resend.

## Alternatives considered
- Returning the hash from `append` without an exception: rejected, `append` already returns the hash, and a plain return
  from the `IntegrityError` handler would hide the fact that no row was written; the exception is what lets the Writer
  mark the reply as persisted.

## Implementation
### Target file
`scripts/audit_store/store.py`

### Procedure
- Add `class AuditPersistedDuplicateError(AuditStoreError)` (new) with the existing exception classes, carrying the
  stored record hash as an attribute.
- In the `IntegrityError` handler of `append`, before raising the refusal: read the stored row by `event_id` inside the
  open transaction, compare the contract fields except `recorded_at`, `event_seq`, `previous_hash`, and `record_hash`
  with the incoming event, with `details_json` compared as canonical text, and raise `AuditPersistedDuplicateError` (new)
  (new) carrying the stored `record_hash` on a match; keep `AuditStoreError` on a mismatch.
- Do not add a head write on the match path: the handler raises before the existing head upsert runs, so the head is
  not advanced by a duplicate, and the transaction rolls back with nothing written.
- Extract the comparison as `_stored_content_matches` (new), a module-level helper that takes the stored row and the
  event, so `append` does not grow.

### Method
- Read the stored row with a single statement by the primary key; no second transaction, no `ORDER BY`.
- Keep the hash recomputation out of the match path: the stored `record_hash` is returned as it is.

### Details
- Module size 10291 B plus a small helper: no size-gate risk.
- No DDL, schema version, or migration change (`rules/persisted-schema-change.md`).

## Compatibility considerations
- `tests/audit_store/test_store.py` (row 4) covers the three cases; the existing refusal test at lines 150-160 stays
  valid because a different-content duplicate still raises `AuditStoreError`.
- The Writer (row 5) is the only caller that distinguishes the new exception, so row 3 and row 5 land together.
- `scripts/audit_store/retention.py` reads stored rows through the same table; the match path writes nothing, so
  retention and the hash chain are unaffected.

## Security considerations
- No new boundary: the read is inside the store's own single write path, by the primary key, with a bound parameter.

## Rollback considerations
- Revert the commit; the module holds no state of its own. A store written while the behavior was active keeps its
  rows, since the match path never wrote one.

## Validation plan
- `uv run pytest tests/audit_store/test_store.py -v` with the tests from row 4
- `uv run pytest tests/audit_store tests/integration -k audit -q`
- `uv run ruff format --check scripts/audit_store/store.py`, `uv run ruff check scripts/audit_store/store.py`,
  `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`,
  `uv run bandit -r scripts/ -c pyproject.toml -ll`

## Completion criteria
- A duplicate `event_id` with identical content returns the stored record hash with no second row and no head change;
  a duplicate with different content is refused with `AuditStoreError`.

## Out of Scope
- Acknowledging a persisted duplicate at critical capacity (UNK-02, left as a clean refusal).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the exception class and the content comparison in the duplicate handler | Completed | — | 20261213-123251 | Files: scripts/audit_store/store.py; stale check clean; row read via cursor.description because the connection has no row_factory (pinned test asserts head tuple equality, so row_factory cannot be set globally); AuditPersistedDuplicateError carries record_hash; _stored_content_matches module-level helper |
| 2 | Add or update tests per Validation plan (row 4) | Completed | 20261213-123251 | 20261213-123534 | tests landed in cycle 04; 16 passed in this module |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261213-123251 | 20261213-123534 | gates pass (ruff format/check, mypy 515 files, lint-imports 10 kept, bandit unchanged Medium 8/High 35, module size ALL OK); existing refusal test still passes via the subclass; full suite runs once at end of batch. Steps 5-6 N/A: no documentation row |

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
- **Requirement ID**: `REQ-002` (the persisted duplicate and the retained refusal)
- **Source issue**: issues/20261211-103015_auditack001_audit-append-uncertainty.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261212-182918_auditack001_audit-append-uncertainty.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-012527
- **Related target files**: `scripts/audit_store/store.py`
