---
title: "RAG Query Pipeline - Helpers and Retrieval Freshness"
area: rag
tags:
  - rag-repository
  - rag-scorer
  - rag-llm
related:
  - rag_00_document-guide.md
  - rag_01_system_overview.md
  - rag_03_01_query_pipeline-overview.md
  - rag_03_03_query_pipeline-context-and-diagnostics.md
  - rag_03_04_query_pipeline-search-stages.md
  - rag_03_05_query_pipeline-augment-stages.md
  - rag_04_dto-models-types.md
  - rag_02_09_ingestion_pipeline-shared-utilities.md
  - rag_05_01-configuration-reference.md
  - rag_05_04-error-handling-reference.md
---


# RAG Query Pipeline

- System Overview → [rag_01_system_overview.md](rag_01_system_overview.md)
- Configuration → [rag_05_01-configuration-reference.md](rag_05_01-configuration-reference.md)
- Type Definitions → [rag_04_dto-models-types.md](rag_04_dto-models-types.md)

---

## 6. Retrieval Freshness

Every query executes the full retrieval pipeline (`SearchStage`, via `RagPipeline.augment()`) — including repeated identical queries. No query-result cache exists. Committed document additions, updates, and deletions are reflected in the very next query with no cache-invalidation action or service/process restart required. This guarantee is verified by `tests/rag/test_rag_pipeline_no_cache_freshness.py`.

For the status of the semantic cache feature, see the Semantic Cache section of [rag_01_system_overview.md](rag_01_system_overview.md).

---

## 7. Helper Classes

### 7.1 RagRepository (`scripts/rag/repository.py`)

Owns all SQL for retrieval. For observability, logs `query` / `fts_query` / `top_k` / `elapsed_ms` for every call. KNN search runs via `sqlite-vec` (`vector_search`) and BM25 search via FTS5 (`fts_search`); `fts_search` raises `sqlite3.OperationalError` on FTS syntax errors, which the caller handles. `fetch_full_document(chunk_id, db, window=None)` returns surrounding chunks of the same document in reading order (`window=None` returns the whole document); an unknown `chunk_id` yields `[]`, a valid not-found result rather than an error. See `scripts/rag/repository.py` for signatures.

**Japanese FTS5 Tokenization:**

The FTS5 query token limit is defined by `_MAX_FTS_TOKENS`, and Japanese tokens use Sudachi part-of-speech categories (`{"Noun", "Verb", "Adjective"}`, excluding particles and auxiliary verbs). Non-Japanese text is tokenized into runs of letters and digits of any script (accented Latin, Cyrillic, and Hangul included); an underscore or other punctuation separates tokens, matching how the `unicode61` index tokenizer splits text. Every token is double-quoted and the tokens are combined with OR, so a chunk matching any subset of the terms is returned and ranked by BM25 (chunks with more and rarer matched terms rank higher); `AND`/`OR`/`NOT`/`NEAR` in the user text act as literals, never operators. Tokens beyond the limit are dropped and the construction is logged at info level (original and used token counts, plus a truncated flag) on every call; FTS5 metacharacters (double quotes) and whitespace are removed from each token, and empty tokens are discarded. If no valid token remains, the builder returns an empty string and the search returns no hits without running a query. There is no recorded rationale or load-test data for the limit; it is a heuristic.

**Sudachi Lazy Loading:**

Sudachi is loaded upon first use (dictionary `core`, SplitMode `C`). `tokenize_pos_filter(text, keep_pos)` keeps only tokens whose part of speech is in `keep_pos`; it raises `RuntimeError` if tokenization fails.

**Deduplication:** `deduplicate_chunks(hits, max_per_doc)` limits hits per unique URL; its input must already be sorted in descending relevance.

`cosine_sim` is not a repository method; it is a shared helper in `rag.utils` — see [rag_02_09_ingestion_pipeline-shared-utilities.md](rag_02_09_ingestion_pipeline-shared-utilities.md).

### 7.2 RagScorer (`scripts/rag/repository.py`)

Merges multiple search result lists using RRF (Reciprocal Rank Fusion) via `rrf_merge` (static method).

### 7.3 RagLLM (`scripts/rag/llm_client.py`)

`RagLLM` provides MQE query expansion (`expand_queries`), Cross-Encoder reranking (`cross_encoder_rerank`), tool output summarization (`summarize_tool_result`), and context refining (`refine_context`); the module also provides `get_embedding`. Prompt templates and `MqeParseError` live in `scripts/rag/llm_prompts.py`; `RagExpansionError` and `RagRerankError` live in `scripts/rag/exceptions.py` (see [rag_05_04-error-handling-reference.md](rag_05_04-error-handling-reference.md)). Rerank score parsing is all-or-nothing: `_apply_rerank_scores` rejects a response that does not score every candidate exactly once with a numeric value in the 0-10 range, so `cross_encoder_rerank` raises `RagRerankError` instead of returning no result, and the stage-level RRF fallback is described in [rag_03_05_query_pipeline-augment-stages.md](rag_03_05_query_pipeline-augment-stages.md). `get_embedding` response contract: every element of the provider embedding must be numeric, finite, and within the float32 magnitude range; otherwise it raises `ValueError` naming the offending index, and the search stage counts that query as `embed_failed` (degraded).

Every query-time path that embeds retrieved chunk content into an LLM prompt sanitizes it through `format_chunk_content` and `chunk_label` (`scripts/rag/utils.py`), the single implementation point of the sanitize-then-truncate-then-flatten order and the title-or-url label rule: the three call sites — `refine_context` (refiner items: labeled, per-chunk truncated) and `_build_rerank_prompt` (rerank previews: single-line, unlabeled) in this module, and the augment stage's `_format_chunks` (injected block: untruncated, newlines preserved) — each call the shared helpers with their own explicit shape (see [rag_03_05_query_pipeline-augment-stages.md](rag_03_05_query_pipeline-augment-stages.md)). `summarize_tool_result` is a different trust boundary (agent tool output, not corpus chunks) and is not covered by this invariant. This invariant reduces risk at the formatting site; it does not make retrieved content trustworthy, because phrase matching is best-effort and the neutralized boundary markers are the structural control.

The in-process HTTP calls in this module (`RagLLM._call_llm`, `get_embedding`) pass `timeout=client.timeout` explicitly at each POST, inheriting the injected client's configured timeout (see [rag_05_01-configuration-reference.md](rag_05_01-configuration-reference.md)).

### 7.4 PipelineRunResult (`scripts/rag/types.py`)

Returned by `RagPipeline.run()`. Its fields are defined by the dataclass in `scripts/rag/types.py` (summary in [rag_04_dto-models-types.md](rag_04_dto-models-types.md)); the result origin (`result_source`) is carried by `SearchDiagnostics`, described in [rag_03_03_query_pipeline-context-and-diagnostics.md](rag_03_03_query_pipeline-context-and-diagnostics.md). The `augment_result` field carries the raw-chunk block the `AugmentStage` produced during the same `run()`, and `RagPipeline.augment()` reads it for the raw-chunk fallback.

## Keywords

- rag-repository
- rag-scorer
- rag-llm
- rag
