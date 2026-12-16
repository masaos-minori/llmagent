## Goal

- Rewrite the `> **Error handling**` blockquote of `docs/21_rag/rag_03_04_query_pipeline-search-stages.md` so it names `_LEG_ERRORS` as the declared per-leg catch set, names what escapes it, drops the unconditional non-propagation claim, and states the stage statuses the code actually returns (REQ-006).

## Scope

**Release unit**: boundary stated on both pages

## Assumptions

- Verified at HEAD 146f02001: the blockquote is the single line at `:46` and contains both false claims - "are caught per leg within `SearchStage` and never propagated as exceptions to the caller" and "the stage reports `fallback` only when no leg returned any hit"; the retrieval bullets at `:41-42` ("KNN: Uses `vector_search(embedding, top_k)` via `sqlite-vec`." / "BM25: Uses `fts_search(query, top_k)` via FTS5.") still name the module-level delegates the closed `piprev005` Plan deletes; `scripts/rag/stages/search.py:158-167` returns `FAILURE, "all search legs failed"` / `DEGRADED, "search leg failure"` / `SUCCESS, None` and never `FALLBACK`; `docs/21_rag/rag_05_04-error-handling-reference.md:138` already states the per-leg counters and statuses correctly; file size 5367 B.
- The page is reached through `docs/00_index.md:181`'s "RAG pipeline modification" row via `rag_03_01`'s related list; no index row names `rag_03_04` directly (Plan Documentation Impact).
- `Gated`: `plans/done/20261215-085053_piprev005_unconsumed-repository-api.md` phase 6 - that Plan rewrites the two retrieval bullets at `:41-42`, two lines above this blockquote; `Gated`: `plans/done/20261215-094805_piprev007_single-source-rrf-k.md` phase 5 - that Plan rewrites the `rrf_k` bullet of this page; and `Gated`: `plans/done/20261215-120829_piprev011_false-lazy-import-claims.md` phase 5 - that Plan adds its call-time-resolution sentence to the same search-stage section; all three shift the `:46` line number this document cites, so re-locate by content anchors all of them preserve - the `> **Error handling**` blockquote in the search-stage section and the sentences about `fts_errors`, `embed_failed`, and per-query isolation (Plan Assumptions, Risks).

## Design decisions

- State both directions of the boundary in one blockquote: the declared set (`_LEG_ERRORS`) and the escape families (`sqlite3.DatabaseError` that is not `OperationalError`, `sqlite3.InterfaceError`, `TypeError`, rag-layer classes that mix in no builtin type), because the Issue's finding is that the page asserted only the swallow half (Plan REQ-006).
- Replace the `fallback` claim with the real statuses - `failure` with reason "all search legs failed" and `degraded` with reason "search leg failure" under the "every attempted leg failed" condition - matching `docs/21_rag/rag_05_04-error-handling-reference.md:138`, which already states them (Plan REQ-006, AC-4).
- Keep the `fts_errors`, `embed_failed`, and per-query isolation sentences with their current meaning: the counter design is settled (`docs/21_rag/rag_04_dto-models-types.md:91`, `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md:43`) and the Issue's Constraints forbid restating it (Plan Scope Out-of-Scope).

## Alternatives considered

- Editing `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md:42`'s `sqlite3.OperationalError` sentence: rejected - that row is the closed `piprev005` Plan's REQ-007 target, and whether it needs a cross-reference to `_LEG_ERRORS` is recorded as `UNK-03` (Plan Documentation Impact).
- Restating the per-leg counter model on this page: rejected - two pages already settle it and the Issue's Constraints forbid a third statement (Plan Assumptions).

## Implementation

### Target file
`docs/21_rag/rag_03_04_query_pipeline-search-stages.md`

### Procedure

1. Read the search-stage section in its post-`piprev005`, post-`piprev007`, and post-`piprev011` state - the retrieval bullets, the `rrf_k` bullet, and the added call-time sentence have changed - and re-locate the `> **Error handling**` blockquote by content (Plan Phase 1, 4).
2. Rewrite the blockquote: name `_LEG_ERRORS` as the per-leg catch set, name the four escape families, drop "never propagated as exceptions to the caller", drop "reports `fallback`", and state `failure` / "all search legs failed" and `degraded` / "search leg failure" under the "every attempted leg failed" condition, keeping the `fts_errors`, `embed_failed`, and per-query isolation sentences (Plan Phase 4, REQ-006).
3. Run `uv run python tools/check_docs_quality.py` and `uv run python tools/check_docs_consistency.py --domain rag` (Plan Phase 4).

### Method

- One blockquote rewrite on one line region; the two docs checkers plus the AC-4 rg pair are the validation.

### Details

