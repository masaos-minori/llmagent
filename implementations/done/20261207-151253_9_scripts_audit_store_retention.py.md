## Goal
- Implement the retention purge so that it removes only a contiguous protected-stop prefix per stream, records the anchor and the counters in the same transaction, and leaves its own event behind (REQ-003, AC-3, AC-4).

## Scope
**Release unit**: N/A: not part of a release unit

- The new module `scripts/audit_store/retention.py` (new): the batch loop, the hold and incomplete-operation checks, the anchor and counter write, and the purge event.

## Assumptions
- An intent record is a `tool_exec` or `mcp_tool_exec` row with `outcome` `allowed` whose completion is a row in the same stream carrying `ok` or `error` with the same `idempotency_key_hash`, or `operation_id` when that is empty (owner convention of 2026-12-05, recorded in the Plan).
- A hold covers `all` or `stream:<stream_id>`; the scope grammar is the Plan's assumption and the only one the tests pin.
- The module receives the maintenance connection for deletion and a callable that appends through the runtime path, so the hash is computed by `scripts/audit_store/store.py` and not reimplemented here.
- The retention window and the batch size arrive as arguments from configuration, which row 15 defines; this module does not name the configuration keys, so the batch bound cannot be widened by a request.

## Design decisions
- The stop rule is first-match, not best-effort: the batch stops at the first protected row, so a protected row in the middle of a stream freezes that stream's prefix. This is what makes the anchor provable — the anchor is the last deleted row and every retained row after it is contiguous.
- Batch bound counts rows in total per run, not per stream, so one run cannot be dominated by a single large stream.
- Anchor and counters are written in the same `BEGIN IMMEDIATE` transaction as the deletes, so a crash leaves either the deletes and the anchor together or neither.
- The purge event is appended after the batch commits, through the normal append path, so its chain position is the one the store itself assigns.

## Alternatives considered
- Delete protected rows and record them in the anchor as exceptions: rejected, AC-3 requires protected rows to survive and verification to walk from a single anchor.
- Purge per stream in one unbounded statement: rejected, the configured batch size exists to bound the transaction and the lock.

