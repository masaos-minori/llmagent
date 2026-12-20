# Report min_score_applied from the path that actually filtered scores

## Priority
Medium

## Summary

`RagPipelineStageLifecycle.run` builds `TwoStageFetchResult` with `min_score_applied=self._cfg.rag_min_score` unconditionally, but the score filter runs only inside `cross_encoder_rerank` when rerank executes; `_rerank_fallback` (used when `use_rerank=False` and on rerank failure) slices and deduplicates with no score filter. Every rerank-degraded run therefore reports the configured threshold as applied when nothing filtered.

## Background

`scripts/rag/stage_lifecycle.py` constructs `TwoStageFetchResult(hits=ctx.reranked, min_score_applied=self._cfg.rag_min_score, ...)` with no condition. `scripts/rag/stages/rerank.py` `_rerank_fallback` is "slice + dedup" with no filter, used when `use_rerank=False` and as the `RagRerankError` fallback. The only filter is `scripts/rag/llm_client.py` `cross_encoder_rerank`'s `if rag_min_score > 0.0:` branch. `PipelineDiagnostics.to_dict` exports `fetch_result.min_score_applied` and the service builds `selected_hits` from the same object. Production `config/rag_pipeline_mcp_server.toml` sets `rag_min_score = 2.0` with `use_rerank = true`. `scripts/rag/models_data.py` documents `min_score_applied` as "rag_min_score used (0.0 = no score filter)" — the sentinel the lifecycle never writes.

## Problem

The diagnostics field misstates the filter exactly in the degraded paths operators investigate, and consumers cannot distinguish score-filtered hits from unfiltered fallback hits.

## Reason for Change

Diagnostics must report what the executed path did; the field already defines the 0.0 sentinel for "no filter" and the lifecycle simply never uses it.

## Implementation Intent

Make the rerank stage (or lifecycle) record the value actually applied: `RerankStage` returns/knows whether `_rerank` filtered (report `cfg.rag_min_score`) or `_rerank_fallback` ran (report `0.0`), and the lifecycle builds `TwoStageFetchResult` from that value.

## Target Files or Areas

- `scripts/rag/stages/rerank.py` (`RerankStage.run`, `_rerank_fallback`)
- `scripts/rag/stage_lifecycle.py` (`TwoStageFetchResult` construction)
- `scripts/rag/models_data.py` (field semantics, reference)
- `tests/rag/test_rag_stages.py`, `tests/rag/test_stage_lifecycle.py`

## Required Changes

- `min_score_applied` reflects the executed path in both rerank and fallback runs.
- Tests pin the value for: rerank active, `use_rerank=False`, and rerank-failure fallback.

## Constraints

- Rerank and fallback result content unchanged (this is the reported metadata, not the filtering).
- `PipelineDiagnostics.to_dict` key shape unchanged.

## Acceptance Criteria

- A fallback-run test asserts `min_score_applied == 0.0` in the exported diagnostics.

## Testing Expectations

Targeted pytest on `tests/rag/test_rag_stages.py` and `tests/rag/test_stage_lifecycle.py`. No full-suite run.

## Documentation Impact

If RAG diagnostics docs describe `min_score_applied`, confirm the semantics sentence matches the executed-path rule.

## Out of Scope

Threshold tuning; rerank scoring semantics; diagnostics keys beyond this field.

## Dependencies

- `issues/done/20261108-131010_ragrev004_search-bm25-coupling.md` (landed) — the search-leg shape this diagnostics field summarizes.

## Unresolved Questions

- Whether to add an explicit `score_filter_applied` boolean instead of the 0.0 sentinel is an API taste choice (`Needs confirmation`; the sentinel already exists in the field comment).

## AI Implementation Instruction

Use the existing 0.0 sentinel unless the owner records the boolean choice; one value threaded from the stage that produced the list.

## Traceability

- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-041237
- **Related target files**: `scripts/rag/stage_lifecycle.py`, `scripts/rag/stages/rerank.py`
