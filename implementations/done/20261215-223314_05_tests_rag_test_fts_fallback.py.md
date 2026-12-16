## Goal
- Rewrite the 9 module-level `fts_search` call sites in `tests/rag/test_fts_fallback.py` as `RagRepository(db).fts_search(<query>, top_k=<top_k>)` method calls and repoint the module import, in the same commit that deletes the function (REQ-004).

## Scope
**Release unit**: unconsumed retrieval delegates

## Assumptions
- Verified at HEAD 146f02001: the import `from rag.repository import fts_search` sits directly after `import pytest`, and the 9 calls are at `:142,150,163,178,186,196,211,228,236`, each in the `fts_search(<query>, top_k=<n>, db=db)` form on a `db` helper already in scope at the call site. The patch site at `:233` is a string-form patch of `rag.repository._build_fts_tokens_ja`, not of `fts_search`. Matches the Plan's recorded evidence exactly.
- The `_build_fts_tokens_ja` patch stays effective after the rewrite: the `RagRepository.fts_search` method (`scripts/rag/repository.py:183`) resolves `_build_fts_tokens_ja` as a module global at call time, so patching the module attribute changes what the method sees (Plan Design decision 2).
- Method signature compatibility: `RagRepository.fts_search(self, query, top_k)` takes the same first two arguments as the deleted delegate; the `db=db` argument disappears because the helper is now the constructor argument (Plan target row).
- Baseline pinned in Plan Phase 1: the four-file run passes 42 tests, 9 of which belong to `tests/rag/test_fetch_order.py`; the three-file run this file is part of expects 33 passed from Plan Phase 4 onward (AC-4).

## Design decisions
- N/A (mechanical row): the Plan fixes the rewrite form `RagRepository(db).fts_search(<query>, top_k=<top_k>)` and the same-commit landing (Plan In-Scope); the seam argument is the Plan's rejected alternative (keeping the module-level entry point as a test seam).

## Alternatives considered
- Keeping the module-level import and calling it as a function - rejected: the function is deleted in the same commit (REQ-004), and AC-4 requires no bare `fts_search(` call to remain in the file.

## Implementation
### Target file
`tests/rag/test_fts_fallback.py`

### Procedure
1. In the Plan Phase 4 commit, change the import line to `from rag.repository import RagRepository` (REQ-004).
2. In the same commit, rewrite all 9 call sites to `RagRepository(db).fts_search(<query>, top_k=<top_k>)`, keeping each query string and `top_k` value identical (REQ-004).
3. Keep the `_build_fts_tokens_ja` patch site at `:233` and every other assertion and fixture in the file untouched (Plan Phase 4; REQ-008).

### Method
- Search-and-replace of the call form, verified by the AC-4 scan rather than by eyeballing; assertions after each call are unchanged because the returned `list[RagHit]` is identical.

### Details
- This file holds 9 of the 20 recorded call sites (fallback 9 + japanese 6 + integrity 5); the rewrite lands with the `fts_search` deletion (seq 01 step 3) and the guard assertion (seq 09) in one commit.

## Compatibility considerations
- The test count for this file is unchanged: 42 - 9 is the three-file total after the separate Phase 5 suite deletion, not a change inside this file (Plan Tests).
- `tests/rag/test_fts_sync.py` and `tests/rag/test_rag_repository.py` exercise the same method through `RagRepository` already and run unchanged (REQ-008).

## Security considerations
- N/A: test-call form change only; no fixture or assertion weakens.

## Rollback considerations
- One commit restores the old import and call form together with the deleted function (Plan Release units: the unit is revertable as a whole).

## Validation plan
- `rg -c -P "(?<![\w.])fts_search\(" tests/rag/test_fts_fallback.py` returns no match after the rewrite (AC-4).
- `rg -n "RagRepository" tests/rag/test_fts_fallback.py` shows the import and the 9 rewritten calls (AC-4).
- `uv run pytest tests/rag/test_fts_fallback.py tests/rag/test_fts_japanese.py tests/agent/services/test_rag_index_integrity.py -q` passes 33 tests in the Phase 4 commit (AC-4).
- Executed 2026-12-16 (commit bcff7a560): the 9 calls were mechanically rewritten with the `db=db` argument moved into the constructor; the `rag.repository._build_fts_tokens_ja` patch site stayed at `:233`; AC-4 scan clean; three-file run 33 passed.

## Completion criteria
- The file imports `RagRepository`, contains no bare `fts_search(` call, keeps its 9 assertions and the `_build_fts_tokens_ja` patch intact, and the three-file run passes 33 tests (REQ-004; AC-4).

## Out of Scope
- The `fts_search` deletion itself (seq 01), the guard assertion (seq 09), the other two rewritten files (seq 06-07), and the `tests/rag/test_fetch_order.py` deletion (seq 08, Plan Phase 5).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the import and the 9 call sites in the `fts_search` deletion commit (Plan Phase 4) | Completed | 2026-12-16 | 2026-12-16 | REQ-004 |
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
- **Requirement ID**: REQ-004
- **Source issue**: issues/20261214-204005_piprev005_unconsumed-repository-api.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-085053_piprev005_unconsumed-repository-api.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-223314
- **Related target files**: `tests/rag/test_fts_fallback.py`
