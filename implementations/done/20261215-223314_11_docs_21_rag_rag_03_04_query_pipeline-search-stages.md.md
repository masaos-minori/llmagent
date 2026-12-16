## Goal
- Prefix the two bare callables at `docs/21_rag/rag_03_04_query_pipeline-search-stages.md:41-42` with `RagRepository.` so the bullets name the callables `SearchStage` actually invokes (REQ-007).

## Scope
**Release unit**: retrieval-API documentation

## Assumptions
- Verified at HEAD 146f02001: `:41` is "- KNN: Uses `vector_search(embedding, top_k)` via `sqlite-vec`." and `:42` is "- BM25: Uses `fts_search(query, top_k)` via FTS5."; `:47` is the leg-error paragraph that already describes `SearchStage` handling. The two bullets are the second documentation site the Issue does not record, discovered by the Plan's Step 2 scan. Matches the Plan's recorded evidence exactly.
- The callables named by the rewritten bullets are the real call sites: `scripts/rag/stages/search.py:58,75` invoke the `RagRepository` methods, and `:12` is the only production import of `RagRepository` (Plan Related-files row).
- No gate on this page: the two Frozen Plans' pending phases (piprev001 phase 10, piprev002 phase 8) touch `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md`, not this file (Plan Depends-on bullets); piprev007 and piprev011 also target this page later in the recommended order and will re-read it (Plan Out-of-Scope).
- The bare names stop existing as module-level callables once Plan Phases 3-4 land, so the prefix keeps the page naming only callables that exist (AC-6).

## Design decisions
- N/A (mechanical row): the Plan fixes the prefix change and the landing in the same Phase 6 documentation commit as seq 10 (Plan Phase 6).

## Alternatives considered
- Deleting the two bullets as redundant with `:47` - rejected: the bullets are the page's statement of the two retrieval legs, and the Plan's fix is attribution, not removal (REQ-007).

## Implementation
### Target file
`docs/21_rag/rag_03_04_query_pipeline-search-stages.md`

### Procedure
1. In the Plan Phase 6 commit, change `:41` to name `RagRepository.vector_search(embedding, top_k)` and `:42` to name `RagRepository.fts_search(query, top_k)`, keeping the "via `sqlite-vec`" / "via FTS5" tails (REQ-007).
2. Add no removal annotation and change no other line, including the `:47` leg-error paragraph (REQ-007; AC-6).

### Method
- Two one-token prefix insertions inside existing bullets; land in the same commit as the seq 10 Phase 6 rewrite so the two documentation pages are fixed together (Plan Phase 6).

### Details
- `docs/00_index.md`'s task-scope rows (`:181-184`) map RAG pipeline work onto this page, which is why the consistency checker for the `rag` domain covers it (Plan Related-files row).

## Compatibility considerations
- `uv run python tools/check_docs_consistency.py --domain rag` reports no issue after the change (Plan target-row validation command; AC-6).
- `scripts/rag/stages/search.py` is not edited by this Plan; the bullets merely start naming its actual calls (REQ-008).

## Security considerations
- N/A: documentation accuracy change only.

## Rollback considerations
- One commit reverts the two prefixes; it is part of the "retrieval-API documentation" unit (Plan Release units).

## Validation plan
- `rg -n "vector_search|fts_search" docs/21_rag/rag_03_04_query_pipeline-search-stages.md` shows only `RagRepository.`-qualified names (AC-6).
- `uv run python tools/check_docs_consistency.py --domain rag` and `uv run python tools/check_docs_quality.py` report no issue (AC-6).
- Executed 2026-12-16 (commit e25de2eb0): `:41-42` matched the baseline exactly; both bullets now name `RagRepository.vector_search(embedding, top_k)` / `RagRepository.fts_search(query, top_k)` with the `sqlite-vec`/FTS5 tails kept; `:47` and the rest of the page untouched; consistency and quality checkers clean.

## Completion criteria
- Both bullets name `RagRepository.vector_search` and `RagRepository.fts_search`, no other line changed, no removal annotation exists, and the rag-domain documentation checkers are clean (REQ-007; AC-6).

## Out of Scope
- The `:47` leg-error paragraph and the rest of the page, the `SearchStage` handlers themselves (kept, REQ-008), the `rrf_k` default (piprev007), and the `rag_03_06` page rewrite (seq 10).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the `RagRepository.` prefix at `:41-42` in the Phase 6 documentation commit (Plan Phase 6) | Completed | 2026-12-16 | 2026-12-16 | REQ-007 |
| 2 | Run `check_docs_consistency.py --domain rag` and `check_docs_quality.py` (Plan Phases 6-7) | Completed | 2026-12-16 | 2026-12-16 | AC-6 |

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
- **Requirement ID**: REQ-007
- **Source issue**: issues/20261214-204005_piprev005_unconsumed-repository-api.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-085053_piprev005_unconsumed-repository-api.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-223314
- **Related target files**: `docs/21_rag/rag_03_04_query_pipeline-search-stages.md`
