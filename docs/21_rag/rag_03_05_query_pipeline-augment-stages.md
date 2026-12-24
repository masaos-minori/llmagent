---
title: "RAG Query Pipeline - Augment Stages"
area: rag
tags:
  - rerank-stage
  - augment-stage
related:
  - rag_00_document-guide.md
  - rag_01_system_overview.md
  - rag_03_01_query_pipeline-overview.md
  - rag_03_04_query_pipeline-search-stages.md
  - rag_03_03_query_pipeline-context-and-diagnostics.md
  - rag_04_dto-models-types.md
  - rag_05_01-configuration-reference.md
  - rag_03_06_query_pipeline-helpers-and-cache.md
  - adr_02_06_009_rag-fts5-text-separation.md
---


# RAG Query Pipeline - Augment Stages

## System Overview → [rag_01_system_overview.md](rag_01_system_overview.md)
## Configuration → [rag_05_01-configuration-reference.md](rag_05_01-configuration-reference.md)
## Type Definitions → [rag_04_dto-models-types.md](rag_04_dto-models-types.md)

---

## 5. Stage Details

### 5.4 RerankStage

- `use_rerank=False`: Returns top `rag_top_k` in RRF order (sliced) + `deduplicate_chunks`
- `use_rerank=True`: `RagLLM.cross_encoder_rerank(query, candidates, top_k, rag_min_score)`; raises `RagRerankError` if the LLM fails or if the score response is invalid. Parsing is all-or-nothing in `scripts/rag/llm_prompts.py::_apply_rerank_scores`: the response must contain exactly one numeric score in the 0-10 range for every candidate id 1..N, and a duplicate, missing, unknown, out-of-range, or non-numeric value raises `RagRerankError` naming the rejection class and candidate id rather than defaulting a single candidate. No candidate content appears in the exception message.
- Filters by `rag_min_score`; on `RagRerankError`, `RerankStage.run()` falls back to the RRF-ranked results (see below)
- Deduplication: `deduplicate_chunks(hits, max_chunks_per_doc)` limits the number of hits per URL. It requires input sorted by descending relevance and is applied after reranking (not before), so only the top chunks per document remain.

**Exception Catching Location:** `RerankStage.run()` catches `RagRerankError` (defined in `scripts/rag/exceptions.py`; it derives from `RagLayerError`, not from `RuntimeError`) and falls back to the RRF-ranked results, sliced to `rag_top_k` and deduplicated, recording the fallback reason `rerank_exception`; the stage reports status `degraded`. With `use_rerank=false` the stage reports `disabled` (a configured disablement, not degradation). Any other exception propagates to `RagPipelineStageLifecycle._run_stage()`, which catches `RuntimeError`, `sqlite3.OperationalError`, `httpx.HTTPStatusError`, `httpx.RequestError`, and `TimeoutError` and converts them into `StageResult(status="failure", fallback_reason=<exception_message>)`. The pipeline as a whole does not stop on such an exception: the failed stage is recorded, and every stage after it is recorded as `skipped` with the reason `dependency_failed:<failed stage class name>` instead of running. A rerank fallback is not a failure, so the stage after it still runs.

### 5.5 AugmentStage

AugmentStage formats `ctx.reranked` for the LLM. `_format_chunks` (`scripts/rag/stages/augment.py`) is the sole block formatter, composing each chunk through `format_chunk_content` and `chunk_label` (`scripts/rag/utils.py`), the shared implementation point of the chunk rendering rule, and it is called by `AugmentStage` only; the produced block is carried out of the stage loop as `PipelineRunResult.augment_result` (`scripts/rag/stage.py`), and `RagPipeline.augment()` reads that value for the raw-chunk fallback instead of calling the formatter.

