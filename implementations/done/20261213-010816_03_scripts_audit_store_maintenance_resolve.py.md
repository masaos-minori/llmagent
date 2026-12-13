## Goal
- Create the module that resolves one operation in the audit trail: one existence check on the maintenance
  connection, then exactly one `maintenance_op` record carrying the link, with the fields retention reads left
  empty (REQ-003, REQ-005; AC-2, AC-3, AC-4).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `scripts/audit_store/maintenance_resolve.py` (new).
- Out of scope: the protocol sets (row 5), the Writer branch (row 7), the CLI command (row 9).

## Assumptions
- The maintenance connection's read grant covers `audit_events`, because the query kind reads that table through
  the same connection (`scripts/audit_store/maintenance_store.py` read grant set); the existence check is pinned by
  a test in row 4.
- The record leaves `operation_id` and `idempotency_key_hash` empty, so retention's completion lookup
  (`scripts/audit_store/retention.py` lines 152-159) never sees it, and an intent record with no completion stays
  protected (`protected_row` at lines 118-135).
- A missing operation is a refusal through `ProtocolError`, which the maintenance path answers with the existing
  `bad_request` code; no new reply code is introduced.

## Design decisions
- The module owns the append, not the Writer: it takes the `append` callable, the same shape `run_query` takes, so
  the identity stamping and the hash chain stay in `scripts/audit_store/store.py`.
- The link key name comes from row 1 (`resolved_operation` (new)); the module writes it rather than defining it.

## Alternatives considered
- Reading the operation through `maintenance_query.run_query` with the hash filter: rejected, the decision names the
  `operation_id` column, and reusing the query path would make a resolution run look like a query run in its own
  record.

## Implementation
### Target file
`scripts/audit_store/maintenance_resolve.py` (new)

### Procedure
- Module docstring in the style of `scripts/audit_store/maintenance_query.py`: one write through the append path, no
  vocabulary of its own.
- `_SELECT_OPERATION` (new): `SELECT event_seq FROM audit_events WHERE operation_id = ? LIMIT 1`, the only
  statement text in the module.
- `ResolveResult` (new): the fields the reply needs — `run_id`, `operation_id`, `resolved`.
- `run_resolve` (new): `(conn, *, append, request, run_id) -> ResolveResult`.
- `def find_operation (new)`: run the fixed statement with the request's `operation_id` as a bound parameter.

### Method
- `run_resolve` (new) reads only `request.arguments["operation_id"]`; the value is never part of statement text.
- Refuse before appending: an empty result from the existence check raises `ProtocolError` naming the operation,
  and nothing is written.
- Append one `AuditEvent` with `event_type` `maintenance_op`, `outcome` `ok`, and `details_json` of `op` `resolve`
  and `resolved_operation` (new) set to the request's `operation_id`, each through `detail_value`; the event's
  `operation_id` and `idempotency_key_hash` stay the contract defaults (empty).
- Return `ResolveResult(resolved=1)` so the Writer builds the reply with the `resolved` field.

### Details
- No statement, table, or column name comes from the caller; no `ORDER BY` and no second query.
- Keep the module small (the size gate is 32768 B); one function per responsibility.
- Import only `audit_store.events` for `AuditEvent` and `detail_value`, and `audit_store.maintenance_protocol` for
  `ProtocolError`, matching the pattern in `scripts/audit_store/retention.py`.

## Compatibility considerations
- `tools/check_workitem_traceability.py` reads the Reference Files row for `scripts/audit_store/maintenance_store.py`
  (read grant) and `scripts/audit_store/integrity.py` (`verify_stream`); both are read-only, not modified.
- The audit-backed reconciler Plan filters on `idempotency_key_hash`, so a record with that field empty is never
  returned to it.

## Security considerations
- The append stays behind the maintenance socket boundary (mode 0600, uid allow-list); only an allow-listed uid can
  reach this module.
- The link value is an identifier already stored in the trail; no raw path, URL, or credential enters the details.

## Rollback considerations
- Revert the commit; the module has no persisted state of its own, and removing it removes the append path.

## Validation plan
- `uv run pytest tests/audit_store/test_maintenance_resolve.py -v` (row 4)
- `uv run ruff format --check scripts/audit_store/maintenance_resolve.py`, `uv run ruff check scripts/audit_store/maintenance_resolve.py`,
  `uv run mypy --no-namespace-packages scripts/`, `PYTHONPATH=scripts uv run lint-imports`,
  `uv run bandit -r scripts/ -c pyproject.toml -ll`
- `uv run radon cc -s -n C scripts/audit_store/maintenance_resolve.py` (no finding above B for a one-branch module)
- Measure the unindexed lookup on a store with a full period of rows and report it before any index is proposed
  (UNK-02); the run stays under the Writer's request timeout.

## Completion criteria
- A resolution of an existing operation appends exactly one `maintenance_op` record with `op` `resolve` and the link
  key, with `operation_id` and `idempotency_key_hash` empty; a request for an unknown operation appends nothing;
  the chain verifies and a purge after a resolution still protects the intent record.

## Out of Scope
- An index on `operation_id` (a schema change, Plan Out-of-Scope); a verdict or free-text field; refusing a second
  resolution of the same operation (UNK-01, follow the decision: each request appends one record).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create the module: statement, result, `find_operation` (new), `run_resolve` (new) | Completed | — | 20261213-113329 | new_target_exists report from detect_stale_references is expected after execution: the target declared new now exists; recorded here for the gate |
| 2 | Add or update tests per Validation plan (row 4 is its companion test module) | Completed | 20261213-103731 | 20261213-104410 | companion tests landed in cycle 04; 6 passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261213-103731 | 20261213-113354 | 5 failed, all baselined in tools/known_test_failures_baseline.txt (tests/tools/test_legacy_memory_surface_inventory.py, owned by issues/done/20261127-085936_amem008_legacy-memory-removal.md, unrelated to this batch), 19630 passed, 10 skipped; diff-cover 100% on the batch diff (threshold 90) |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 2 | Test module `tests/audit_store/test_maintenance_resolve.py` is owned by sibling procedure 04; the targeted run is deferred to cycle 04 under the approved plan-batch policy | Yes | 20261213-103830 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-003` (existence check and one-record append), `REQ-005` (no stored record changes)
- **Source issue**: issues/20261211-102350_audout003_operator-resolution-audit-event.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261212-180559_audout003_operator-resolution-audit-event.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-010816
- **Related target files**: `scripts/audit_store/maintenance_resolve.py`