## Implementation
### Target file
`scripts/audit_store/retention.py` (new)
### Procedure
- Module docstring: the prefix rule, the stop conditions, and the statement that this is the only code that deletes audit rows.
- `RetentionResult` (new): `stream_id`, `deleted`, `blocked`, `batches` as dataclass fields.
- `protected_row` (new): returns the reason a row cannot be deleted — hold coverage, an intent with no completion in the same stream, or `write_outcome` `outcome_unknown`.
- `run_purge` (new): for each stream with rows older than the configured retention window, walk from the anchor forward, delete the contiguous eligible rows up to the configured batch size, stop at the first protected row, write the anchor row, add to the totals in `audit_retention_state`, commit, then emit the event.
- `emit_purge_event` (new): builds the `retention_purged` event with the five registered detail keys and passes it to the append callable.
### Method
- Reads through `SELECT` on the maintenance connection; writes through the granted `DELETE` and the anchor and counter updates; no statement is built from a value, every statement is a fixed string with bound parameters.
- The hold lookup is one query per run against `audit_legal_holds`, not per row.
- The intent join is a query within the stream by `idempotency_key_hash`, falling back to `operation_id` when the hash is empty, mirroring `scripts/agent/tool_result_audit.py` `record_tool_intent`.
- `occurred_at` is compared numerically: the column is `REAL NOT NULL` and the contract field is a float, so the cutoff is the run start minus the retention window in seconds, with no timezone library introduced.
### Details
- A stream with no anchor row starts at sequence 1 with an empty previous hash; the new anchor is the last deleted `event_seq` and its stored `record_hash`.
- Counters are cumulative across runs; `batches_failed` is incremented only on a transaction error, and the error is re-raised as the module's typed error.
- The state row is not seeded at creation, so the counter write is an upsert on `id = 1` and the update clause must add to the stored value rather than replace it, otherwise a later batch erases the totals the earlier one recorded. `audit_retention_state` has no `batches_run` column (`rows_deleted`, `rows_blocked`, `batches_failed`, `legal_hold`, `last_retention_result`, `last_retention_at`), so `batches_run` exists only as the event detail key and as `RetentionResult.batches`.
- Amendment 2026-12-07 (owner decision, recorded in the Plan's Blocker Log and row 9): `create_hold` records one hold row and `release_hold` removes one by identifier, the write side of the table this module already reads. `created_at` is the shared ISO UTC stamp from `shared.json_utils.now_iso()`, so the stored text cannot drift from the format the rest of the repository writes; `release_hold` returns the number of rows it removed, which is 0 for an absent hold and is what the reply count carries. A duplicate identifier is refused as `RetentionError`: a hold is never silently replaced. The `legal_hold` flag column is not written by this path (owner decision of 2026-12-07): the hold rows are the source of truth for coverage, so the flag would be a copy that can go stale. The scope grammar is not re-checked here because `parse_maintenance_request` is the single validation point that already refuses a scope outside it.
- The module stamps no identity field: `stream_id`, `service`, and `actor_type` belong to the append path, so `stream_id` reaches the event only as a detail value.
- `blocked` counts rows that were eligible by age but stopped by a protection, so a run reports what it did not remove.

## Compatibility considerations
- `scripts/audit_store/store.py` is read-only here: `compute_record_hash`, `canonical_json` and the append path are used, not changed.
- The detail keys must match the `retention_purged` entry in `scripts/audit_store/events.py` (the row before this one), otherwise `validate_event` refuses the event.

## Security considerations
- No raw SQL surface: fixed statements with bound parameters only (AC-8).
- Deletion capability exists only through the maintenance connection's authorizer, so this module run on the runtime connection performs no deletes.

## Rollback considerations
- Revert the commit. No store is deployed, so no purged data exists; the purge is not scheduled automatically, so no process needs to be stopped.

## Validation plan
- `uv run pytest tests/audit_store/test_retention.py -q` — prefix-only deletion, batch bound, hold stop, intent-with-no-completion stop, `outcome_unknown` stop, anchor write, counters in one transaction, and the emitted event.
- `uv run ruff format`, `uv run ruff check`, `uv run mypy` on this file; `uv run bandit -r scripts/ -c pyproject.toml` reports no new finding.
- `uv run lint-imports` keeps the layer contract.

## Completion criteria
- A run deletes only a contiguous prefix after the anchor, stops at the first protected row, records the anchor and the counters together, and writes one `retention_purged` event per batch (AC-3, AC-4).

## Out of Scope
- The authorizer, verification, the second socket, the configuration keys, and the operator commands.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-07 | 2026-12-07 | Created scripts/audit_store/retention.py: RetentionResult, protected_row, run_purge, emit_purge_event, the fixed statements, and the typed RetentionError. Verification findings written into the procedure: (1) Method said occurred_at is compared as the stored text value. It is not: the column is REAL NOT NULL in scripts/audit_store/ddl.py and the contract field is float, so the comparison is numeric against run start minus retention_days * 86400. (2) Details only said "add to the totals", which assumes the state row exists. The DDL does not seed id = 1, so the counter write is an upsert, and the update clause must add to the stored value: the first version assigned excluded.* and a second batch erased the first batch totals. (3) audit_retention_state has no batches_run column, so batches_run is only the event detail key and RetentionResult.batches. (4) The module stamps no identity field; stream_id reaches the event as a detail value only, per the Assumptions row that identity is the append path. |
| 2 | Add or update tests per Validation plan | Completed | 2026-12-07 | 2026-12-07 | Created tests/audit_store/test_retention.py, modelled on tests/audit_store/test_store.py helpers. 16 tests: prefix-only deletion and the anchor, no-anchor start, a row inside the window, first-match stop at an interior protected row, intent with a completion, the operation_id fallback, outcome_unknown, holds with all and stream:<id>, the batch bound counted across the run, counters cumulative across runs and in one transaction, the event detail keys, the hand-over after commit, and the typed failure that leaves nothing deleted. The append callable is a recording stand-in because the identity fields are the append path; the batch-bound test fixture was changed to five rows per stream so the bound is reached inside the first stream as its comment states. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-07 | 2026-12-07 | ruff format and check pass; mypy clean on the module and on this test file; pytest 16 passed, tests/audit_store 234 passed. bandit on the module reports no finding, check_db_separation.py exits 0, check_test_taxonomy.py reports no findings. lint-imports runs once at the end of the batch. The test-file mypy scope note from procedure 2 still applies: CI mypy covers scripts/, tests/eventbus, tools, so this file is checked by hand. Counts before the amendment row below. |
| 4 | Execute the scope added by the Blocker Log row (create_hold, release_hold) | Completed | 2026-12-07 | 2026-12-07 | Added `_INSERT_HOLD`, `_DELETE_HOLD`, create_hold and release_hold to scripts/audit_store/retention.py, and the docstring paragraph that names this module as the write side of `audit_legal_holds` and states that the `legal_hold` flag is not written. Added 5 tests to tests/audit_store/test_retention.py (TestHoldWrite): the stored row read by the purge, the shared ISO stamp default, the duplicate refusal, release then the next run deletes, and release reporting 0 for an absent hold. ruff format and check pass, mypy clean on the module, bandit reports no finding on it; pytest 21 passed for this file. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | The Plan assigns the write side of legal holds to no target row: REQ-008 requires `hold` and `release`, this row reads `audit_legal_holds` for coverage, row 8 grants `INSERT` and `DELETE` on it, and no module writes it. `amend_plan.py` refuses this file because it is already a target row. Resolution: the owner decided on 2026-12-07 that `create_hold` and `release_hold` belong in this module, recorded by editing row 9's Change Responsibility in the Plan. | Yes | 2026-12-07 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-003` (bounded prefix retention), `REQ-008` (no raw SQL in the purge path)
- **Source issue**: `issues/20261207-100130_auditops001_audit-retention-integrity.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-112218_auditops001_audit-retention-integrity.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-151253
- **Related target files**: `scripts/audit_store/retention.py`, `tests/audit_store/test_retention.py`

### Companion test files
- `tests/audit_store/test_retention.py` (new)
  - Procedure: model it on `tests/audit_store/test_store.py` helpers that build valid events; cover a protected row in the middle of a stream, a batch boundary, a hold with `all` and `stream:<id>`, an intent with no completion, `outcome_unknown`, the anchor values after a run, the counters, and the emitted event's detail keys.
  - Validation: `uv run pytest tests/audit_store/test_retention.py -q` passes.
