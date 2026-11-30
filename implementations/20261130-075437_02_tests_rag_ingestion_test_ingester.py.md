## Goal

Add the empty-normalization stored-as-NULL group to `tests/rag/ingestion/test_ingester.py`, so the
storage half of ADR-009 INV-11 ("a sentence whose normalized text is empty keeps its original text in
`content` with `normalized_content = NULL`") is asserted through the real batch-insert path
(`REQ-004`).

## Scope
**Release unit**: N/A: not part of a release unit

Plan Phase 1 (Plan Execution Status Step 1, rows 1-3). Procedures 01-03 pass validation on their own;
the node id named here is cited by procedure 05 and re-counted by procedure 07 in the Phase 2 commit.

## Assumptions

- Line citations re-verified 2026-11-30 at `db652d4d4`: the canonical DDL block `_SCHEMA_SQL` starts at
  `:37` (its explanatory comment at `:34-36`) and the four `COALESCE` triggers are inside the block,
  `_FakeSQLiteHelper` `:99` with its `begin_immediate()` context manager at `:127`, `_make_db` `:147`,
  `test_null_normalized_content_stored_as_null` `:290`, and the
  `TransactionManager(fake_db, DocumentManager(...), DocumentStore(...))` construction precedent at
  `:1359-1363` with `_insert_chunks_batch` called inside `fake_db.begin_immediate()` at `:1365-1366`.
  Re-read them if another Plan lands first.
- `TestEmptyNormalizedContent` (new) does not exist yet (grep-verified 2026-11-30), and the existing
  `test_null_normalized_content_stored_as_null` proves only that `None` stays `None`.
- The conversion under test is `normalized_content or None` in
  `scripts/rag/ingestion/transaction_commit.py:127`; the module-level pair conversion is
  `scripts/rag/ingestion/chunk_japanese.py:77-79`. This Plan asserts the storage half only.
- The module's `_SCHEMA_SQL` reproduces the canonical rag DDL, including `CHECK (length(content) > 0)`,
  so the test exercises a real constraint rather than a stand-in.
- The module is 57132 B and test files are not size-gated (`tools/check_module_size.py` collects the
  scripts directory only).

## Design decisions

- Drive the real insert path, not a mock: build the `TransactionManager` the way `:1359-1363` already
  builds it and call `_insert_chunks_batch` inside `fake_db.begin_immediate()`, then read the row back
  from the same connection. AC-4 requires an `IS NULL` assertion against the canonical schema.
- `PreparedChunk` is the real dataclass (`scripts/rag/models_data.py:67-76`), constructed with
  `normalized_content=""` rather than `None`, which is the half no test covers today.

## Alternatives considered

- Assert at the mixin level (`TestEmptyNormalization` in `tests/rag/ingestion/test_chunk_splitter.py`
  already does the pair-level form): rejected, it proves the value becomes `None` in memory and never
  touches `chunks.normalized_content`.
- Route through the full `RagIngester` pipeline with a stubbed embedding client: rejected, it adds an
  embedding dependency without adding any INV-11 assertion.

## Implementation
### Target file
`tests/rag/ingestion/test_ingester.py`

### Procedure

1. Add `TestEmptyNormalizedContent` (new) with the single node
   `TestEmptyNormalizedContent::test_empty_normalized_content_stored_as_null`.
2. Inside it: `conn, fake_db = _make_db()`, insert one `documents` row and commit (the shape at
   `:292-299`), build one `PreparedChunk` with `content` set to non-empty Japanese text and
   `normalized_content` set to the empty string, then run the `TransactionManager` construction and
   `_insert_chunks_batch` call in the shape of `:1359-1366`.
3. Read the inserted row back from `conn` and assert `normalized_content IS NULL` by SQL test (not
   `== ""`) and that `content` equals the original text byte for byte.
4. Add a second assertion in the same test that the FTS row for that chunk is reachable through the
   `COALESCE` triggers, i.e. a `chunks_fts` match on a token of `content` returns the chunk, which is
   the behavior the NULL conversion exists to preserve.
5. Change no existing test, helper, or fixture in this file.

### Method

```text
# Shape to follow (test_insert_chunks_batch_propagates_integrity_error, :1346-1366):
#   conn, fake_db = _make_db()
#   ... INSERT INTO documents ... ; conn.commit()
#   prepared = PreparedChunk(doc_id=doc_id, chunk_index=0, content=<original ja text>,
#                            normalized_content="", chunk_type="chunk", source_file="page-0001.json",
#                            embedding_blob=b"\x00\x01")
#   tx_mgr = TransactionManager(fake_db, DocumentManager(fake_db),
#                               DocumentStore(fake_db, DocumentManager(fake_db)))
#   with fake_db.begin_immediate():
#       assert tx_mgr._insert_chunks_batch(fake_db, [prepared]) == 1
# Assertions (AC-4):
#   row = conn.execute("SELECT content, normalized_content FROM chunks").fetchone()
#   assert row[1] is None                       # stored as SQL NULL, not the empty string
#   assert row[0] == <original ja text>         # the original text is intact
#   assert len(conn.execute("SELECT * FROM chunks_fts WHERE chunks_fts MATCH ?", ...).fetchall()) == 1
```

### Details

- `PreparedChunk`, `TransactionManager`, `DocumentManager` and `DocumentStore` are already imported in this
  module (`:27-32`); no new import is needed.
- The `CHECK (length(content) > 0)` constraint means `content` must stay non-empty; do not attempt an
  empty-content case here, it belongs to a different contract.
- The test opens only `:memory:` through `_make_db()`; `tests/conftest.py:443` and `:479-515` reject
  any guarded production path.

## Compatibility considerations

- The cited node id becomes a matrix citation in procedure 05 and is counted by the pin procedure 07
  re-measures; it must carry no skip-family marker (`tools/check_adr_invariant_matrix.py:104-161`).
- The ADR-009 body row for INV-11 (procedure 04) cites this file only, without `::node`, because a
  `path.py::node` citation added to an ADR body is an ERROR in `tools/check_adr_preservation.py`
  (`_TEST_REF_RE` requires `::`).
- No `scripts/` file is touched, so `tools/check_module_size_baseline.txt` is unchanged.

## Security considerations

`N/A: test-only change against an in-memory fixture database.`

## Rollback considerations

`N/A: revert the commit`, which removes the new test class.

## Validation plan

1. `uv run pytest tests/rag/ingestion/test_ingester.py -q` -> all pass (AC-4).
2. Failure-proofing (Plan Validation plan row 2): temporarily change `normalized_content or None` at
   `scripts/rag/ingestion/transaction_commit.py:127` to pass the value through unchanged, run
   `uv run pytest tests/rag/ingestion/test_ingester.py -q -k EmptyNormalizedContent`, record that the
   new test fails with `''` instead of `NULL`, then
   `git checkout -- scripts/rag/ingestion/transaction_commit.py`. Record the temporary change in the
   Execution Status Notes.
3. `uv run pytest tests/rag -q` -> all pass.
4. `uv run ruff check tests/rag/ingestion/test_ingester.py` -> no finding.

## Completion criteria

- `TestEmptyNormalizedContent::test_empty_normalized_content_stored_as_null` exists with that exact id
  and passes.
- It asserts `normalized_content IS NULL` for a chunk prepared with an empty normalized value, with
  `content` unchanged, against the module's canonical-schema fixture and the real
  `_insert_chunks_batch` path.
- The failure-proofing run is recorded, with the temporary change reverted.

## Out of Scope

- `TestNormalizationFailureIngest` and `TestTokenizerIndependence` (procedure 01) and
  `TestDerivedTextNeverRestored` (procedure 03).
- The ADR body row, matrix row, ceiling, pin, and manifest (procedures 04-08).
- The unused `scripts/db/store_impl.py` insert path named in the Plan's UNK-02: no target row of this
  Plan touches it.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `TestEmptyNormalizedContent` (new) with the storage assertion | Pending | — | — | Row: REQ-004 |
| 2 | Run the failure-proofing check named in the Validation plan | Pending | — | — | Record the temporary violation and its revert |
| 3 | Run `pytest tests/rag` and ruff | Pending | — | — | |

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
- **Requirement ID**: `REQ-004` (an empty normalized value is stored as SQL NULL with its original content)
- **Source issue**: issues/20261125-103314_adrr008_adr009-verification-gaps.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-213005_adrr008_adr009-verification-gaps.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261130-075437
- **Related target files**: `tests/rag/ingestion/test_ingester.py`
