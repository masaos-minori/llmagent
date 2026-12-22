# Report min_score_applied from the path that actually filtered scores

## Priority
Medium

## Summary

`RagPipelineStageLifecycle.run` builds `TwoStageFetchResult` with `min_score_applied=self._cfg.rag_min_score` unconditionally, but the score filter runs only inside `cross_encoder_rerank` when rerank executes; `_rerank_fallback` (used when `use_rerank=False` and on rerank failure) slices and deduplicates with no score filter. Every rerank-degraded run therefore reports the configured threshold as applied when nothing filtered.

## Background

`scripts/rag/stage_lifecycle.py` constructs `TwoStageFetchResult(hits=ctx.reranked, min_score_applied=self._cfg.rag_min_score, ...)` with no condition. `scripts/rag/stages/rerank.py` `_rerank_fallback` is "slice + dedup" with no filter, used when `use_rerank=False` and as the `RagRerankError` fallback. The only filter is `scripts/rag/llm_client.py` `cross_encoder_rerank`'s `if rag_min_score > 0.0:` branch. `PipelineDiagnostics.to_dict` exports `fetch_result.min_score_applied` and the service builds `selected_hits` from the same object. Production `config/rag_pipeline_mcp_server.toml` sets `rag_min_score = 2.0` with `use_rerank = true`. `scripts/rag/models_data.py` documents `min_score_applied` as "rag_min_score used (0.0 = no score filter)" — the sentinel the lifecycle never writes.

Adversarial verification (2026-12-22, against current source):

- `Explicit in code` (confirmed): `stage_lifecycle.py` builds `TwoStageFetchResult(..., min_score_applied=self._cfg.rag_min_score, ...)` unconditionally; `_rerank_fallback` has no score filter; the only filter is `cross_encoder_rerank`'s `if rag_min_score > 0.0:` branch.
- `Explicit in code` (new, a third unfiltered path): the lifecycle records the rerank stage as SKIPPED with `dependency_failed:<stage>` when an upstream stage fails (`RagPipelineStageLifecycle.run`), and `ctx.reranked` stays empty. The configured threshold is reported although no filter ran. The issue lists only `use_rerank=False` and the rerank-failure fallback.
- `Explicit in code` (new, edge): `cross_encoder_rerank` returns `[]` before any LLM call when `candidates` is empty, so a run with no merged hits completes the rerank path without evaluating a score. This issue treats a rerank call that returned as "filter applied" (the filter is vacuously applied); the empty case reports the configured value.
- `Verified by test` (new, correction): the existing `test_min_score_applied_in_fetch_result` (`tests/rag/test_stage_lifecycle.py`) patches `_run_stage` and builds its config with `rag_min_score=0.0`, so it passes for the old and any new implementation; it does not pin the behavior. The new tests must use a non-zero `rag_min_score` to distinguish the paths.
- `Documentation only` (checked): no document under `docs/` mentions `min_score_applied`, so no document update is needed; the field comment in `scripts/rag/models_data.py` already states the 0.0 sentinel.
- `Explicit in code` (design evidence): `PipelineContext` is the existing channel from a stage to the lifecycle (`ctx.reranked`, `ctx.augment_result`, `ctx.search_diagnostics`), and the lifecycle already reads `ctx.search_diagnostics` into its result, so a stage-set field on the context follows the established pattern.

## Problem

The diagnostics field misstates the filter exactly in the degraded paths operators investigate, and consumers cannot distinguish score-filtered hits from unfiltered fallback hits.

## Reason for Change

Diagnostics must report what the executed path did; the field already defines the 0.0 sentinel for "no filter" and the lifecycle simply never uses it.

## Implementation Intent

Make the rerank stage record the value actually applied on the shared `PipelineContext`: a `min_score_applied` field that defaults to `0.0` (no filter) and that `RerankStage.run` sets to `cfg.rag_min_score` only after `cross_encoder_rerank` returned. The lifecycle builds `TwoStageFetchResult` from `ctx.min_score_applied`. The `0.0` default makes every path that never reaches the filter correct by construction: `use_rerank=False`, the rerank-failure fallback, and a stage SKIPPED after an upstream failure.

## Target Files or Areas

- `scripts/rag/stages/rerank.py` (`RerankStage.run`, `_rerank_fallback`)
- `scripts/rag/stage_lifecycle.py` (`TwoStageFetchResult` construction)
- `scripts/rag/stage.py` (`PipelineContext`, one new field)
- `scripts/rag/models_data.py` (field semantics, reference)
- `tests/rag/test_rag_stages.py`, `tests/rag/test_stage_lifecycle.py`

## Required Changes

- `min_score_applied` reflects the executed path in both rerank and fallback runs.
- Tests pin the value, with a non-zero `rag_min_score`, for: rerank active, `use_rerank=False`, rerank-failure fallback, and rerank SKIPPED after an upstream stage failure. The existing weak lifecycle test is replaced by one that fails on the old behavior.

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
- Order: before `issues/20261221-041236_ragrev002_pipeline-last-state-shared.md` (both change the fetch-result construction in `scripts/rag/stage_lifecycle.py`). Related, same file `scripts/rag/stage.py`: `issues/20261221-041238_ragrev004_dead-prompt-stage-exports.md` (`__all__` only; no logical conflict).

## Unresolved Questions

- Boolean versus sentinel: the 0.0 sentinel is selected (decision taken on 2026-12-22 on the recommendation that it is already the documented contract in `models_data.py` and needs no `PipelineDiagnostics.to_dict` key change); an explicit `score_filter_applied` boolean stays a possible later issue if consumers need to tell a configured 0.0 from a skipped filter (`Needs confirmation`).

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
