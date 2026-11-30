## Goal

Add the derived-text-never-restored group to `tests/rag/test_fts_sync.py`, so ADR-009 INV-06 ("the
original text is not restored from `normalized_content`") has a dedicated test that asserts
`chunks.content` is unchanged across an FTS rebuild (`REQ-003`).

## Scope
**Release unit**: N/A: not part of a release unit

Plan Phase 1 (Plan Execution Status Step 1, rows 1-3). The node id named here is cited by procedure 05
and counted by the pin procedure 07 re-measures, in the Phase 2 commit.

## Assumptions

- Line citations re-verified 2026-11-30 at `db652d4d4`: `_FTS_SCHEMA_SQL` `:19`, `_make_db_cfg` `:94`,
  the in-memory `db` fixture `:106-111`, `TestFtsTriggerSync` `:116`,
  `test_rebuild_fts_preserves_normalized_content_semantics` `:169`, and the file-based rebuild pattern
  that writes `tmp_path / "rag.sqlite"`, closes the connection, then calls
  `RagMaintenanceService(_make_db_cfg(tmp_path, rag_name="rag.sqlite")).rebuild_fts()` at `:255-265`.
  Re-read them if another Plan lands first.
- `TestDerivedTextNeverRestored` (new) does not exist yet (grep-verified 2026-11-30).
- The two existing rebuild tests assert the index side only: `:169` proves the `COALESCE` selection
  order inside `chunks_fts`, and `test_fts_trigger_and_manual_rebuild_use_same_text_selection_rule`
  proves trigger and rebuild agree. Neither compares the `chunks.content` column before and after.
- `scripts/agent/services/rag_maintenance_service.py` documents the rebuild as an explicit delete-all plus
  re-insert (`:53-57`) and implements it that way (`:71-75`); the read paths (`scripts/rag/repository.py:119,129`,
  `scripts/rag/stages/augment.py:35`) select `content` only.
- The module is 14348 B and test files are not size-gated.

## Design decisions

- Assert on the base table, not the index: capture `SELECT rowid, content FROM chunks ORDER BY rowid`
  before the rebuild and compare it byte-for-byte afterwards. That is the half no existing test
  covers, and it is the assertion that a `normalized` -> `content` write-back regression would break.
- Reuse the file-based pattern (`:255-265`) rather than the in-memory `db` fixture, because
  `RagMaintenanceService` opens the database from a `DbConfig` path and cannot be pointed at an
  in-memory connection.

## Alternatives considered

- Extend `test_rebuild_fts_preserves_normalized_content_semantics` (`:169`) with a content assertion:
  rejected, that test is the cited evidence for INV-07 (`docs/10_adr/adr_01_index.md:225`), and mixing
  INV-06 into it would make the matrix citation claim more than the test body proves.
- Add the assertion to `tests/agent/services/test_rag_index_integrity.py`: rejected, the frozen table
  names this module, which already owns the maintenance-service wiring.

## Implementation
### Target file
`tests/rag/test_fts_sync.py`

### Procedure

1. Add `TestDerivedTextNeverRestored` (new) with the single node
   `TestDerivedTextNeverRestored::test_rebuild_leaves_content_unchanged`.
2. Inside it, follow the `:232-265` shape: build `tmp_path / "rag.sqlite"` with `_FTS_SCHEMA_SQL`,
   insert two documents and three chunks — a Japanese chunk whose `normalized_content` differs from
   `content`, an English chunk with `normalized_content` NULL, and a code chunk with
   `normalized_content` NULL — commit, and close the connection.
3. Record `before = SELECT rowid, chunk_index, content FROM chunks ORDER BY rowid`.
4. Run `RagMaintenanceService(_make_db_cfg(tmp_path, rag_name="rag.sqlite")).rebuild_fts()` and
   reopen the file.
5. Assert `after == before` for the `chunks` rows, assert the rebuild result reports the expected
   `chunks` and `fts_rows` counts with `verified is True`, and assert the FTS index holds the
   normalized form for the Japanese chunk and the original form for the NULL chunks.
6. Change no existing test, helper, or fixture in this file.

### Method

```text
# Before/after capture (the assertion AC-3 names):
#   before = conn.execute("SELECT rowid, chunk_index, content FROM chunks ORDER BY rowid").fetchall()
#   result = RagMaintenanceService(_make_db_cfg(tmp_path, rag_name="rag.sqlite")).rebuild_fts()
#   after  = conn2.execute("SELECT rowid, chunk_index, content FROM chunks ORDER BY rowid").fetchall()
#   assert after == before                      # no write-back of normalized text into content
#   assert result.chunks == 3 and result.fts_rows == 3 and result.verified is True
#   # index side, so the test is not vacuous:
#   MATCH on the space-separated normalized form hits the Japanese chunk
#   MATCH on a token that appears only in content hits the NULL-normalized chunks
```

### Details

- The Japanese chunk must be inserted with a `normalized_content` value that is a different byte string
  from `content` (for example `"こんにちは世界"` and `"こんにちは 世界"`), following `:245-249`;
  otherwise the equality assertion proves nothing.
- `chunks_fts` is an external-content table in this fixture (see the note at
  `test_rebuild_fts_result_reports_the_counts_the_postcondition_measured`), so index rows are read from
  `chunks_fts` while the base-table rows are read from `chunks`.
- Only `tmp_path` paths are opened; `tests/conftest.py:443` and `:479-515` reject guarded production
  paths.
- The fixture's `chunks` table (`:26-33`) has no `chunk_type` column, so the third row the Procedure
  names a "code chunk" is represented by code-shaped `content` with `normalized_content` NULL; the
  assertion does not depend on the column.

## Compatibility considerations

- The cited node id becomes a matrix citation in procedure 05 and is counted by the pin procedure 07
  re-measures; it must carry no skip-family marker (`_SKIP_MARKER_RE` at
  `tools/check_adr_invariant_matrix.py:107`, enforced through `_marker_problem` at `:225-241`).
- The ADR-009 body row for INV-06 (procedure 04) cites this file only, without `::node`, so
  `tools/check_adr_preservation.py` reports no `test citation added` finding.
- No `scripts/` file is touched; `tools/check_module_size_baseline.txt` is unchanged.

## Security considerations

`N/A: test-only change against a temporary database file under tmp_path.`

## Rollback considerations

`N/A: revert the commit`, which removes the new test class.

## Validation plan

1. `uv run pytest tests/rag/test_fts_sync.py -q` -> all pass (AC-3).
2. Failure-proofing (Plan Validation plan row 2): temporarily make the rebuild re-insert write
   `COALESCE(normalized_content, content)` into `chunks.content` in
   `scripts/agent/services/rag_maintenance_service.py`, run
   `uv run pytest tests/rag/test_fts_sync.py -q -k DerivedTextNeverRestored`, record that the new test
   fails, then `git checkout -- scripts/agent/services/rag_maintenance_service.py`. Record the
   temporary change in the Execution Status Notes.
3. `uv run pytest tests/rag tests/agent/services/test_rag_index_integrity.py -q` -> all pass.
4. `uv run ruff check tests/rag/test_fts_sync.py` -> no finding.

## Completion criteria

- `TestDerivedTextNeverRestored::test_rebuild_leaves_content_unchanged` exists with that exact id and
  passes.
- It asserts `chunks.content` byte-identical before and after `rebuild_fts()`, and proves the index
  side differs from the base table so the equality is not vacuous.
- The failure-proofing run is recorded, with the temporary change reverted.

## Out of Scope

- The INV-07 rows already recorded in `docs/10_adr/adr_01_index.md:225` and the manifest entry at
  `registry/manifests/invariant_coverage.yaml:392-401`: this Plan leaves them byte-identical.
- `tests/rag/ingestion/test_chunk_splitter.py` (procedure 01) and `tests/rag/ingestion/test_ingester.py`
  (procedure 02).
- The ADR body row, matrix row, ceiling, pin, and manifest (procedures 04-08).
- The read-path half of INV-06 (`scripts/rag/repository.py` and `scripts/rag/stages/augment.py`), which
  already has cited coverage under INV-10.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `TestDerivedTextNeverRestored` (new) with the before/after content assertion | Completed | 2026-11-30 | 2026-11-30 | Row: REQ-003. Changed file: `tests/rag/test_fts_sync.py` (only). Procedure corrected during Step 3: skip-marker citation replaced with `_SKIP_MARKER_RE` / `_marker_problem`, and a Details note added that the fixture's `chunks` table (`:26-33`) has no `chunk_type` column, so the "code chunk" row is code-shaped `content` with NULL `normalized_content` |
| 2 | Run the failure-proofing check named in the Validation plan | Completed | 2026-11-30 | 2026-11-30 | Temporary violation: `UPDATE chunks SET content = COALESCE(normalized_content, content)` added at the top of `rebuild_fts` (`scripts/agent/services/rag_maintenance_service.py:71`); `pytest -k DerivedTextNeverRestored` -> 1 failed, `At index 0 diff: (1, 0, 'こんにちは 世界') != (1, 0, 'こんにちは世界')`; then `git checkout --` (clean). First attempt placed the UPDATE after `delete-all` and produced `sqlite3.DatabaseError: database disk image is malformed` (trigger `chunks_au` deleting index rows already dropped), so the UPDATE was moved before `delete-all` to model the write-back without index corruption |
| 3 | Run `pytest tests/rag` plus the index-integrity tests and ruff | Completed | 2026-11-30 | 2026-11-30 | Targeted run passed: 9/9 in this file, 867/867 across `tests/rag` plus `tests/agent/services/test_rag_index_integrity.py`; ruff check and format clean. Batch end-of-batch full suite (one run for the whole adrr008 batch): 16976 passed, 4 skipped, 0 failed; diff-cover exit 0 with "No lines with coverage information in this diff" (N/A: no `scripts/` file changed) |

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
- **Requirement ID**: `REQ-003` (no maintenance, rebuild, or read path restores normalized text into `content`)
- **Source issue**: issues/20261125-103314_adrr008_adr009-verification-gaps.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-213005_adrr008_adr009-verification-gaps.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261130-075437
- **Related target files**: `tests/rag/test_fts_sync.py`
