# AugmentStage writes its formatted block into a context field that no production path reads

## Priority
High

## Summary
`AugmentStage.run()` formats `ctx.reranked` and stores the result in `PipelineContext.augment_result` (`scripts/rag/stages/augment.py:54`, field declared at `scripts/rag/stage.py:51`), but nothing in `scripts/` ever reads that field: `PipelineRunResult` (`scripts/rag/types.py:35-42`) has no `augment_result`, and `RagPipeline.augment()` rebuilds the same block by calling `_format_chunks` directly (`scripts/rag/pipeline.py:45`, `:265`). The `PipelineContext` object is created inside `RagPipelineStageLifecycle.run()` (`scripts/rag/stage_lifecycle.py:117`) and discarded when that method returns. So the stage's product is dead state, while the stage still records a `success` status and a timing entry that read as "this stage produced the injected block" (`docs/21_rag/rag_03_05_query_pipeline-augment-stages.md:50`). The pipeline and the stage are two call sites of one formatter, and only the pipeline's call affects output.

## Background
Evidence label for every bullet: `Explicit in code`, verified by repository scan on 2026-12-14.

Write and declaration sites:
- `scripts/rag/stage.py:40-55` declares `PipelineContext`; `augment_result: str = ""` at `:51`.
- `scripts/rag/stages/augment.py:52-55` writes it: `ctx.augment_result = _format_chunks(ctx.reranked)` (`:54`) and `self._produced = bool(ctx.reranked)` (`:55`).
- `_format_chunks` is defined once at `scripts/rag/stages/augment.py:21-36`, with private marker aliases `_RAG_BLOCK_START` / `_RAG_BLOCK_END` at `:17-18` bound to the canonical `rag.utils` constants (`scripts/rag/utils.py:56-57`).

Read sites:
- `rg -n "augment_result" scripts` returns exactly two matches: `scripts/rag/stage.py:51` (declaration) and `scripts/rag/stages/augment.py:54` (write). No production read exists.
- `scripts/rag/types.py:35-42` (`PipelineRunResult`) carries `queries`, `search_results`, `merged`, `reranked`, `stage_results`, `diagnostics` - no `augment_result` - so the value cannot leave `RagPipelineStageLifecycle.run()` (`scripts/rag/stage_lifecycle.py:117-170`), which builds the context locally at `:117`.
- `scripts/rag/pipeline.py:44-45` imports the same formatter (`_format_chunks as _augment_format_chunks`) and `:265` calls it directly on `pipeline_result.reranked` to build the raw-chunk fallback the caller receives. `:245-246` returns `""` before that when `pipeline_result.reranked` is empty, so the stage's empty-marker block (`stages/augment.py:27-28`) is never returned either.
- Tests are the only readers: `tests/rag/test_rag_pipeline_stage.py:359-397,665-666` and `tests/rag/test_rag_stages.py:1337-1439` assert on `ctx.augment_result` (21 assertions).

Stage observability that survives the dead field:
- `scripts/rag/stage_lifecycle.py:126` instantiates `AugmentStage()` in the five-stage loop (`:119-127`), and `_record` (`:69-82`) writes a `StageResult` with `stage_name=stage.__class__.__name__` (`:76`) and a timing entry (`:73`).
- `scripts/rag/stages/augment.py:43-48` reports `degraded` with reason `no reranked results` when `ctx.reranked` is empty, so the stage status is derived from the same input the formatter consumed.
- Tests assert the record exists: `tests/rag/test_stage_lifecycle.py:101,232-237,263`, `tests/rag/test_stage_observability.py:115`, `tests/rag/test_pipeline_outcomes.py:247`.

Documented view:
- `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md:41-45` documents the format and ends with "- Stores in `ctx.augment_result`", and `:50` states the stage "reports its own status through the same stage loop as the other stages".
- `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md:34` lists `augment_result` as a `PipelineContext` field "written by `AugmentStage`", and `:53` explains that context state is kept "for debugging and inspection". No page states that no caller reads it.

## Problem
- The injected context block has two producers (the stage's write and `pipeline.py:265`'s direct call), and only one of them is observable to callers; a change made at the stage site does not reach production output.
- `StageResult` for `AugmentStage` reports success for work whose product is thrown away, which weakens the per-stage status the MCP service and diagnostics report (`scripts/rag/diagnostics.py:31-36`, `docs/21_rag/rag_03_01_query_pipeline-overview.md:54-55`).
- 21 test assertions lock a field that has no production contract, so they detect nothing a production failure would show.
- The field is documented as part of the pipeline context contract, so a reader cannot tell it is write-only.

## Reason for Change
- Correctness of the review conclusion: the pipeline's final formatting step is the only formatting path that affects output, and the current layout contradicts that.
- Observability honesty: either the stage genuinely produces the block, or the stage record must stop implying it does.
- Test value: assertions on unread state can be replaced by assertions on the value the service actually returns.