- Formats each chunk as `[Source: {label} | {url}]\n{format_chunk_content(content)}`: `chunk_label()` applies the title-or-url rule — both inputs first pass through the single-line `sanitize_field()` helper, so the boundary markers are neutralized, injection phrases are replaced, and line breaks and control characters are collapsed to spaces, and the sanitized url stands in when the sanitized title is empty — and `format_chunk_content(c.content)` sanitizes the content with no truncation and newlines preserved.
- Concatenates with `\n\n---\n\n` and wraps with `[RAG_CONTEXT_START]` / `[RAG_CONTEXT_END]`
- Stores in `ctx.augment_result`; the stage lifecycle copies the value into `PipelineRunResult.augment_result` (`scripts/rag/stage_lifecycle.py`), which `RagPipeline.augment()` consumes
- Sanitizes content inside `format_chunk_content()`, which applies `rag.utils.sanitize_document()` first — the shared sanitize-then-truncate-then-flatten contract, with no truncation or flattening at this site
- If `reranked` is empty, returns `[RAG_CONTEXT_START]\n\n[RAG_CONTEXT_END]`
- Refined path: `refine_reranked_chunks()` (`scripts/rag/pipeline_refiner.py`) produces the refined text by compressing the reranked hits through `RagLLM.refine_context()`, then passes the model output through `sanitize_document_full` and wraps the sanitized text with the same `[RAG_CONTEXT_START]` / `[RAG_CONTEXT_END]` markers, so the refined path produces the same outer structure as the raw-chunk path. Marker neutralization runs before the wrap, so a marker inside the model output cannot close the boundary. The detection categories and per-category counts are logged without document text. This is risk reduction at the formatting site, not a claim that retrieved content is trustworthy.

**Stage Status (Explicit in code):** AugmentStage reports its own status through the same stage loop as the other stages, so its result carries a status and timings: `success` when the formatting produced a block from non-empty `ctx.reranked`, and `degraded` with reason `no reranked results` when `ctx.reranked` is empty (the empty boundary block is still stored in `ctx.augment_result` and carried in `PipelineRunResult.augment_result`, while `RagPipeline.augment()` returns `""` for empty `reranked` before reading the block).

**Content-only Invariance Rule:** AugmentStage only formats `content` and never uses `normalized_content`. Meaning: AugmentStage formats and outputs only the raw `content` field, never the search-normalized `normalized_content` field. Rationale: FTS5 indexes `COALESCE(normalized_content, content)`, so `content` alone is always a complete, valid representation, while `normalized_content` is a lossy, non-reconstructible derivative (per ADR-009). Scope: This rule applies specifically to AugmentStage's output formatting, not to the search/indexing layer, which does use `normalized_content` when present. Limitation: For Japanese content, the LLM-facing output does not benefit from Sudachi normalization (stopword removal, etc.) since only the raw `content` is shown. See [ADR-009](../10_adr/adr_02_06_009_rag-fts5-text-separation.md) for rationale, alternatives, and tradeoffs.

**sanitize_document() Contract:** Content sanitization applied before formatting. The function removes known prompt-injection patterns from retrieved chunk content, covering named phrase categories: "ignore instructions" variants, a "system:" prefix, a "[SYSTEM OVERRIDE]" directive, "disregard instructions" variants, and a "new instructions:" directive. It also replaces the `[RAG_CONTEXT_START]` and `[RAG_CONTEXT_END]` marker strings themselves, matched case-insensitively with optional whitespace inside the brackets, so retrieved text cannot close or reopen the context block. Each matched pattern is replaced with the literal string `[REMOVED]` (not deleted entirely). The function returns a plain `str` containing the sanitized text.

This differs from `sanitize_document_full()`, which also returns a `SanitizeResult` audit trail. Every query-time path that embeds retrieved chunk content into an LLM prompt sanitizes it with `sanitize_document`, and since piprev002 that sanitizer is reached at the formatting sites only through the shared helpers `format_chunk_content` and `chunk_label` (`scripts/rag/utils.py`): the three renderings — `scripts/rag/stages/augment.py::_format_chunks` (injected block: untruncated, newlines preserved), `scripts/rag/llm_client.py::RagLLM.refine_context` (labeled, per-chunk truncated items), and `scripts/rag/llm_prompts.py::_build_rerank_prompt` (single-line, unlabeled preview) — each call the shared helpers with their own explicit shape, and the divergence between the three shapes is intentional (the refiner and rerank helpers are described in [rag_03_06_query_pipeline-helpers-and-cache.md](rag_03_06_query_pipeline-helpers-and-cache.md)). `AugmentStage` does not consume the audit trail.

