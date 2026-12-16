## Goal
- Remove the `fetch_full_document` clause from the `:42` sentence of `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md` in the Phase 5 deletion commit, then rewrite the remaining KNN and BM25 clauses to name `RagRepository.vector_search` and `RagRepository.fts_search` as used by `SearchStage` (REQ-005, REQ-007).

## Scope
**Release unit**: retrieval-API documentation

## Assumptions
- Verified at HEAD 146f02001: `:42` is the single "Owns all SQL for retrieval..." sentence naming `vector_search`, `fts_search`, the `sqlite3.OperationalError` contract, and `fetch_full_document(chunk_id, db, window=None)` with its not-found contract; `:54` is the `cosine_sim` cross-reference line this Plan must not touch; `:64` is the sanitize invariant paragraph. Matches the Plan's recorded evidence exactly.
- `Gated`: `plans/done/20261215-072405_piprev002_dedupe-chunk-formatting-sites.md` phase 8 ("Record the invariant in the helper documentation") rewrites the `:64` invariant paragraph of this same page, and `plans/done/20261215-070915_piprev001_augment-stage-output-unread.md` phase 10 ("Helper and cache documentation") modifies the `7.4 PipelineRunResult` section, shifting the line numbers this Plan cites. Both Plans are Frozen and archived but their phases are unexecuted, so the page must be re-read and the `:42` region re-located by content before any edit (Plan Depends-on; Risk 4).
- The one-commit rule is mechanical: `tools/_docs_consistency_lib.py:622-634` (`check_function_references`, via `tools/check_compat_shims.py:299-328,749-759` `--check-doc-symbols`) flags the `fetch_full_document(chunk_id, db, window=None)` reference the moment the function has no definition under `scripts/`, so the clause deletion must ride in the Phase 5 commit (Plan target-row evidence).
- No "removed" annotation may be added anywhere on the page: `docs/00_governance/governance_04_documentation-checks.md:42-43` records the `history_phrasing_in_active_doc` rule (Plan Related-files row).
- `docs/00_index.md:182` ("RAG types / repository / LLM utils") and `:184` ("RAG rerank validation and context-trust boundary") are the task-scope rows that make this page the applicable documentation target (Plan Related-files row); `:54`'s `cosine_sim` cross-reference belongs to piprev006.

## Design decisions
- Delete the `fetch_full_document` contract text rather than reword it - the Plan fixes this (AC-6): the capability no longer exists, and rewording would leave a dangling description of absent behavior.
- Attribution to method names as `SearchStage` invokes them - the Plan's wording for REQ-007, chosen so the page names only callables that exist after the deletions (AC-6) and matches the call form at `scripts/rag/stages/search.py:58,75`.

## Alternatives considered
- Rewriting the whole `7.1` section - rejected: the Plan's edit region is the `:42` sentence, and the page was just rewritten by two other Plans' phases; a broader edit would collide with those landed edits (Plan Risk 4).
- Adding a "removed in piprev005" note - rejected by AC-6 and the `history_phrasing_in_active_doc` governance rule.

## Implementation
### Target file
`docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md`

### Procedure
1. In the Plan Phase 5 commit, delete only the `fetch_full_document(chunk_id, db, window=None)` clause (and its not-found-contract sentence) from the `:42` sentence, keeping the rest of the sentence intact, in the same commit as the function and suite deletions (REQ-005; AC-3, AC-6).
2. In the Plan Phase 6 commit, first re-read the whole page after the piprev001 phase 10 and piprev002 phase 8 edits have landed and re-locate the sentence by content; then rewrite the KNN clause to name `RagRepository.vector_search` and the BM25 clause to name `RagRepository.fts_search` as used by `SearchStage`, and make the `sqlite3.OperationalError` sentence name the method the leg handler calls (REQ-007).
3. Add no removal annotation and change nothing else on the page (REQ-007; AC-6).