## Implementation Intent
Two coherent options; the owner must pick one before implementation.

Option A (recommended by this review): make the stage the producer.
- Add `augment_result: str` to `PipelineRunResult` (`scripts/rag/types.py:35-42`) and populate it in `RagPipelineStageLifecycle.run()` from `ctx.augment_result` (`scripts/rag/stage_lifecycle.py:162-170`).
- Replace `scripts/rag/pipeline.py:265` with the value from `pipeline_result`, keeping the `:245-246` empty-`reranked` guard so `""` is still returned when there are no hits, and keeping the refiner path at `:248-264` unchanged.
- Remove the `_augment_format_chunks` import at `scripts/rag/pipeline.py:44-45`, leaving `scripts/rag/stages/augment.py:21` as the single call site of the formatter inside the pipeline boundary.

Option B: delete the write-only field.
- Drop `augment_result` from `PipelineContext` (`scripts/rag/stage.py:51`) and the assignment at `scripts/rag/stages/augment.py:54`, keeping `_produced` (`:44`, `:48`, `:55`) so the status record stays, and keep `pipeline.py:265` as the only formatter call.

Do not mix them: Option A changes the `PipelineRunResult` contract, Option B removes a context field, and the test updates differ.

## Target Files or Areas
- `scripts/rag/stages/augment.py` (`:21-36`, `:43-55`)
- `scripts/rag/stage.py` (`:40-55`)
- `scripts/rag/stage_lifecycle.py` (`:117`, `:119-127`, `:162-170`)
- `scripts/rag/pipeline.py` (`:44-45`, `:245-246`, `:265`)
- `scripts/rag/types.py` (`:35-42`)
- `tests/rag/test_rag_pipeline_stage.py` (`:347-421`, `:635-666`), `tests/rag/test_rag_stages.py` (`:1317-1439`), `tests/rag/test_stage_lifecycle.py` (`:93-101`, `:232-237`, `:263`), `tests/rag/test_stage_observability.py` (`:105-115`), `tests/rag/test_pipeline_outcomes.py` (`:247`), `tests/rag/test_rag_pipeline.py` (`:150-300`, `:599-603`)
- `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md` (`:41-50`), `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md` (`:34`), `docs/21_rag/rag_03_01_query_pipeline-overview.md` (`:54-55`)

## Required Changes
- Exactly one production path must build the injected raw-chunk block after the change; the second call site must be removed, not merely commented.
- Preserve output bytes for the raw-chunk path: `tests/rag/test_rag_pipeline.py:599-603` records a golden literal from `_format_chunks`, and it must still pass.
- Preserve the empty-`reranked` contract: `RagPipeline.augment()` returns `""` when there are no reranked hits (`scripts/rag/pipeline.py:245-246`), not the empty marker block that `scripts/rag/stages/augment.py:27-28` produces.
- Preserve `PipelineOutcome` derivation (`scripts/rag/pipeline.py:172-176`, `:257-261`): the refiner record joins `last_stage_results` after `run()`, and this issue does not change that order.
- If Option A is chosen, `PipelineRunResult` becomes the place where the final block leaves the lifecycle, and `docs/21_rag/rag_04_dto-models-types.md:97` must describe the new field.

## Constraints
- No change to the boundary markers, their neutralization, or the sanitizer call order in `_format_chunks` (`scripts/rag/utils.py:56-74`, `scripts/rag/stages/augment.py:21-36`); the security invariant documented at `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md:64` stays as written.
- Do not fold the duplicated formatting logic at `scripts/rag/llm_client.py:238-254` or `scripts/rag/llm_prompts.py:209-215` into this change; that consolidation is `piprev002`.
- Do not change the five-stage loop order (`scripts/rag/stage_lifecycle.py:119-127`) or the `StageStatus` vocabulary (`scripts/rag/enums.py:31-38`).
- Under Option B, `AugmentStage` must keep a non-vacuous `get_status`; a status-only stage that formats nothing is acceptable only if its reason still reflects why no block was produced.

## Acceptance Criteria
- `rg -n "augment_result" scripts` returns no match after Option B, or returns only the declaration, the stage write, the lifecycle read, and the `PipelineRunResult` field after Option A - in either case a production read exists and is named in `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md`.
- `rg -n "_format_chunks" scripts/rag/pipeline.py` returns no match under Option A.
- `uv run pytest tests/rag -q`, `uv run ruff check .`, `uv run mypy scripts`, and `PYTHONPATH=scripts uv run lint-imports` stay green, and `tests/rag/test_rag_pipeline.py::test_format_chunks_output_golden_parity` still passes.
- The chosen option is stated in the commit message, with the option label (A or B) so the decision is recoverable from history.

