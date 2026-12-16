## Goal

- Add one sentence to the search-stage section of `docs/21_rag/rag_03_04_query_pipeline-search-stages.md` stating that `get_embedding` is resolved at call time so tests can patch `rag.llm_client.get_embedding`, and that no import cycle exists between `scripts/rag/stages/` and `scripts/rag/llm_client.py` (REQ-011).

## Scope

**Release unit**: documentation and hand-off

## Assumptions

- Verified at HEAD 146f02001: the page contains no import or circular-import text; `:41-42` are the retrieval bullets "KNN: Uses `vector_search(embedding, top_k)` via `sqlite-vec`." and "BM25: Uses `fts_search(query, top_k)` via FTS5."; file size 5367 B; `docs/21_rag/rag_01_system_overview.md:59` already reads "No circular dependencies among pipeline stages." and stays unchanged (both re-confirmed in this cycle's Frozen revalidation).
- The page is reached through `docs/00_index.md:181`'s "RAG pipeline modification" row via `rag_03_01`'s related list; no index row names `rag_03_04` directly (Plan Documentation Impact).
- `Gated`: `plans/done/20261215-085053_piprev005_unconsumed-repository-api.md` phase 6 - that Plan rewrites the two retrieval bullets at `:41-42` and deletes `vector_search` and `fts_search`, so the search-stage section this sentence joins must be read after that rewrite; and `Gated`: `plans/done/20261215-094805_piprev007_single-source-rrf-k.md` phase 5 - that Plan rewrites the `rrf_k` bullet of this page (Plan Scope `Depends on`).

## Design decisions

- Document the seam additively on this page rather than correcting an overview claim: `rag_01_system_overview.md:59` already states the true rule, and this is the page that documents the search stage (Plan Documentation Impact, REQ-011).
- One sentence only: the page is also edited by two closed Plans, so the minimal addition is what keeps AC-5's "exactly one added sentence" checkable (Plan Risks).

## Alternatives considered

- Editing `docs/21_rag/rag_01_system_overview.md:59`: rejected - the claim there is already true and duplicating it adds noise (Plan Assumptions, AC-5 names the file as absent from the diff).
- Editing `docs/40_shared/shared_02_01_types_and_protocols-core-types.md`: rejected - that page describes `RagConfig` as a structural contract and carries no import-placement or `RagLLM`-callability text (Plan Documentation Impact).

## Implementation

### Target file
`docs/21_rag/rag_03_04_query_pipeline-search-stages.md`

### Procedure

1. Read the search-stage section in its post-`piprev005` and post-`piprev007` state (the retrieval bullets and the `rrf_k` bullet have been rewritten by those Plans) and pick the sentence's place adjacent to the embedding description (Plan Phase 1, 5).
2. Add exactly one sentence: `get_embedding` is resolved at call time so tests can patch `rag.llm_client.get_embedding`, and no import cycle exists between `scripts/rag/stages/` and `scripts/rag/llm_client.py` (Plan Phase 5, REQ-011).
3. Run `uv run python tools/check_docs_quality.py` and `uv run python tools/check_docs_consistency.py --domain rag` (Plan Phase 5).

### Method

- One additive sentence; the docs checkers and the AC-5 diff-scope check are the validation.

### Details

- Do not duplicate wording the closed `piprev005` and `piprev007` Plans put into the same section about the retrieval surface or `rrf_k` (Plan Risks).
- `docs/21_rag/rag_01_system_overview.md` and `docs/40_shared/shared_02_01_types_and_protocols-core-types.md` must not appear in the diff (AC-5).

## Compatibility considerations

- No source or test file is referenced by the sentence beyond naming the patch target `rag.llm_client.get_embedding`, which stays byte-identical in both source and tests (REQ-010, REQ-011).

## Security considerations

- Documentation-only change; no new claims beyond the verified closure-scan result recorded in the Issue.

## Rollback considerations

- Reverting the commit deletes exactly one sentence; the page's other content is owned by the closed `piprev005` and `piprev007` Plans' edits.

## Validation plan

- `uv run python tools/check_docs_quality.py` and `uv run python tools/check_docs_consistency.py --domain rag` report no issues (AC-5).
- `rg -n "circular" docs/21_rag/rag_03_04_query_pipeline-search-stages.md` shows the page states that no cycle exists, in one sentence (Validation plan).
- `docs/21_rag/rag_01_system_overview.md` and `docs/40_shared/shared_02_01_types_and_protocols-core-types.md` are absent from the diff (AC-5).

## Completion criteria

- The page states the call-time resolution and the absence of a cycle in exactly one added sentence, both docs checkers are clean, and the two recorded-unchanged pages are absent from the diff (REQ-011; AC-5).

## Out of Scope

- `docs/21_rag/rag_01_system_overview.md` (recorded unchanged); the ingestion-tree wording in `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md` and the ingestion source comments (`UNK-01`); the source-side comment rewrite (seq 01).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Read the search-stage section in its post-`piprev005` / post-`piprev007` state (Plan Phase 1, 5) | Completed | 2026-12-16 | 2026-12-16 | executed in piprev011 commits 6b7d13d6c fe5cdc25f 36dd5e692 7ec5c2eb6 |
| 2 | Add the one call-time-resolution / no-cycle sentence to the search-stage section (Plan Phase 5) | Completed | 2026-12-16 | 2026-12-16 | executed in piprev011 commits 6b7d13d6c fe5cdc25f 36dd5e692 7ec5c2eb6 |
| 3 | Run the two docs checkers (Plan Phase 5) | Completed | 2026-12-16 | 2026-12-16 | executed in piprev011 commits 6b7d13d6c fe5cdc25f 36dd5e692 7ec5c2eb6 |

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
- **Requirement ID**: REQ-011
- **Source issue**: issues/done/20261214-204011_piprev011_false-lazy-import-claims.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-120829_piprev011_false-lazy-import-claims.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-022710
- **Related target files**: `docs/21_rag/rag_03_04_query_pipeline-search-stages.md`

## Execution Result (2026-12-16)
- Verification at HEAD 36dd5e692: the gated `piprev005` phase 6 and `piprev007` phase 5 edits had landed - the retrieval bullets at `:41-42` already name `RagRepository.vector_search(...)` / `RagRepository.fts_search(...)` and the `rrf_k` region was rewritten - so the new sentence was placed as a bullet directly after the embedding bullet of the 5.2 SearchStage section, adjacent to the embedding description as the procedure directs.
- Executed in Commit 4 (7ec5c2eb6): exactly one sentence was added - `get_embedding` is resolved at call time so tests can patch `rag.llm_client.get_embedding`, and no import cycle exists between `scripts/rag/stages/` and `scripts/rag/llm_client.py`. `uv run python tools/check_docs_quality.py` and `check_docs_consistency.py --domain rag` reported no issues; `rg -n "circular"` on the page returns no match (the sentence states the absence of a cycle without naming a circular import); `docs/21_rag/rag_01_system_overview.md` and `docs/40_shared/shared_02_01_types_and_protocols-core-types.md` are absent from the diff (AC-5).