- The escape families must be named in prose, not as a code import list, and the sentence must not duplicate the closed `piprev005` / `piprev007` / `piprev011` edits' wording about the retrieval surface, `rrf_k`, or call-time resolution (Plan Risks).
- `docs/21_rag/rag_04_dto-models-types.md` and `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md` must not appear in the diff (Plan Documentation Impact).

## Compatibility considerations

- The rewrite contradicts nothing the three gating Plans wrote: `piprev005` names the live `RagRepository` methods, `piprev007` restates the `rrf_k` requirement, and `piprev011` states the embedding seam - none touches a leg `except` clause, a counter, or a stage status (Plan Assumptions design-contradiction check).

## Security considerations

- Documentation-only change; the new claim ("an exception outside `_LEG_ERRORS` propagates out of `SearchStage.run`") is the probe-measured behavior recorded in the Issue.

## Rollback considerations

- Reverting the documentation commit restores the old blockquote; no source, test, or other docs file is touched by this row.

## Validation plan

- `rg -n "never propagated" docs/21_rag/rag_03_04_query_pipeline-search-stages.md` returns no match and `rg -n "reports \`fallback\`" docs/21_rag/rag_03_04_query_pipeline-search-stages.md` returns no match (AC-4).
- The blockquote names `_LEG_ERRORS` and at least the four escape families, and the `fts_errors`, `embed_failed`, and per-query isolation sentences are still present with their current meaning (AC-4).
- `uv run python tools/check_docs_quality.py` and `uv run python tools/check_docs_consistency.py --domain rag` report no issues (Plan Phase 4).

## Completion criteria

- The page names the declared set and the escape set, contains no unconditional non-propagation claim and no `fallback` status claim, states the real `failure` / `degraded` semantics, and both docs checkers are clean (REQ-006; AC-4).

## Out of Scope

- The `| Retrieval leg failure |` row of `docs/21_rag/rag_05_04-error-handling-reference.md` (seq 04); the settled counter records on `rag_04_dto-models-types.md:91` and `rag_03_03_query_pipeline-context-and-diagnostics.md:43`; `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md:42` (`UNK-03`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Read the search-stage section in its post-`piprev005` / post-`piprev007` / post-`piprev011` state (Plan Phase 1) | Completed | 2026-12-16 | 2026-12-16 | executed in piprev012 commits 41f0652cb 9a6075e11 75449514f 22d6b1fb5 |
| 2 | Rewrite the `> **Error handling**` blockquote (Plan Phase 4) | Completed | 2026-12-16 | 2026-12-16 | executed in piprev012 commits 41f0652cb 9a6075e11 75449514f 22d6b1fb5 |
| 3 | Run the two docs checkers (Plan Phase 4) | Completed | 2026-12-16 | 2026-12-16 | executed in piprev012 commits 41f0652cb 9a6075e11 75449514f 22d6b1fb5 |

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
- **Requirement ID**: REQ-006
- **Source issue**: issues/done/20261214-204012_piprev012_leg-failure-taxonomy.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-125921_piprev012_leg-failure-taxonomy.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-024429
- **Related target files**: `docs/21_rag/rag_03_04_query_pipeline-search-stages.md`

## Execution Result (2026-12-16)
- Verification at HEAD 9a6075e11: the `> **Error handling**` blockquote sat as a single line at `:47` (moved down one line by the closed `piprev011` sentence, as the `Gated` note predicted) and still carried both false claims; the retrieval bullets above it already name `RagRepository.vector_search` / `RagRepository.fts_search` (closed `piprev005` phase 6); `scripts/rag/stages/search.py` `get_status` was re-confirmed to return the FAILURE / DEGRADED pair.
- Executed in Commit 3 (75449514f): the blockquote now names `_LEG_ERRORS` with its five members as the per-leg catch set, states both directions of the boundary, names the escape families in prose (sqlite3 error classes that are not `OperationalError` - `sqlite3.DatabaseError`, `sqlite3.InterfaceError`; a `TypeError` from the embedding packing helper; rag-layer classes that mix in no builtins of the set - worded generically because the rag-layer `SearchQueryError` the Issue named was deleted by the closed `piprev004` Plan), drops 'never propagated as exceptions to the caller' and the `fallback` claim, and states `degraded` with reason 'search leg failure' and `failure` with reason 'all search legs failed' under the every-attempted-leg-failed condition, matching the `rag_05_04` table row. The `fts_errors`, `embed_failed`, and per-query isolation sentences keep their current meaning (AC-4).
- Gates: `rg -n "never propagated"` and `rg -n "reports \`fallback\`"` both return no match; `_LEG_ERRORS` named once; `check_docs_quality.py` and `check_docs_consistency.py --domain rag` clean; the diff holds no other docs file (`rag_04_dto-models-types.md` and `rag_03_03_query_pipeline-context-and-diagnostics.md` absent, AC-4).