## Testing Expectations
- Move the assertions that currently read `ctx.augment_result` to the value the caller receives: assert on `PipelineRunResult.augment_result` (Option A) or on `RagPipeline.augment()`'s return string (Option B). `tests/rag/test_rag_pipeline_stage.py:359-397` and `tests/rag/test_rag_stages.py:1337-1439` are the places to rewrite, not delete.
- Keep the injection-sanitization regressions (`tests/rag/test_rag_stages.py:1425-1439`, `tests/rag/test_rag_pipeline_stage.py:376-397`): they must still assert that a marker or a forbidden phrase cannot survive into the block the pipeline returns.
- Add one regression that a long-lived pipeline returns a block built from the current request's reranked hits only, so a future refactor cannot reintroduce a stale context read.
- Run the mutation-sensitive pair together: `uv run pytest tests/rag/test_rag_pipeline.py tests/rag/test_rag_pipeline_stage.py tests/rag/test_rag_stages.py tests/rag/test_stage_lifecycle.py -q`.

## Documentation Impact
- `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md:41-50`: state who consumes the block and what the stage status means under the chosen option.
- `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md:34,53`: update the `PipelineContext` field list, or state that `augment_result` no longer exists.
- `docs/21_rag/rag_03_01_query_pipeline-overview.md:54-55`: the augment row must match the chosen producer.
- `docs/21_rag/rag_04_dto-models-types.md:97`: only if Option A adds a `PipelineRunResult` field.
- Applies under the `docs/00_index.md` task-scope mapping for the `docs/21_rag/rag_03_*` query-pipeline pages.

## Out of Scope
- Consolidating the three chunk-formatting sites (`piprev002`).
- The refiner module layout and its unused diagnostics state (`piprev003`).
- The `StageResult.stage_name` vocabulary and stage-status semantics (`piprev010`).
- The boundary-marker sanitization rules and their values, which are settled by `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md:64` and the existing ADR record.

## Dependencies
- `piprev002` should land after this issue, so the formatter consolidation has one pipeline-side caller to consolidate against.
- `piprev010` also edits `scripts/rag/stage.py` and `scripts/rag/stage_lifecycle.py`; sequence them as separate commits to keep each diff reviewable.
- `piprev013` (module merges) may move `scripts/rag/types.py` and `scripts/rag/stage.py`; land either order, but do not combine a merge commit with this behavior change.

## Unresolved Questions
- Whether `ctx.augment_result` is deliberately kept for REPL-side or debug inspection, in the same spirit as `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md:53` says about `stage_results`: `不明`. No document names a consumer.
- Whether the MCP service or any external consumer reads a stage block beyond the tool response built from `last_outcome` and `get_diagnostics()` (`scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py:49-51`, `scripts/rag/pipeline.py:268-282`): `不明` for external clients, confirmed for this repository.
- Whether the golden-literal parity test (`tests/rag/test_rag_pipeline.py:599-603`) is allowed to move with the call site under Option A: `不明`; it depends on whether the owner treats that test as pinning the function or pinning the pipeline output.

## AI Implementation Instruction
First re-verify the two facts that drive the choice: run `rg -n "augment_result" scripts tests docs` and confirm the only `scripts/` matches are `scripts/rag/stage.py:51` and `scripts/rag/stages/augment.py:54`, and run `rg -n "_format_chunks" scripts` and confirm `scripts/rag/pipeline.py:265` is the production caller. Then implement one option only, in one commit, and update the tests that assert on the moved value rather than deleting them. Confirm the raw-chunk output is byte-identical by running the golden-parity test before and after. Do not change `_format_chunks`'s sanitization order, the marker constants, or the stage loop order in the same commit.

## Traceability
- Finding: write-only pipeline context field and duplicated formatter call site in the augment stage.
- Evidence: `scripts/rag/stage.py:51`; `scripts/rag/stages/augment.py:17-18,21-36,43-55`; `scripts/rag/stage_lifecycle.py:117,119-127,162-170`; `scripts/rag/pipeline.py:44-45,245-246,265`; `scripts/rag/types.py:35-42`; `scripts/rag/utils.py:56-57`; `tests/rag/test_rag_pipeline_stage.py:359-397,665-666`; `tests/rag/test_rag_stages.py:1337-1439`; `tests/rag/test_stage_lifecycle.py:101,232-237,263`; `tests/rag/test_stage_observability.py:115`; `tests/rag/test_pipeline_outcomes.py:247`; `tests/rag/test_rag_pipeline.py:599-603`; `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md:41-50`; `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md:34,53`.
- Related done work: `refactor_005`, `refactor_006` (RAG concern-module merges), `ragcrv006` (chunk settings collaborator), `ragrev014` (fetch_host delegation).
- Related open issues: `piprev002`, `piprev003`, `piprev010`, `piprev013`.