### Method
- Content-anchored sentence edits (locate by the "Owns all SQL" opening), because the cited line numbers drift after the two gating Plans land; each landing is validated by the doc-symbol checker rather than by manual reading.

### Details
- Leave the `:54` `cosine_sim` line, the section headings (`### 7.1 RagRepository`, `### 7.2 RagScorer`), and the Japanese-tokenization and deduplication lines alone (REQ-007; AC-6).

## Compatibility considerations
- `uv run python -m tools.check_compat_shims --check-doc-symbols` must report no finding for the name after the Phase 5 commit (AC-3), and `uv run python tools/check_docs_quality.py` plus `uv run python tools/check_docs_consistency.py --domain rag` must report no issue after Phase 6 (AC-6).
- The page is rsynced at deployment; no runtime consumer reads it (Plan Validation quality row: "not applicable (rsynced)").

## Security considerations
- N/A: documentation accuracy change only.

## Rollback considerations
- The Phase 5 clause deletion reverts inside the capability-restore commit (seq 08); the Phase 6 attribution rewrite is one standalone commit (Plan Release units: "retrieval-API documentation").

## Validation plan
- `rg -n "fetch_full_document" docs` returns no match after the Phase 5 commit (AC-3).
- `rg -n "vector_search|fts_search" docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md` shows only `RagRepository.`-qualified names after Phase 6 (AC-6).
- The `:54` line is byte-identical before and after this document's edits (AC-6).
- Both doc checkers report no issue (AC-6).
- Executed 2026-12-16: clause deleted in 92843cfae (same commit as the function and suite, `--check-doc-symbols` clean that commit); Phase 6 rewrite landed in e25de2eb0 after re-reading the page - the piprev001 phase 10 and piprev002 phase 8 edits had landed but left the `:42` and `:54` regions at their recorded lines, so the content anchor ("Owns all SQL") applied at the recorded position. The sentence now names `RagRepository.vector_search`/`RagRepository.fts_search` and the leg-handler behavior; `:54` byte-identical, headings untouched, no removal annotation; quality/structure/content-policy/consistency checkers all clean.

## Completion criteria
- The page names only existing callables, the `fetch_full_document` contract text is deleted (not reworded) in the deletion commit, no page carries a "removed" annotation, `:54` and the headings are untouched, and both documentation checkers are clean (REQ-005, REQ-007; AC-3, AC-6).

## Out of Scope
- The function and suite deletions (seq 01, 08), the `:54` `cosine_sim` cross-reference (piprev006), the `:64` invariant paragraph and `7.4` section (piprev002 phase 8 and piprev001 phase 10, which land before this document's Phase 6 edit), and `docs/21_rag/rag_03_04_query_pipeline-search-stages.md` (seq 11).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the `fetch_full_document` clause from `:42` in the Phase 5 deletion commit (Plan Phase 5) | Completed | 2026-12-16 | 2026-12-16 | REQ-005; forced into one commit by `--check-doc-symbols` |
| 2 | Re-read the page after the two gating Plans land, then rewrite the KNN/BM25 and OperationalError clauses (Plan Phase 6) | Completed | 2026-12-16 | 2026-12-16 | REQ-007; Gated: plans/done/20261215-072405_piprev002_dedupe-chunk-formatting-sites.md phase 8 - rewrites this page's `:64` paragraph first; Gated: plans/done/20261215-070915_piprev001_augment-stage-output-unread.md phase 10 - shifts this page's line numbers |
| 3 | Run `--check-doc-symbols`, `check_docs_quality.py`, and `check_docs_consistency.py --domain rag` (Plan Phases 5-7) | Completed | 2026-12-16 | 2026-12-16 | AC-3, AC-6 |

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
- **Requirement ID**: REQ-005, REQ-007
- **Source issue**: issues/20261214-204005_piprev005_unconsumed-repository-api.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-085053_piprev005_unconsumed-repository-api.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-223314
- **Related target files**: `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md`
