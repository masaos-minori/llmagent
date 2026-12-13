## Goal
- Cover the new resolve module: one linked record for an existing operation, refusal with no append for an unknown
  operation, the hash chain after a resolution, and the purge interaction (REQ-003, REQ-005; AC-2, AC-3, AC-4).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `tests/audit_store/test_maintenance_resolve.py` (new).

## Assumptions
- Follow the pattern of `tests/audit_store/test_maintenance_query.py` lines 1-45: an isolated store in `workdir`, the
  recorded `EMITTED` list standing in for the runtime append path, and the granted maintenance connection rather than
  a socket.
- The purge assertion needs the retention path, so the test calls `retention.run_purge` on the same connection
  rather than mocking the protection decision.

## Design decisions
- Assert the record's fields, not its `details_json` text: the link key is checked as a key of the dict, so a rename
  in `scripts/audit_store/events.py` is caught by both documents.
- Keep the refusal test free of any append: assert the recorded list stays empty after the refused call.

## Alternatives considered
- N/A: this row only adds tests for row 3.

## Implementation
### Target file
`tests/audit_store/test_maintenance_resolve.py` (new)

### Procedure
- Module docstring in the same shape as the query test module, naming the requirement IDs.
- Fixtures: `_config`, `_store`, `_maintenance` reused in form from `tests/audit_store/test_maintenance_query.py`,
  and `_record(event)` that appends through the real store path so the chain fields are stamped.
- Tests:
  - `test_resolution_appends_one_linked_record` (new) — seed one operation, run `run_resolve`, assert one record with
    `event_type` `maintenance_op`, `op` `resolve`, `resolved_operation` (new) equal to the seeded `operation_id`, and
    empty `operation_id` and `idempotency_key_hash` (AC-2);
  - `test_unknown_operation_is_refused_and_appends_nothing` (new) — assert `ProtocolError` and that no record was written
    (AC-4);
  - `test_chain_verifies_after_a_resolution` (new) — call `scripts/audit_store/integrity.py` `verify_stream` after the
    append and assert no finding (AC-3);
  - `test_purge_after_a_resolution_still_protects_the_intent_record` (new) — seed an intent record with no completion,
    resolve it, run a purge past the retention period, and assert the intent row is reported blocked rather than
    deleted (AC-3);
  - `test_the_read_grant_covers_the_existence_check` (new) — run the check on the granted maintenance connection, so the
    grant is pinned rather than assumed (Plan Assumptions).
  - `test_the_original_records_are_unchanged` (new) — read the seeded row before and after and compare `record_hash` and
    `previous_hash` (AC-2).

### Method
- Assert values, not message text; the refusal assertion checks the exception type only.

### Details
- No socket, no running Writer; the module's append callable is the test's `_record`.

## Compatibility considerations
- Depends on rows 1 and 5 being in place (the link key and the `resolve` kind), so run it after those rows.

## Security considerations
- N/A: test-only change.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/audit_store/test_maintenance_resolve.py -v`
- `uv run pytest tests/integration/test_audit_maintenance_roundtrip.py -q`
- `uv run ruff format --check tests/audit_store/test_maintenance_resolve.py`, `uv run ruff check tests/audit_store/test_maintenance_resolve.py`,
  `uv run mypy tests/audit_store`
- `uv run diff-cover` against the 90% threshold of `rules/toolchain.md` section 7.

## Completion criteria
- Six tests pass: the append shape, the refusal, the chain, the purge protection, the read grant, and the unchanged
  original record.

## Out of Scope
- The Writer dispatch test (row 8) and the CLI tests (row 10).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create the module with the fixtures and the append/refusal tests | Completed | — | 20261213-104410 | Files: tests/audit_store/test_maintenance_resolve.py; stale check clean |
| 2 | Add the chain, purge, grant, and unchanged-record tests | Completed | — | 20261213-104410 | six tests, 6 passed; chain test uses verify_all and the record stays in the default maintenance stream as the query run record does; requests built as the dataclass because the resolve kind lands with row 5, so the cycle ran before row 5 (Compatibility says after; seq order decides) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261213-104410 | 20261213-113354 | 5 failed, all baselined in tools/known_test_failures_baseline.txt (tests/tools/test_legacy_memory_surface_inventory.py, owned by issues/done/20261127-085936_amem008_legacy-memory-removal.md, unrelated to this batch), 19630 passed, 10 skipped; diff-cover 100% on the batch diff (threshold 90) |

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
- **Requirement ID**: `REQ-003` (append and refusal), `REQ-005` (chain and purge behavior)
- **Source issue**: issues/20261211-102350_audout003_operator-resolution-audit-event.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261212-180559_audout003_operator-resolution-audit-event.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-010816
- **Related target files**: `tests/audit_store/test_maintenance_resolve.py`