**Limitations:** Phrase matching is best-effort. Matching is case-insensitive but not semantic — it cannot detect novel or paraphrased injection attempts outside its pattern list, and look-alike or zero-width characters are not normalized. The structural boundary is the control: the boundary markers are neutralized wherever untrusted text is embedded, and the header fields are collapsed to a single line, so retrieved text cannot open, close, or fake a block boundary regardless of what the phrase list matches.

### 5.6 AugmentRefiner Class (`scripts/rag/augment.py`)

**Purpose:** Owns context refinement related state and behavior extracted from `RagPipeline`. Dependencies (`RagConfig`, optional status callback, optional `RagLLM`) are injected through the constructor.

The optional constructor parameters fall into two categories by consequence of omission:

- **Observational callback** (`on_status`): purely informational — it forwards data to an external caller and has no effect on `AugmentRefiner`'s own refiner behavior if omitted. Leaving it as its no-op default means the caller loses visibility into those events but nothing else changes.
- **Functionally required** (`llm`): omitting `llm` while `run_refiner()` is invoked with `use_refiner=true` raises `ValueError` at call time; there is no silent degradation.

#### Methods

##### `run_refiner(reranked, query)` — Context refinement

Returns `RefineResult` produced by `refine_reranked_chunks()` (`scripts/rag/pipeline_refiner.py`): `text` is the summarized context, or `None` on failure (raw chunks are then used); `reason` is the failure reason, `None` on success.

Raises `ValueError` if `llm` dependency not injected.

Return value: the `RefineResult` together with its own `StageResult` record (`RefinerRun`), recorded under the `refiner` stage name with status `success` when it produced text or `degraded` when it handed over to the raw chunks. It logs at INFO level when the refiner hands over and holds no state across calls.

#### Integration with RagPipeline

`RagPipeline` instantiates `AugmentRefiner` via constructor injection and delegates refiner operations to it. The class holds no per-request state, so overlapping requests on a shared pipeline cannot see each other's refiner record; `RagPipeline` merges the returned record with the run's stage results and exposes the diagnostics through `get_diagnostics()` (see [rag_03_03_query_pipeline-context-and-diagnostics.md](rag_03_03_query_pipeline-context-and-diagnostics.md)).

#### Refiner Fallback Reasons

If summarization fails with `use_refiner=true`, `augment()` falls back to raw chunk formatting. The failure reason is recorded in the refiner `StageResult` and in `get_diagnostics()["fallback_reasons"]`, which reports only `degraded` stage results (`disabled` and `skipped` are not degradation).

| Reason | Condition |
|---|---|
| `refiner_returned_empty` | LLM response content is `""` or whitespace after `.strip()`. The `if refined:` guard evaluates to `False`. Common causes: rejection due to content policy, empty LLM generation, or prompt format without extractable key points. |
| `refiner_exception: {e}` | An `httpx.HTTPStatusError`, `httpx.RequestError`, or `ValueError` occurred during the LLM call. The exception message is included in the reason string. No retries are performed. |

**No-retry Policy**: Refiner failures are treated as non-critical quality degradations — allowing raw chunks as output. The refiner call is not retried (`scripts/rag/pipeline_refiner.py`). If degraded output cannot be tolerated, completely disable the refiner by setting `use_refiner=false`.

Both reasons can be verified as follows:

- An INFO record (augment: refiner fallback (reason=...)) is issued, but is currently not emitted (known gap: the logger has no handler)
- Available via `pipeline.get_diagnostics()["fallback_reasons"]`, `["refiner_fallback_count"]`, and `["refiner_exception_count"]`

**Refiner counters in `get_diagnostics()` (`scripts/rag/pipeline.py`):**

| Key | Description |
|---|---|
| `refiner_fallback_count` | Number of times the refiner stage recorded status `degraded` |
| `refiner_returned_empty` | Count of the above where `fallback_reason == "refiner_returned_empty"` |
| `refiner_exception_count` | Count of the above where `fallback_reason` starts with `"refiner_exception:"` |
| `refiner_exception` | Boolean indicating if `refiner_exception_count > 0` |

## Keywords

- rerank-stage
- augment-stage
- refiner-fallback
- rag
