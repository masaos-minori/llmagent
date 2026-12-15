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

## Adversarial Verification (2026-12-15)
- Confirmed (write-only field): `rg -n "augment_result" scripts` returns exactly `scripts/rag/stage.py:51` (declaration) and `scripts/rag/stages/augment.py:54` (write). `PipelineRunResult` (`scripts/rag/types.py:34-43`) declares six fields (`queries`, `search_results`, `merged`, `reranked`, `stage_results`, `diagnostics`) and no `augment_result`. `RagPipelineStageLifecycle.run()` builds `PipelineContext` at `scripts/rag/stage_lifecycle.py:117` and returns the DTO at `:163-170`, so the context is discarded. `AugmentStage()` is instantiated at `scripts/rag/stage_lifecycle.py:126` inside the five-stage loop (`:119-127`), and `_record` (`:64-81`) writes the timing entry (`:73`) and the `StageResult` (`:74-81`).
- Confirmed (single production caller): `scripts/rag/pipeline.py:44-46` imports `_format_chunks as _augment_format_chunks` and `:265` is the only production call; `:245-246` returns `""` for empty `reranked`, so the stage's empty marker block (`scripts/rag/stages/augment.py:27-28`) is never returned. `rg -n "\.augment\(" scripts` returns one production call: `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py:199` (through `_augment_or_convert`, `:190-203`). No other `scripts/` path consumes the block; `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py:164-188` ships `selected_hits` from `pipeline.last_fetch_result.hits`, not from a formatted block.
- Correction (line drift): `PipelineRunResult` is `scripts/rag/types.py:34-43` (decorator `:34`, fields `:38-43`), not `:35-42`; the pipeline import block is `scripts/rag/pipeline.py:44-46`, not `:44-45`.
- Correction (assertion count): 19 assertions read the field, not 21. `tests/rag/test_rag_pipeline_stage.py`:359,371,372,396,397,420,421,665,666 (9); `tests/rag/test_rag_stages.py`:1337,1338,1339,1350,1363,1378,1393,1408,1422,1439 (10). The 4 `augment_result` matches in `tests/rag/test_stage_lifecycle.py` (`:232-237`) are the local name `augment_results` over `result.stage_results`, not reads of the field, so that file is evidence-only.
- Correction (test import path, resolves Unresolved Question 3): `tests/rag/test_rag_pipeline.py:16-22` imports `_format_chunks` and `_RAG_BLOCK_START` / `_RAG_BLOCK_END` from `rag.stages.augment`, not from `rag.pipeline`, and no test patches `rag.pipeline._augment_format_chunks`. The golden-parity test (`tests/rag/test_rag_pipeline.py:599-611`) pins the function, so it does not move with the pipeline call site under either option; its 12 function-level tests (`:150-300`) pass unchanged.
- Correction (docs target): `docs/21_rag/rag_03_01_query_pipeline-overview.md:52-56` is the `augment()` result-chain table and has no augment-stage row; its "3. Raw Chunks" row documents the pipeline-side formatter and stays correct under Option A. The statement that must change is `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md:41` ("both AugmentStage and the raw-chunk fallback in `RagPipeline.augment()` call it"), together with `:45` and `:50`.
- Narrowed (the stage record is not only cosmetic): `derive_outcome` (`scripts/rag/pipeline.py:52-76`) maps any `degraded` `StageResult` to `PipelineOutcome.DEGRADED` when results exist (`:74-75`), so `AugmentStage`'s status already reaches `last_outcome` and the MCP tool result. Under Option B the stage keeps the record but produces nothing for it; under Option A the record describes the value the pipeline returns.
- New finding (Option A cost the Issue does not list): `PipelineRunResult` is constructed at 9 sites - 1 in `scripts/rag/stage_lifecycle.py:163` and 8 in tests (`tests/rag/test_pipeline_refiner_fallback_counters.py:101,130,159,188`; `tests/rag/test_rag_quality_regression.py:270,311,352`; `tests/rag/test_rag_pipeline.py:362`). All 8 use keyword arguments and pass `reranked=[]`, so `scripts/rag/pipeline.py:245-246` short-circuits before the block is read. A required field forces those 8 sites to state `augment_result=""`; a defaulted `""` keeps them compiling but lets a future mock with non-empty `reranked` return an empty block silently.
- New finding (blocking cost of Option B the Issue does not list): `tests/rag/test_rag_pipeline_stage.py::TestAugmentStage::test_augment_stage_content_only_invariant` asserts on `ctx.augment_result` (`:420-421`) and is cited as an ADR invariant test at `docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md:231` (INV-10) and `docs/10_adr/adr_01_index.md:234`; `.github/run_cited_adr_tests.py` runs it. Option B deletes the field that cited test asserts on and forces an ADR citation change; Option A keeps it valid.
- Resolved (was Unresolved Question 1, `不明`): no document names a consumer of `augment_result`. `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md:34` lists the field without a consumer, and `:53` states the debug-retention purpose only for `stage_results` ("also stored in `PipelineContext.stage_results` for debugging and inspection"), so the "deliberately kept for inspection" reading has no documentary support.
- Resolved (was Unresolved Question 2, `不明` for this repository): `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md:49` states that `selected_hits` is pipeline-internal and not exposed on any HTTP endpoint, and the MCP service response fields are `augmented_text` and `selected_hits` (`scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py:184-188`, `docs/21_rag/rag_03_03...:49`). External clients remain `不明`; nothing in this repository can read a stage block.
- Confirmed docs target and one omission: `docs/21_rag/rag_04_dto-models-types.md:97` lists the six `PipelineRunResult` fields, so Option A must add the new field there. `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md:68-70` is a second page that documents `PipelineRunResult` and is not listed in this Issue's Documentation Impact.
- Not affected: the sanitization invariant and marker values (`docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md:64`, `scripts/rag/utils.py:56-57`), `_format_chunks` internals (`scripts/rag/stages/augment.py:21-36`), and the five-stage loop order. `tools/check_module_size.py` reports ALL OK at HEAD (largest affected source file: `scripts/rag/pipeline.py` 11993 B), `tools/check_docstrings.py` grandfathered rows `tools/check_docstrings_baseline.txt:227` (`rag/pipeline.py`) and `:235` (`rag/types.py`) stay untouched, and `PYTHONPATH=scripts uv run lint-imports` keeps 10 contracts.
- Consumer scan (`uv run python tools/scan_change_consumers.py --seed PipelineRunResult --seed augment_result --seed _format_chunks`): 16 `scripts/` candidates, 45 test candidates, 11 docs candidates, 10 ADR test citations; no `scripts/` consumer outside `rag/`. Testmon state: five test modules recorded execution against `scripts/rag/stages/augment.py`.
- Out-of-scope observation: `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md:70` states that `SearchDiagnostics` carries a `result_source`, and `rg -n "result_source" scripts` returns no match - a stale docs claim that belongs to the docs-drift issue, not to this one.

