## Goal

Add the two Phase 1 pinning tests to `tests/rag/ingestion/test_ingester.py` — the embed-level empty-`normalized_content` mapping and the `ChunkFactory.prepare` failure-reason strings — and keep them green across the deletions (REQ-005).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-verified 20261218: the file is unchanged since the evidence revision `632771286`; anchors hold: `TestEmbedAndStore` at `:275` (docstring: verifies `chunk_index` and `normalized_content` passthrough; `factory._embed_and_store(doc_id, path)` calls at `:304-521`), with `test_writes_normalized_content` at `:309` and `test_null_normalized_content_stored_as_null` at `:329` already covering the non-empty and `None` cases; `TestEmptyNormalizedContent` at `:1552` with its `test_empty_normalized_content_stored_as_null` at `:1562` is the DB-level insert test (hand-built `PreparedChunk` through `_insert_chunks_batch`) — a name collision with the plan's originally recorded test name; the plan was corrected 20261218 and the new test uses a different name (plan Re-verification).
- The file's chunk fixtures (`_write_chunk` and the default chunk constant, plus the fake embedding-mock helpers the `TestEmbedAndStore` and `TestPartialFailureHandling` classes use) are the fixtures the new tests reuse; re-anchor helper names against the current file at implementation time.
- No `prepare` reason-string test exists today (re-confirmed 20261218: `tests/rag/ingestion/test_rag_ingester.py:372-377` mocks `prepare`'s whole return tuple; it never exercises the reason recording).
- Cross-batch: the ingestrev005 batch `20261218-111732` (its `test_ingester.py` row) adds the whitespace-only chunk test and the ingestrev007 batch `20261218-114349` (seq 05 of that batch) adds two result-log tests to this file in different test classes (plan Assumptions): compatible in any landing order.
- Directory baseline at 20261218: 563 collected in `tests/rag/ingestion`; the suite delta here is +2 recorded at AC-8.

## Design decisions
- `test_empty_normalized_content_maps_to_none_in_prepare` (new) in `TestEmbedAndStore`: a chunk file with `normalized_content=""` goes through `factory._embed_and_store` and the returned `PreparedChunk` has `normalized_content is None` (REQ-005 first clause). It passes against the current code — the current `isinstance`/truthiness expression already maps `""` to `None` — and must stay green after seq 03 simplifies the expression to `or None`.
- `test_prepare_records_failure_reason_strings` (new): a run of `ChunkFactory.prepare` over three failing chunk files — an embed failure via the existing embedding-mock helpers, a malformed-JSON file, and a payload that trips the embedding size check — asserts `failed_paths` holds the reason strings `embedding_failed`, `parse_failed` and `validation_failed` and `embed_failed == 1` (REQ-005 second clause; counts only `embedding_failed`). Written against the current code and kept; it passes before and after seq 04 (the reason values are identical: `result.value` is what the `hasattr` branch already produced).
- Exact failure-injection mechanisms follow the file's existing fixtures; the plan's wording "a fake embed service returns EMBEDDING_FAILED, PARSE_FAILED and VALIDATION_FAILED" is realized through the real embed path so the pinning covers `embed_and_store` and `prepare` together.

## Alternatives considered
- Reusing `TestEmptyNormalizedContent` for the embed-level case: rejected — that class pins the `chunks` insert with a hand-built `PreparedChunk` and would bypass the `embed_and_store` mapping this Plan deletes code around.

## Implementation
### Target file
`tests/rag/ingestion/test_ingester.py`

### Procedure
- Add `test_empty_normalized_content_maps_to_none_in_prepare` (new) inside `TestEmbedAndStore` after `test_null_normalized_content_stored_as_null`; add `test_prepare_records_failure_reason_strings` (new) next to it (plan Tests: "next to the `_embed_and_store` tests").
- Do not modify `TestEmptyNormalizedContent` (`:1552-1562`), the `TestEmbedAndStore` passthrough tests, or any test the plan lists as kept unmodified.

### Method
- Plan Phase 1: add both tests and run them green against the current code before any production change; they stay unmodified through Phases 2-4 (plan REQ-005 "added before the deletions and kept after").

### Details
- The reason strings are compared as the enum values (`"embedding_failed"`, `"parse_failed"`, `"validation_failed"`), matching what `failed_paths` tuples carry into routing.

## Compatibility considerations
- The tests are behavior pins: same inputs, same outcomes before and after the four deletions (plan Tests section).
- Suite delta +2 recorded against the 563-collected directory baseline (AC-8).

## Security considerations
N/A: test-only change (tmp_path fixtures, in-memory SQLite where needed).

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `tests/rag/ingestion/test_ingester.py` | Phase 1 pinning, then unchanged through the deletions | `uv run pytest tests/rag/ingestion/test_ingester.py -q` | Green before and after Phases 1-2 (AC-4, AC-5) |
| Kept tests | unmodified assertions | `uv run pytest tests/rag/ingestion/test_chunk_grouping.py tests/rag/ingestion/test_file_routing.py -q` | Green (plan Tests) |
| Gates | Static | `uv run ruff check` | Green |

## Completion criteria
- Both new tests pass against the old and the new production code, pinning the empty-to-`None` mapping and the three reason strings with `embed_failed == 1` (AC-4, AC-5).

## Out of Scope
- The mutation checks (plan Phase 3, run against `scripts/rag/ingestion/pipeline_utils.py`, recorded without a file row); the production deletions (seq 01-04); the DB-level `TestEmptyNormalizedContent` test.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261218-122647 | 20261218-122647 | Files: tests/rag/ingestion/test_ingester.py; stale check clean; 3a: anchors verified |
| 2 | Add/update tests per Validation plan (this file is a test owner) | Completed | 20261218-122647 | 20261218-122647 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261218-122647 | 20261218-122647 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation owned by seq 06 |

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
- **Requirement ID**: `REQ-005` (pinning tests added before the deletions and kept after)
- **Source issue**: issues/20261214-215052_ingestrev008_unreachable-defensive-paths.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-180645_ingestrev008_unreachable-defensive-paths.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-120233
- **Related target files**: `tests/rag/ingestion/test_ingester.py`
