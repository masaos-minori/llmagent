## Goal
- Cover the store's duplicate handling in both directions: identical content resolves to the stored hash with no new
  row, different content is still refused (REQ-002; AC-2).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the store test class holding `test_duplicate_event_id_is_rejected` (lines 150-160) in
  `tests/audit_store/test_store.py`, plus three new tests.
- Out of scope: the hash-chain tests, the head-advance tests, the validation tests.

## Assumptions
- The existing test is the only duplicate test and asserts the refusal, so it stays as the mismatch case and the new
  tests cover the match case; no existing assertion is changed.
- The head assertion pattern already exists in that test (reading `audit_stream_heads` directly), so the new
  assertion reuses it rather than adding a helper.

## Design decisions
- Step 3b correction (adversarial verification, 20261213): the match path signals the persisted duplicate through
  `AuditPersistedDuplicateError` (row 3, Plan D-2), so `append` does not return on that path. The assertion was
  rewritten to `pytest.raises(mod.AuditPersistedDuplicateError)` with `exc.record_hash` equal to the first append's
  hash; the row-count and head assertions stand as written.
- Assert the returned hash equals the hash returned by the first append, which is the observable form of "the stored
  hash" without reading the row twice.
- Assert the row count and the head in the same test, since both are the behavior the requirement names.

## Alternatives considered
- N/A: this row only adds tests for row 3.

## Implementation
### Target file
`tests/audit_store/test_store.py`

### Procedure
- Add `test_duplicate_with_identical_content_returns_the_stored_hash` (new) in the class that holds
  `test_duplicate_event_id_is_rejected`: append an event, append the same event again, assert the second call returns
  the same record hash, that the row count stays 1, and that the head's `last_event_seq` stays 1.
- Add `test_duplicate_with_different_content_is_refused` (new): append an event, append the same `event_id` with a
  different contract field, assert `AuditStoreError` naming the duplicate and that no row was added.
- Add `test_store_stamped_fields_do_not_make_a_content_difference` (new): append, then append the same content with a
  different `recorded_at`, assert the match path, since the four store-stamped fields are excluded from the comparison.

### Method
- Reuse the module's `_event` helper and the `tmp_path` fixture; no new fixture.
- Assert values, not message text beyond the existing duplicate wording.

### Details
- The tests use an isolated store per test, as the rest of the module does.

## Compatibility considerations
- Row 3 must land in the same commit; with the handler unchanged the match test fails.
- The existing refusal test must still pass, which is the check that the exception is a subclass.

## Security considerations
- N/A: test-only change.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/audit_store/test_store.py -v`
- `uv run pytest tests/audit_store tests/integration -k audit -q`
- `uv run ruff format --check tests/audit_store/test_store.py`, `uv run ruff check tests/audit_store/test_store.py`,
  `uv run mypy tests/audit_store`

## Completion criteria
- The three new tests pass and the existing refusal test still passes: identical content returns the stored hash with
  no second row and no head change, different content is refused.

## Out of Scope
- The Writer's acknowledgement of the match (row 6).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the match, mismatch, and stamped-field tests | Completed | — | 20261213-123534 | Files: tests/audit_store/test_store.py; stale check clean; three new tests in TestAppend |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261213-123534 | match-path assertions rewritten to pytest.raises(AuditPersistedDuplicateError) + exc.record_hash (Step 3b correction); 16 passed |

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
- **Requirement ID**: `REQ-002` (the duplicate content tests)
- **Source issue**: issues/20261211-103015_auditack001_audit-append-uncertainty.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261212-182918_auditack001_audit-append-uncertainty.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-012527
- **Related target files**: `tests/audit_store/test_store.py`
