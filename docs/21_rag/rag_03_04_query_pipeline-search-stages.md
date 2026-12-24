---
title: "RAG Query Pipeline - Search Stages"
area: rag
tags:
  - mqe-stage
  - search-stage
  - fusion-stage
related:
  - rag_00_document-guide.md
  - rag_01_system_overview.md
  - rag_03_01_query_pipeline-overview.md
  - rag_03_02_query_pipeline-rag-pipeline-class.md
  - rag_03_05_query_pipeline-augment-stages.md
  - rag_03_03_query_pipeline-context-and-diagnostics.md
  - rag_04_dto-models-types.md
  - rag_05_01-configuration-reference.md
---


# RAG Query Pipeline

- System Overview → [rag_01_system_overview.md](rag_01_system_overview.md)
- Configuration → [rag_05_01-configuration-reference.md](rag_05_01-configuration-reference.md)
- Type Definitions → [rag_04_dto-models-types.md](rag_04_dto-models-types.md)

---

## 5. Stage Details

### 5.1 MqeStage

- `use_mqe=False`: Sets `ctx.queries = [ctx.query]` (single query, no expansion).
- `use_mqe=True`: Calls `RagLLM.expand_queries(query, context=history)`, where `history` is `PipelineContext.history_context` (the caller's conversation context, used for search only), and stores results in `ctx.queries`. A non-empty history is prepended to the expansion prompt as a `Context:` prefix; an empty history leaves the prompt unchanged. If expansion fails with `RagExpansionError`, the stage catches it, sets `ctx.queries = [ctx.query]` (the original query) and records the fallback reason `mqe_exception`; the error does not propagate.
- The expanded list holds the original query first, then at most `mqe_n_queries` distinct paraphrases: entries are trimmed, whitespace-only entries are dropped, and case-insensitive duplicates (including duplicates of the original query) are removed.

### 5.2 SearchStage

- Generates embeddings for all queries in `ctx.queries` in parallel, with a bounded number of concurrent requests.
- `get_embedding` is resolved at call time so tests can patch `rag.llm_client.get_embedding`, and no import cycle exists between `scripts/rag/stages/` and `scripts/rag/llm_client.py`.
- Database searches are executed sequentially (one connection per query to avoid contention).
- Each query adds 0–2 `list[RawHit]` items to `ctx.search_results` (KNN + BM25). The vector leg runs only when an embedding is available and the BM25 leg always runs, so an embedding failure or a vector-search error does not suppress the BM25 hits for that query.
- KNN: Uses `RagRepository.vector_search(embedding, top_k)` via `sqlite-vec`.
  - `sqlite-vec` rejects a query that joins its vector table and applies an outer limit, so the KNN scan is the only row source of an inner query with its own neighbor count, and the content and document columns are joined outside it.
  - The neighbor count is `top_k` capped at the extension maximum (4096); a larger `top_k` returns at most that many rows instead of failing.
  - The neighbor count applies before the joins, so a vector row whose chunk no longer exists shortens the result below `top_k`; this is not an error.
- BM25: Uses `RagRepository.fts_search(query, top_k)` via FTS5.
- Logs to the search log file: warnings for embedding failures and search degradation (count of `embed_failed` and retrieval-leg errors `vector_errors` and `fts_errors`).
- If `db=None`, it processes with an empty result and a warning.

> **Error handling**: Each retrieval leg catches the module-level `_LEG_ERRORS` tuple (`sqlite3.OperationalError`, `RuntimeError`, `ValueError`, `OverflowError`, `struct.error`) and degrades that leg; an exception outside that set propagates out of `SearchStage.run` as an ordinary uncaught error — the escape families are sqlite3 error classes that are not `OperationalError` (e.g. `sqlite3.DatabaseError`, `sqlite3.InterfaceError`), a `TypeError` from the embedding packing helper, and rag-layer exception classes that mix in no builtins of the declared set. `vector_errors` counts failed vector legs and `fts_errors` counts failed BM25 legs, once per failed leg per query; `embed_failed` counts embedding failures. The diagnostics report `degraded` when any of the three is positive. Embedding failures alone leave the stage `success`; the stage reports `degraded` with reason `search leg failure`, or `failure` with reason `all search legs failed` when every attempted leg failed. A failure in one query does not stop processing of remaining queries. Embedding acquisition failures are likewise swallowed individually (`return_exceptions=True`) and reflected only in the `SearchDiagnostics` counters; out-of-range or non-finite embedding elements are rejected at `get_embedding` and land in `embed_failed`.


### 5.3 FusionStage

- Merges `ctx.search_results` using Reciprocal Rank Fusion: `score = sum(1 / (rrf_k + rank))`.
- The `rrf_k` constant is owned by `_DEFAULTS_FOR_ALL` in `rag/config_resolution.py` for the rag layer and is configurable (`cfg.rrf_k`); values below 1 are rejected at config resolution.
- Assigns an `rrf_score` to each `MergedHit` and stores it in `ctx.merged`.

Using `use_rrf=False` triggers a fallback to deduplication only (all scores set to `0.0`).

#### Search Quality Trade-off: `use_rrf=False` vs. `use_rrf=True`

> **Warning:** `use_rrf=False` is NOT a harmless fallback; it represents a **significant degradation in quality**.
> Ranking signals are completely disabled: multi-query expansion via MQE provides no additional ranking benefit.
> Use only for diagnostic purposes or when latency must be minimized at the expense of search quality.

| Mode | Mechanism | Impact on Quality |
|---|---|---|
| `use_rrf=True` | RRF: Scores hits across the entire result list using `sum(1 / (rrf_k + rank))` | Prioritizes chunks seen across multiple queries; provides robust cross-list ranking |
| `use_rrf=False` | Deduplication only: Deduplicates by `chunk_id` and prioritizes the first occurrence; all hits get `rrf_score=0.0` | No ranking signal; MQE results provide no additional ranking benefit |

With `use_rrf=False`, a chunk seen in 3 queries scores the same as a chunk seen in only 1. Keep `use_rrf=True` (default) unless Embedding/FTS overhead must be minimized and search quality can be sacrificed.

**Observability:**
- `get_diagnostics()["fusion_mode"]` returns `"rrf"` or `"dedup_only"`.
- The stage issues an INFO log in dedup-only mode, but it is currently not emitted (known gap: the logger has no handler).
- Startup: a WARNING that `use_rrf=false` degrades retrieval quality and is for diagnostics only (`RagConfigValidator.validate()`, logged in `RagPipeline.__init__`).

Note: No quantitative benchmark data (recall@k/precision@k or other metrics) comparing `use_rrf=True`/`False` exists in this repository, nor does any ADR document specific thresholds for when disabling RRF is acceptable. If RRF is disabled for latency reasons, measure the actual quality impact for your specific use case rather than relying on this qualitative warning alone.

---

## Keywords

- mqe-stage
- search-stage
- fusion-stage
- rag
