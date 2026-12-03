## Goal
- Create the append-only store connection: `append(event)` as the only write path, with durability pragmas, `BEGIN IMMEDIATE`, a runtime authorizer, duplicate rejection, atomic stream-head and sequence allocation, and the hash chain (REQ-006 pragmas, REQ-007 append-only, REQ-008 sequencing and chain; AC-4, AC-5, AC-6).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- `scripts/db/helper.py` applies `PRAGMA synchronous=NORMAL` (lines 44-70, 335) and provides no append-only, identity, or sequencing behavior, so the audit store uses a dedicated `sqlite3` connection and does not reuse the helper's write path.
- `stream_id` is one stream per `service_instance_id` per the Plan's recorded assumption pending UNK-02.
- Unit tests use a temporary database, consistent with the production-database isolation tests.

## Design decisions
- Durability: WAL, `synchronous=FULL`, `foreign_keys=ON`, bounded `busy_timeout`; `synchronous=FULL` is deliberate because committed audit events must survive a crash before acknowledgment (AC-4).
- The runtime connection carries `sqlite3.Connection.set_authorizer` denying `DELETE`, `UPDATE`, and DDL; the DDL alone cannot enforce append-only, so the authorizer is the enforcement point (AC-5).

## Alternatives considered
- Reusing `SQLiteHelper` with post-connection pragma overrides: rejected, the helper's write path has no identity check and its `synchronous=NORMAL` policy is the behavior this store must not inherit.

## Implementation
### Target file
`scripts/audit_store/store.py` (new)

### Procedure
- Define `AuditStore` (new) opening a dedicated connection with the pragmas above and the authorizer.
- Implement `append(event (new))`: `BEGIN IMMEDIATE`; insert into `audit_events`; read `audit_stream_heads` for `stream_id`, increment, and update the head in the same transaction; compute `record_hash = SHA-256(canonical_json(event without record_hash) || previous_hash)` with `orjson` `OPT_SORT_KEYS`.
- Reject a duplicate `event_id`, a stream-sequence conflict, and any event failing `validate_event` (procedure 2).

### Method
- The identity check from `scripts/audit_store/identity.py` (procedure 4) runs on open before any statement; the insert and the head update share one transaction so the sequence is never ahead of the row.

### Details
- Committed events remain visible after the connection is reopened without a clean close (AC-6); the chain is recomputable from the stored rows with the fixed canonical serialization.

## Compatibility considerations
- No consumer exists yet; plan 003's client module will wrap this module. The single write owner rule (ADR-018 INV-01) constrains later issues, not this row.

## Security considerations
- The authorizer denies arbitrary SQL on the runtime connection; the maintenance connection for retention (issue 005) is out of scope and must not share this connection.

## Rollback considerations
- N/A: revert the commit; no persisted store exists yet.

## Validation plan
- `uv run pytest tests/audit_store/test_store.py (new) -q`: pragmas applied; authorizer denies `UPDATE`/`DELETE`/DDL; duplicate and sequence conflict rejected; insert and stream-head update atomic; visible after reopen (AC-4, AC-5, AC-6).

## Completion criteria
- The store accepts only validated appends, refuses writes the authorizer denies, and keeps `event_seq` (new) and the hash chain consistent across crashes and reconnects.

## Out of Scope
- IPC, queue, shutdown, and multi-client integration tests (Unit B, issue 002's own test scope note).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create `scripts/audit_store/store.py` per Procedure/Method/Details | Completed | 20261203-131141 | 20261203-131141 | Files: scripts/audit_store/store.py. AuditStore with WAL/synchronous=FULL/foreign_keys/busy_timeout, set_authorizer, append with BEGIN IMMEDIATE, stream-head allocation, SHA-256 chain (recompute_from_stored_row for the recomputability check). |
| 2 | Add `tests/audit_store/test_store.py` per Validation plan | Completed | 20261203-131141 | 20261203-131141 | tests/audit_store/test_store.py created (companion). Fixes: authorizer codes are ints (CPython reports BEGIN/COMMIT/ROLLBACK under UPDATE and ON CONFLICT DO UPDATE under REINDEX; PRAGMA is connection policy), denial raises sqlite3.DatabaseError not OperationalError, details_json stored as canonical TEXT, record_hash carried in the row, instance-level patch point for the atomicity test. Final run 54 passed across tests/audit_store/. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261203-140017 | 20261203-140017 | Batch member row completed by the end-of-batch run. Step 3e pass: ruff, mypy, bandit (-ll, no findings after making the INSERT statement literal), lint-imports 9 KEPT, gates pass (stale-detector Fail is the new_target_exists artifact for targets created by this batch). | End-of-batch full suite: 17615 passed, 4 skipped in 257.89s (tests/, -n logical, --cov=scripts, -m 'not integration and not production_paths_allowed and not repo_scan'). Diff coverage against master 98% (263 lines, 4 missing) >= 90. run_validation_gates.py fast mode: all gates Pass; detect_stale_references Fail only as the new_target_exists artifact for targets this batch created. |
| 4 | No documentation change; guarantees are recorded in procedure 12 | N/A | 20261203-131141 | — | N/A: no documentation change; guarantees are recorded in procedure 12. |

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
- **Requirement ID**: REQ-006, REQ-007, REQ-008 (append-only store, pragmas, sequencing, hash chain)
- **Source issue**: `issues/20261201-182227_auditsql002_audit-event-store-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-072812_auditsql002_audit-event-store-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-103937
- **Related target files**: `scripts/audit_store/store.py`