## Proposed Realization Approach
Option A is recommended, with one correction to how the Issue states it.

- Decision: make `AugmentStage` the single producer of the injected raw-chunk block. Add `augment_result` to `PipelineRunResult` as a required (non-defaulted) field, populate it in `RagPipelineStageLifecycle.run()` from `ctx.augment_result`, and read it at `scripts/rag/pipeline.py:265` instead of calling the formatter there.
- Why the field is required rather than defaulted to `""`: a defaulted empty string keeps the 8 test constructions compiling, but then a mock with non-empty `reranked` and an unset `augment_result` makes `RagPipeline.augment()` return `""` with no error - the same silent dead-state class this issue is about. Updating the 8 sites to pass `augment_result=""` keeps the failure loud.
- Why Option B was rejected: it deletes the field that the ADR-009 INV-10 cited test asserts on (`tests/rag/test_rag_pipeline_stage.py:420-421`, cited at `docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md:231` and `docs/10_adr/adr_01_index.md:234`), which would require rewriting a cited invariant test and its two citations; it also turns `AugmentStage.run()` into a status-only stage that writes nothing to `PipelineContext`, contradicting `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md:41` and the Content-only Invariance Rule recorded there (`:52`).
- Contract to document: `PipelineRunResult.augment_result` is the raw-chunk fallback value. It is the empty boundary block when `ctx.reranked` is empty (the stage always writes) and `""` when a later stage was skipped behind a failure, while `RagPipeline.augment()` keeps returning `""` in both cases through the `scripts/rag/pipeline.py:245-246` guard; when the refiner returns text the field is not used for output.
- Test plan: keep all 19 field assertions (they now assert on a value with a production reader); add a pipeline-level parity assertion that `RagPipeline.augment()` returns exactly `PipelineRunResult.augment_result` for a non-empty `reranked` and `""` for an empty one, and update the 8 `PipelineRunResult` constructions in the three test files named above.

## Traceability
- Finding: write-only pipeline context field and duplicated formatter call site in the augment stage.
- Evidence: `scripts/rag/stage.py:51`; `scripts/rag/stages/augment.py:17-18,21-36,43-55`; `scripts/rag/stage_lifecycle.py:117,119-127,162-170`; `scripts/rag/pipeline.py:44-45,245-246,265`; `scripts/rag/types.py:35-42`; `scripts/rag/utils.py:56-57`; `tests/rag/test_rag_pipeline_stage.py:359-397,665-666`; `tests/rag/test_rag_stages.py:1337-1439`; `tests/rag/test_stage_lifecycle.py:101,232-237,263`; `tests/rag/test_stage_observability.py:115`; `tests/rag/test_pipeline_outcomes.py:247`; `tests/rag/test_rag_pipeline.py:599-603`; `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md:41-50`; `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md:34,53`.
- Related done work: `refactor_005`, `refactor_006` (RAG concern-module merges), `ragcrv006` (chunk settings collaborator), `ragrev014` (fetch_host delegation).
- Related open issues: `piprev002`, `piprev003`, `piprev010`, `piprev013`.
