## Goal
- Rewrite the 6 module-level `fts_search` call sites in `tests/rag/test_fts_japanese.py` as `RagRepository(db).fts_search(<query>, top_k=<top_k>)` method calls and repoint the module import, in the same commit that deletes the function (REQ-004).

## Scope
**Release unit**: unconsumed retrieval delegates

## Assumptions
- Verified at HEAD 146f02001: the import at `:19` is `from rag.repository import _build_fts_query, fts_search`; the 6 calls are at `:226,236,252,261,277,285` in the `fts_search(<query>, top_k=<n>, db=db)` form; the 3 patch sites at `:183,195,284` patch `rag.repository._build_fts_tokens_ja` by string. Matches the Plan's recorded evidence exactly.
- `_build_fts_query` stays in the import: it is a kept name (REQ-008, `scripts/rag/repository.py:77`) and the file uses it directly, so the rewritten import is `from rag.repository import RagRepository, _build_fts_query` (Plan Phase 4 names the added `RagRepository`; it does not remove the kept `_build_fts_query`).
- The 3 `_build_fts_tokens_ja` patch sites stay effective: the method resolves the private function as a module global at call time (Plan Design decision 2; Plan Phase 4 "keep the four `_build_fts_tokens_ja` patch sites untouched" - this file holds 3 of the 4).
- This file's tests are part of the 33-test three-file baseline pinned by Plan Phase 1 and expected from Plan Phase 4 (AC-4).

## Design decisions
- N/A (mechanical row): the Plan fixes the rewrite form and the same-commit landing (Plan In-Scope).

## Alternatives considered
- Importing the module-level `fts_search` under an alias to avoid touching call sites - rejected: REQ-004 deletes the function outright, and AC-4 forbids a bare `fts_search(` call in this file.

## Implementation
### Target file
`tests/rag/test_fts_japanese.py`

### Procedure
1. In the Plan Phase 4 commit, change the `:19` import to `from rag.repository import RagRepository, _build_fts_query` (REQ-004, REQ-008).
2. In the same commit, rewrite all 6 call sites to `RagRepository(db).fts_search(<query>, top_k=<top_k>)`, keeping each query string (including the joined-word queries) and `top_k` value identical (REQ-004).
3. Keep the `:183,195,284` patch sites and every assertion untouched (Plan Phase 4).

### Method
- Same call-form replacement as seq 05, verified by the AC-4 scan; the Japanese-tokenization assertions compare `chunk_id` lists returned by the method, which the rewrite does not change.

### Details
- The `fts_search` call at `:236` sits near a `_build_fts_query` usage; the two names must not be confused when rewriting - only the call form that begins `fts_search(` is rewritten.

## Compatibility considerations
- The file's test count is unchanged; it contributes 6-call-site coverage inside the 33-test three-file run (Plan Tests).
- `RagRepository.fts_search` raises `sqlite3.OperationalError` (`scripts/rag/repository.py:185` contract) exactly as the deleted delegate forwarded it, so any error-path assertion behaves identically (REQ-008).

## Security considerations
- N/A: test-call form change only.

## Rollback considerations
- One commit restores this file's import and call form with the deleted function (Plan Release units).

## Validation plan
- `rg -c -P "(?<![\w.])fts_search\(" tests/rag/test_fts_japanese.py` returns no match (AC-4).
- `rg -n "_build_fts_tokens_ja" tests/rag/test_fts_japanese.py` still shows the 3 patch sites (Plan Phase 4).
- `uv run pytest tests/rag/test_fts_fallback.py tests/rag/test_fts_japanese.py tests/agent/services/test_rag_index_integrity.py -q` passes 33 tests (AC-4).
- Verification correction (2026-12-16): the Plan row's claim that the textual mentions at `:8` and `:265` "need no edit" contradicts AC-4 - both contain `fts_search(` and would keep the AC-4 scan matching a name the same commit deletes. They were rewritten to `RagRepository.fts_search(` (docstring bullet and section banner, banner dashes shortened to keep the line width).
- Executed 2026-12-16 (commit bcff7a560): the import keeps `_build_fts_query`; the 6 calls landed as `RagRepository(db).fts_search(<query>, top_k=5)` with the joined-word query at `:226` intact; the 3 patch sites unchanged; AC-4 scan clean; three-file run 33 passed.

## Completion criteria
- The file imports `RagRepository` (keeping `_build_fts_query`), contains no bare `fts_search(` call, its 3 private-function patch sites and all assertions are intact, and the three-file run passes 33 tests (REQ-004, REQ-008; AC-4).

## Out of Scope
- `_build_fts_query` and `_build_fts_tokens_ja` themselves (kept, REQ-008), the `fts_search` deletion (seq 01), the guard (seq 09), and the other rewritten files (seq 05, 07).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the import and the 6 call sites in the `fts_search` deletion commit (Plan Phase 4) | Completed | 2026-12-16 | 2026-12-16 | REQ-004, REQ-008 |
| 2 | Run the AC-4 scans and the three-file pytest run (33 passed) (Plan Phase 4) | Completed | 2026-12-16 | 2026-12-16 | AC-4 |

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
- **Requirement ID**: REQ-004, REQ-008
- **Source issue**: issues/20261214-204005_piprev005_unconsumed-repository-api.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-085053_piprev005_unconsumed-repository-api.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-223314
- **Related target files**: `tests/rag/test_fts_japanese.py`
