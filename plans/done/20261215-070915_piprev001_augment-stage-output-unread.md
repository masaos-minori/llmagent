## Goal
- Make `AugmentStage` the single producer of the injected raw-chunk block, carry that block out of the stage loop through `PipelineRunResult`, and remove the pipeline-side second call to the formatter so one production path builds the block.

## Priority
High

## Scope
- **In-Scope**: add a required `augment_result` field to `PipelineRunResult`; populate it in
  `RagPipelineStageLifecycle.run()` from `ctx.augment_result`; read it in `RagPipeline.augment()`
  instead of calling `_format_chunks` there and delete the now-unused import; update the 8 test
  constructions of `PipelineRunResult`; add pipeline-level regressions for block parity,
  per-request freshness, and the empty-`reranked` contract; update the four documentation pages
  that describe the producer and the DTO.
- **Out-of-Scope**: consolidating the three chunk-formatting sites (`piprev002`); the refiner
  module layout and its unused diagnostics state (`piprev003`); the `StageResult.stage_name`
  vocabulary and stage-status semantics (`piprev010`); module merges that move
  `scripts/rag/types.py` or `scripts/rag/stage.py` (`piprev013`); the boundary-marker
  sanitization rules and their values; the stale `result_source` claim at
  `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md:70`.
- **Dependencies**: sequencing-only notes. `piprev002` is planned to land after this Plan so the
  formatter consolidation has one pipeline-side caller. `piprev010` and `piprev013` share text
  with `scripts/rag/stage_lifecycle.py`, `scripts/rag/stage.py`, or `scripts/rag/types.py`;
  land them as separate commits and rebase whichever lands second. No Plan blocks this one.

## Background
`AugmentStage.run()` formats `ctx.reranked` and stores the result in `PipelineContext.augment_result`
(`scripts/rag/stages/augment.py:54`, declared at `scripts/rag/stage.py:51`). The context object is
created inside `RagPipelineStageLifecycle.run()` (`scripts/rag/stage_lifecycle.py:117`) and is not
returned: the method returns `PipelineRunResult` (`scripts/rag/stage_lifecycle.py:163-170`), whose
six fields (`scripts/rag/types.py:34-43`) do not include `augment_result`. `RagPipeline.augment()`
therefore formats the block a second time at `scripts/rag/pipeline.py:265`, and that second call is
the only value a caller ever receives. The issue this Plan comes from recorded the finding; Step 2
verification confirmed it and corrected the scope details, recorded in the Issue's
`## Adversarial Verification (2026-12-15)` section.

## Problem
Two producers exist for one output. The stage writes a block that no production path reads, while
the stage still records a `success` status and a timing entry, and the pipeline rebuilds the same
block at `scripts/rag/pipeline.py:265`. A change made at the stage site does not reach output, and
19 test assertions read state that has no production contract. `PipelineContext.augment_result` is
documented as a pipeline-context field written by `AugmentStage`
(`docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md:34`) with no consumer named, so a
reader cannot tell it is write-only.

## Reason for Change
`docs/21_rag/rag_03_05_query_pipeline-augment-stages.md:41` documents two call sites of one
formatter as intended behavior, and `derive_outcome` (`scripts/rag/pipeline.py:52-76`) already turns
the augment stage's status into `PipelineOutcome.DEGRADED` (`:74-75`). Leaving the stage's product
unread keeps the documented stage loop and the reported outcome describing work that has no effect.

## Implementation Intent
Keep the five-stage loop, the formatter, and the sanitization order exactly as they are. Move the
block out of the discarded context through `PipelineRunResult` and let the pipeline consume that
value instead of re-formatting, so the stage's record describes the value the caller receives. The
empty-`reranked` guard and the refiner path keep their current behavior.

## Requirements
- `REQ-001`: Add `augment_result: str` to `PipelineRunResult` as a required field (no default), placed after `reranked`, with a one-line comment stating that it is the raw-chunk block the augment stage produced for this run.
- `REQ-002`: Populate `augment_result=ctx.augment_result` in the `PipelineRunResult` construction in `RagPipelineStageLifecycle.run()` so the block leaves the stage loop.
- `REQ-003`: In `RagPipeline.augment()`, build the raw-chunk fallback from `pipeline_result.augment_result`; delete the `_format_chunks as _augment_format_chunks` import and update the `augment()` docstring's fallback-chain lines so they name the stage-produced value rather than a formatter call in `augment()`.
- `REQ-004`: Update every test construction of `PipelineRunResult` to pass `augment_result=""` explicitly, so a mock that cannot supply a block fails loudly instead of returning an empty one silently.
- `REQ-005`: Add pipeline-level regressions: byte parity between `RagPipeline.augment()`'s raw-chunk result and the block the stage produced; per-request freshness (a long-lived pipeline returns only the current request's block); and the existing empty-`reranked` `""` contract.
- `REQ-006`: Update the documentation pages that describe the producer and the DTO field list, including the contract nuance that `PipelineRunResult.augment_result` is the empty boundary block when `reranked` is empty while `RagPipeline.augment()` still returns `""`.
- `REQ-007`: Preserve the `AugmentStage` status record, the five-stage loop order, the `StageStatus` vocabulary, the `derive_outcome` rules and their call order, and the sanitization order and marker constants inside `_format_chunks`.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/types.py` | Modify `PipelineRunResult` to add the required `augment_result: str` field | The DTO is the only value that leaves the stage loop, so the stage product needs a carrier field | REQ-001; AC-1, AC-2 | `scripts/rag/types.py:34-43` declares six fields and no `augment_result` (checked in Step 2) | `tests/rag/test_stage_lifecycle.py` | Verified |
| `scripts/rag/stage_lifecycle.py` | Modify the `PipelineRunResult` construction to pass `augment_result=ctx.augment_result` | The context holding the block is discarded at return, so the value must be read there | REQ-002; AC-1, AC-2 | `scripts/rag/stage_lifecycle.py:117` builds `PipelineContext`; `:163-170` builds the DTO without the block (checked in Step 2) | `tests/rag/test_stage_lifecycle.py`, `tests/rag/test_rag_pipeline_stage.py` | Verified |
| `scripts/rag/pipeline.py` | Modify `augment()` to read `pipeline_result.augment_result`, remove the formatter import at `:44-46`, and update the fallback-chain docstring lines | Removes the second producer so one path builds the block | REQ-003, REQ-007; AC-1, AC-3, AC-5, AC-7 | `scripts/rag/pipeline.py:44-46` imports `_format_chunks as _augment_format_chunks`; `:245-246` empty guard; `:265` only production call (checked in Step 2) | `tests/rag/test_rag_pipeline.py`, `tests/rag/test_pipeline_refiner_fallback_counters.py` | Verified |
| `tests/rag/test_rag_pipeline.py` | Modify one `PipelineRunResult` construction; add the empty-`reranked` and stage-parity assertions beside the existing `augment()` tests | Required field breaks the construction at `:362`; the returned block needs a production-level assertion | REQ-004, REQ-005; AC-3, AC-4, AC-5 | `tests/rag/test_rag_pipeline.py:357-377` mocks `run()` with `reranked=[]` and asserts `result == ""`; `:599-611` golden literal imports the formatter from `rag.stages.augment` (`:16-22`) (checked in Step 2) | `tests/rag/test_rag_pipeline.py` | Verified |
| `tests/rag/test_pipeline_refiner_fallback_counters.py` | Modify four `PipelineRunResult` constructions; add the raw-chunk parity and per-request freshness regressions using the existing patched-search helper | Required field breaks the constructions at `:101,130,159,188`; this file already drives the refiner-fallback path end to end | REQ-004, REQ-005; AC-3, AC-4 | `tests/rag/test_pipeline_refiner_fallback_counters.py:68-84` patches `rag.stages.search._search_all_queries` and `rag.augment.refine_context` and calls `pipeline.augment` (checked in Step 3) | `tests/rag/test_pipeline_refiner_fallback_counters.py` | Verified |
| `tests/rag/test_rag_quality_regression.py` | Modify three `PipelineRunResult` constructions | Required field breaks the constructions at `:270,311,352` | REQ-004; AC-4 | `tests/rag/test_rag_quality_regression.py:270,311,352` construct the DTO with keyword arguments and `reranked=[]` (checked in Step 2) | `tests/rag/test_rag_quality_regression.py` | Verified |
| `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md` | Modify the AugmentStage section so one producer and one consumer are described | `:41` documents two call sites, `:45` names only the context store, `:50` states the empty block is stored in `ctx.augment_result` | REQ-006; AC-6 | `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md:41,45,50` read in Step 2 (checked in Step 2) | `tests/rag/test_rag_pipeline_stage.py` | Verified |
| `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md` | Modify the `PipelineContext` field list entry for `augment_result` to name its consumer | The field is documented without a consumer; the page also carries the debug-retention statement for `stage_results` | REQ-006; AC-6 | `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md:34` and `:53` read in Step 2 (checked in Step 2) | `tests/rag/test_stage_lifecycle.py` | Verified |
| `docs/21_rag/rag_04_dto-models-types.md` | Modify the `PipelineRunResult` description to include the new field | The page lists the DTO's fields and must match the dataclass | REQ-006; AC-6 | `docs/21_rag/rag_04_dto-models-types.md:97` lists six fields (checked in Step 2) | `tests/rag/test_stage_lifecycle.py` | Verified |
| `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md` | Modify the `7.4 PipelineRunResult` section so the block's origin is stated | This page documents `PipelineRunResult` and is where the sanitization invariant is recorded; the Issue's Documentation Impact omitted it | REQ-006; AC-6 | `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md:68-70` and the invariant at `:64` read in Step 2 (checked in Step 2) | `tests/rag/test_rag_pipeline.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/rag/stages/augment.py` | The stage and `_format_chunks` stay unchanged; their behavior is the contract the new field carries | REQ-003, REQ-007 |
| `scripts/rag/stage.py` | `PipelineContext.augment_result` (`:51`) stays; the field it feeds is the value read at the lifecycle | REQ-002 |
| `scripts/rag/utils.py` | `RAG_BLOCK_START` / `RAG_BLOCK_END` (`:56-57`) and the sanitizers must keep their values and call order | REQ-007 |
| `scripts/rag/augment.py` | The refiner concern writes the `refiner` `StageResult` and its record joins `last_stage_results` after `run()`; the join order must not change | REQ-007 |
| `docs/21_rag/rag_03_01_query_pipeline-overview.md` | `:52-56` is the `augment()` result-chain table; its "3. Raw Chunks" row stays accurate under this design and must be confirmed rather than rewritten | REQ-006 |
| `docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md` | `:227-231` cite four tests as ADR-009 invariant tests; none of them may be renamed or deleted by this Plan | REQ-005, REQ-007 |
| `docs/10_adr/adr_01_index.md` | `:234` records the same cited tests with `Blocking` gate status | REQ-007 |
| `registry/manifests/invariant_coverage.yaml` | `:466` cites `tests/rag/test_rag_pipeline_stage.py::TestAugmentStage::test_augment_stage_content_only_invariant`, which this Plan must keep passing unchanged | REQ-007 |
| `tests/rag/test_rag_pipeline_stage.py` | Nine assertions read `ctx.augment_result` (`:359-421,665-666`) and one is ADR-cited; they stay valid and must not be rewritten | REQ-005, REQ-007 |
| `tests/rag/test_rag_stages.py` | Ten assertions read `mock_context.augment_result` (`:1337-1439`) against a mock context; they stay valid under this design | REQ-005 |
| `tests/rag/test_stage_lifecycle.py` | Asserts `PipelineRunResult` identity and the `AugmentStage` record (`:92,232-237,404,413,496`); its four `augment_result` matches are a local variable name, so the file needs no edit | REQ-002, REQ-007 |
| `tests/rag/test_pipeline_outcomes.py` | Asserts the stage-record and outcome vocabulary (`:225-248`), which REQ-007 keeps unchanged | REQ-007 |
| `tests/rag/test_stage_observability.py` | Asserts per-stage records survive the loop (`:115`); must pass unchanged | REQ-007 |

## Acceptance Criteria
- AC-1 (REQ-001, REQ-002, REQ-003): `rg -n "augment_result" scripts` returns exactly four matches - the `PipelineContext` declaration, the `AugmentStage` write, the lifecycle read and DTO field - and `rg -n "_format_chunks" scripts/rag/pipeline.py` returns no match.
- AC-2 (REQ-001, REQ-002): `uv run mypy scripts` passes with `augment_result` declared without a default; omitting it in `scripts/rag/stage_lifecycle.py` is a reported error, not a silent default.
- AC-3 (REQ-003, REQ-005): `tests/rag/test_rag_pipeline.py::TestFormatChunksGoldenParity::test_format_chunks_output_golden_parity` passes unchanged, and the new parity assertion shows `RagPipeline.augment()`'s raw-chunk result equals the block the stage produced byte for byte.
- AC-4 (REQ-004): `rg -n "PipelineRunResult(" tests/rag` shows all eight constructions passing `augment_result=`, and `uv run pytest tests/rag -q` is green.
- AC-5 (REQ-005): the empty-`reranked` case still returns `""` and not the empty boundary block (`tests/rag/test_rag_pipeline.py:352-377`).
- AC-6 (REQ-006): `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md` no longer states two call sites and names the consumer; `docs/21_rag/rag_04_dto-models-types.md` lists the new field; `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md` names the consumer of `augment_result`; `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md` states where the block originates.
- AC-7 (REQ-007): `uv run pytest tests/rag/test_pipeline_outcomes.py tests/rag/test_stage_lifecycle.py tests/rag/test_stage_observability.py tests/rag/test_rag_pipeline_stage.py tests/rag/test_rag_stages.py -q` passes with no assertion removed, and `PYTHONPATH=scripts uv run lint-imports` reports 10 contracts kept, 0 broken.
- AC-8 (all Requirements): `uv run ruff check .` and `uv run mypy scripts` are clean, and the `rules/toolchain.md` section 7 diff-cover sequence reports coverage at or above the 90% threshold.

## Tests
- REQ-001, REQ-002: `uv run pytest tests/rag/test_stage_lifecycle.py -q` - the lifecycle returns the populated field and the `AugmentStage` record stays a single `degraded` or `success` entry.
- REQ-003, REQ-005: new assertions in `tests/rag/test_pipeline_refiner_fallback_counters.py` - with the refiner patched to fall back, `augment()` returns exactly the block the real `AugmentStage` produced; a second call with different search hits returns only the second request's block.
- REQ-004: the eight constructions in `tests/rag/test_rag_pipeline.py`, `tests/rag/test_pipeline_refiner_fallback_counters.py`, and `tests/rag/test_rag_quality_regression.py` pass `augment_result=""` and keep their existing assertions.
- REQ-005: keep `tests/rag/test_rag_pipeline.py:352-377` (empty result contract) and `tests/rag/test_rag_pipeline.py::TestFormatChunksGoldenParity` (golden literal) unchanged.
- REQ-007: run the mutation-sensitive pair together: `uv run pytest tests/rag/test_rag_pipeline.py tests/rag/test_rag_pipeline_stage.py tests/rag/test_rag_stages.py tests/rag/test_stage_lifecycle.py tests/rag/test_pipeline_outcomes.py -q`, plus `uv run python .github/run_cited_adr_tests.py` in the CI gate run for the ADR-009 cited tests.

## Documentation Impact
Required. The task row is "RAG pipeline modification" in `docs/00_index.md`'s Document References
by Task table (`docs/00_index.md:181`: `21_rag/rag_03_01_query_pipeline-overview.md` +
`21_rag/rag_04_dto-models-types.md` + `40_shared/shared_02_01_types_and_protocols-core-types.md`)
and "RAG stage status / diagnostics / error handling" (`docs/00_index.md:183`:
`21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md` +
`21_rag/rag_03_05_query_pipeline-augment-stages.md` + `21_rag/rag_05_04-error-handling-reference.md`).
REQ-006 drives the edits in `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md`,
`docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md`,
`docs/21_rag/rag_04_dto-models-types.md`, and `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md`.
`docs/21_rag/rag_03_01_query_pipeline-overview.md` and `docs/21_rag/rag_05_04-error-handling-reference.md`
are read for consistency and need no edit under this design. The generated RAG reference content is
configuration tables only (`tools/generate_reference_table.py:132`), so
`uv run python tools/generate_reference_table.py --check` must stay clean without a manual regeneration.

## Assumptions
- Option A (the stage is the producer) is the chosen option; Option B (delete the field) was rejected for the reasons recorded in `Design`. The Issue recommended Option A, and Step 2 confirmed the recommendation with additional evidence.
- `PipelineContext.augment_result` keeps existing: it is the stage-local store the lifecycle reads, and the 19 field assertions stay meaningful once the value has a production reader.
- The 8 test mocks that stub `RagPipeline.run()` all pass `reranked=[]`, so `scripts/rag/pipeline.py:245-246` short-circuits before the block is read; adding a required field therefore changes only their argument lists, not what they assert. Verified in Step 2.
- `piprev002` (formatter consolidation), `piprev010` (stage-name vocabulary), and `piprev013` (module merges) remain open; this Plan does not wait for them, and each is a text-level rebase risk on the same files.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether an MCP client outside this repository reads the injected block through a channel other than `augmented_text` | No client code exists in this repository; the tool response fields are `result` and `is_error`, and `selected_hits` is documented as pipeline-internal (`docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md:49`) | Keep the `augment()` return contract byte-identical, which AC-3 verifies; confirm with an external client only if one appears | False |
| UNK-02 | Whether the owner prefers `augment_result` to carry a `""` default instead of being required | No recorded owner decision; the Issue left the option choice open | This Plan adopts the required field, with the rejected alternative recorded in `Design`; a later Plan amendment can add the default without touching the producer chain | False |
| UNK-03 | `piprev002`, `piprev010`, `piprev013` are open Issues that share text with this Plan's target files | None; their open status is confirmed in `issues/` and `plans/` | Sequence as separate commits; `tools/finalize_plan.py --stage post-freeze` reported no frozen-Plan overlap at Step 8b | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/types.py` | Modify | Medium | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/stage_lifecycle.py` | Modify | Medium | 2 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/pipeline.py` | Modify | High | 4 | High (96% single author) | not applicable (rsynced) |
| `tests/rag/test_rag_pipeline.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/test_pipeline_refiner_fallback_counters.py` | Modify | Low | 0 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/test_rag_quality_regression.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_04_dto-models-types.md` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |

## Design
**Path classification**: Path B. Ten target files across three layers (DTO, stage loop, pipeline
API), a change to a returned dataclass that nine call sites construct, documentation updates on
four pages, and an open design choice left by the Issue (Option A or Option B).

**Design decision (the open choice in the Issue).**
- **Decision**: Option A. `AugmentStage` produces the block; `PipelineRunResult.augment_result` is
  the required carrier; `RagPipeline.augment()` reads it instead of re-formatting.
- **Alternatives considered**: Option B (delete `PipelineContext.augment_result` and keep
  `scripts/rag/pipeline.py:265` as the only call site) - rejected because it deletes the field that
  the ADR-009 INV-10 cited test asserts on
  (`tests/rag/test_rag_pipeline_stage.py:420-421`, cited at
  `docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md:231`, `docs/10_adr/adr_01_index.md:234`, and
  `registry/manifests/invariant_coverage.yaml:466`), which would force a rewrite of a blocking CI
  invariant test and its citations, and because `AugmentStage.run()` would become a status-only
  stage that writes nothing to the context, contradicting
  `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md:41` and the Content-only Invariance Rule
  recorded at `:52`. A second alternative, a defaulted `augment_result: str = ""` on the DTO, was
  rejected because it lets a mock with non-empty `reranked` and no block return `""` silently, which
  is the same dead-state class this Issue reports.
- **Compatibility impact**: `PipelineRunResult` is not persisted and is not exposed on any HTTP or
  MCP response; its consumers are `scripts/rag/pipeline.py`, `scripts/rag/stage_lifecycle.py`, and
  eight test constructions. `RagPipeline.augment()`'s returned bytes are unchanged, which AC-3 pins.
  No configuration key, schema, or ADR decision changes; ADR-009 and ADR-010 keep their recorded
  behavior.
- **Reversibility**: one commit, three source files plus three test files and four docs pages. Reverting
  restores the formatter call at `scripts/rag/pipeline.py:265` and the six-field DTO; no data migration.

**Consumer scan** (`uv run python tools/scan_change_consumers.py --seed PipelineRunResult --seed
augment_result --seed _format_chunks`, 16 `scripts/`, 45 test, 11 docs, 10 ADR-citation candidates;
testmon state: `.testmondata` 2.4 days old, five test modules recorded against
`scripts/rag/stages/augment.py`):
- target rows: `scripts/rag/types.py`, `scripts/rag/stage_lifecycle.py`, `scripts/rag/pipeline.py`,
  `tests/rag/test_rag_pipeline.py`, `tests/rag/test_pipeline_refiner_fallback_counters.py`,
  `tests/rag/test_rag_quality_regression.py`, and the four docs pages named in Documentation Impact.
- reference rows: `scripts/rag/stages/augment.py`, `scripts/rag/stage.py`, `scripts/rag/utils.py`,
  `scripts/rag/augment.py`, `docs/21_rag/rag_03_01_query_pipeline-overview.md`,
  `docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md`, `docs/10_adr/adr_01_index.md`,
  `registry/manifests/invariant_coverage.yaml`, `tests/rag/test_rag_pipeline_stage.py`,
  `tests/rag/test_rag_stages.py`, `tests/rag/test_stage_lifecycle.py`,
  `tests/rag/test_pipeline_outcomes.py`, `tests/rag/test_stage_observability.py`.
- not affected: `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py` (reads
  `pipeline.last_fetch_result.hits` and `augment()`'s string, never the DTO's new field, verified at
  `:164-213`); `tests/agent/test_rag_get_cfg.py:162-163` (asserts an absent symbol in `rag.types`,
  unaffected by an added field); `docs/10_adr/adr_02_06_010_rag-fallback.md:309` (names the stage
  module, whose behavior is unchanged).

**Predictable fallout check.**
- Module size: `wc -c` reports `scripts/rag/pipeline.py` 11993 B, `scripts/rag/stage_lifecycle.py`
  6289 B, `scripts/rag/types.py` 838 B, `scripts/rag/stages/augment.py` 2048 B against the 32768 B
  gate; `uv run python tools/check_module_size.py` reports ALL OK. No split row needed.
- Skill size: N/A: no covered instruction file changes.
- Pinned counts: no test pins the field count of `PipelineRunResult` or `PipelineContext`
  (`rg -n "dataclasses.fields|__annotations__" tests/rag tests/agent` finds such pins only for
  agent-layer dataclasses). The count-sensitive sites are the eight constructions, listed as target
  rows. The four ADR-cited test names
  (`tests/rag/test_rag_pipeline.py::TestFormatChunksDesign2::test_content_appears_in_output`,
  `::test_normalized_content_does_not_appear`, `::test_real_normalized_content_attribute_excluded`,
  `tests/rag/test_rag_pipeline_stage.py::TestAugmentStage::test_augment_stage_content_only_invariant`)
  must keep their names and passing state, enforced by `.github/run_cited_adr_tests.py` and
  `registry/manifests/invariant_coverage.yaml:466`.
- Tool inventory: N/A: no `tools/*.py` added or removed.
- Generated blocks: `tools/generate_reference_table.py:132` generates only RAG configuration tables,
  so no dataclass field appears in a generated block; `--check` must stay clean.

**Architecture analysis.** `scripts/rag/pipeline.py` imports `rag.models_data`, `rag.models_result`,
`rag.stage`, `rag.stage_lifecycle`, `rag.stages.augment`, `rag.types`; after this change the
`rag.stages.augment` import is removed, which narrows one intra-layer edge and keeps all 10
`lint-imports` contracts kept (`rag must not import from agent or mcp_servers` KEPT). No cycle is
introduced: `rag.types` imports `rag.models_result` and `shared.types` only, and its
`TYPE_CHECKING` import of `rag.stage.StageResult` (`scripts/rag/types.py:12-13`) already covers the
`StageResult` type the new field does not use. Existing-pattern check (ast-grep): N/A: the design
adds a field to an existing dataclass and introduces no new `Protocol`, `abc.ABC`, or base-class
hierarchy.

**Dependency graphing.** Files that require changes: the ten rows of `Implementation Target Files`.
Call sites verified: `RagPipeline.augment()` has one production caller
(`scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py:199`); `PipelineRunResult` is constructed
once in `scripts/` (`scripts/rag/stage_lifecycle.py:163`) and eight times in tests; `_format_chunks`
is defined once (`scripts/rag/stages/augment.py:21`) and called from the stage (`:54`) and, until
this change, from `scripts/rag/pipeline.py:265`.

**Historical analysis.** Churn and bus factor are from `uv run python tools/fill_affected_areas.py`
in the `Affected areas` table. `scripts/rag/pipeline.py` is the highest-churn and
highest-blast-radius row; the stage loop and DTO rows are low-churn but carry the contract. The
stage loop and the augment stage were last touched by the RAG concern-module merges recorded in the
Issue's Related done work (`refactor_005`, `refactor_006`), which is why the duplicated call site
survived: the merge moved the formatter, not its callers.

**Validation quality baseline.** `uv run radon cc` reports the highest complexities in the touched
files as `derive_outcome` B(9), `RagPipeline.augment` B(8), `RagPipelineStageLifecycle.run` B(9),
and `_format_chunks` B(6); this change adds no branch to any of them. `uv run vulture` reports one
pre-existing finding in the touched scope: `scripts/rag/stages/augment.py:52` unused variable
`kwargs` (100% confidence) - left untouched (out of scope). `uv run bandit -q -r` on the four source
files reports no issues. The diff-coverage baseline is the `rules/toolchain.md` section 7 sequence,
and the Plan requires raising the measured number to that document's 90% threshold.

**Operational dependency inspection.** `ss -ltnH` on this dev host lists no listener for the
rag-pipeline MCP server, and `/opt/llm/rag.sqlite` does not exist here, so the database-lock check
(`fuser`) was not run: nothing on this host holds the pipeline. No dependency upgrade is planned,
so `pip-audit` is not applicable. Production restart is the deploy hand-off in Implementation step 11.

**Persisted schema check**: N/A: no DDL, schema version, or migration - `PipelineRunResult` is an
in-process dataclass.

## Implementation steps
1. **Phase 1: DTO contract**
   - [ ] Add the required `augment_result: str` field to `PipelineRunResult` after `reranked` with the comment naming it the stage-produced raw-chunk block (REQ-001; `scripts/rag/types.py`)
2. **Phase 2: Lifecycle reads the stage product**
   - [ ] Pass `augment_result=ctx.augment_result` in the `PipelineRunResult` construction (REQ-002; `scripts/rag/stage_lifecycle.py`)
3. **Phase 3: Remove the second producer**
   - [ ] Read `pipeline_result.augment_result` for the raw-chunk fallback, delete the `_format_chunks as _augment_format_chunks` import, and update the `augment()` docstring chain lines (`3. Raw chunks` and the raw-chunk format paragraph) while keeping the `if not pipeline_result.reranked: return ""` guard and the refiner join order (REQ-003, REQ-007; `scripts/rag/pipeline.py`)
4. **Phase 4: Pipeline test updates**
   - [ ] Pass `augment_result=""` in the mocked `run()` construction and keep the empty-result contract test asserting `""` (REQ-004, REQ-005; `tests/rag/test_rag_pipeline.py`)
5. **Phase 5: Fallback-path regressions**
   - [ ] Pass `augment_result=""` in the four constructions and add the raw-chunk byte-parity and per-request freshness assertions with the existing patched-search helper (REQ-004, REQ-005; `tests/rag/test_pipeline_refiner_fallback_counters.py`)
6. **Phase 6: Remaining mock updates**
   - [ ] Pass `augment_result=""` in the three constructions (REQ-004; `tests/rag/test_rag_quality_regression.py`)
7. **Phase 7: Augment-stage documentation**
   - [ ] Rewrite the producer sentence at `:41`, the store bullet at `:45`, and the stage-status paragraph at `:50` so they name the DTO carrier and what the status means (REQ-006; `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md`)
8. **Phase 8: Context documentation**
   - [ ] Update the `augment_result` entry in the `PipelineContext` field list so it names the consumer (REQ-006; `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md`)
9. **Phase 9: DTO documentation**
   - [ ] Add `augment_result` to the `PipelineRunResult` field description (REQ-006; `docs/21_rag/rag_04_dto-models-types.md`)
10. **Phase 10: Helper and cache documentation**
   - [ ] Update the `7.4 PipelineRunResult` section to state where the block originates, leaving the sanitization invariant text at `:64` unchanged (REQ-006; `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md`)
11. **Phase 11: Verification and deployment hand-off**
   - [ ] Run `uv run python tools/run_validation_gates.py --full`, which covers ruff, mypy, the filtered test suite with `--cov`, `coverage xml`, the diff-cover gate, `lint-imports`, `check_module_size.py`, `check_docstrings.py`, `generate_reference_table.py --check`, and the ADR cited-test run; then hand off to `skills/deploy/SKILL.md` (rsync of the changed `scripts/` and `docs/` files, rag-pipeline MCP server restart) with the prerequisite that the change is committed and pushed first and that deploying is the user's decision (REQ-001 to REQ-007; `scripts/rag/types.py`, `scripts/rag/stage_lifecycle.py`, `scripts/rag/pipeline.py`)

### Release units
**Unit**: augment-block-producer | **Phases**: 1, 2, 3, 4, 5, 6 | **Reason**: the field is required, so Phase 1 breaks `scripts/rag/stage_lifecycle.py`'s construction (a mypy error) until Phase 2 lands, Phase 2 alone changes no observable output, and the Phase 4-6 mock constructions stop matching the dataclass until they pass `augment_result=""`, so no phase in this group passes `uv run mypy scripts` and `uv run pytest tests/rag -q` on its own.

**Unit**: augment-stage documentation | **Phases**: 7, 8, 9, 10 | **Reason**: the four pages describe one producer and one DTO field list, so a partial set leaves `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md` stating two call sites while `docs/21_rag/rag_04_dto-models-types.md` lists the new field; the docs gate and AC-6 are satisfied only when all four land together.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/rag/types.py`, `scripts/rag/stage_lifecycle.py` | Type check of the required field and its only production construction | `uv run mypy scripts` | Pass; a missing `augment_result` argument is reported |
| `scripts/rag/pipeline.py` | Golden output parity of the raw-chunk path | `uv run pytest tests/rag/test_rag_pipeline.py -q` | `test_format_chunks_output_golden_parity` passes unchanged; `rg -n "_format_chunks" scripts/rag/pipeline.py` returns no match |
| `scripts/rag/pipeline.py`, `tests/rag/test_pipeline_refiner_fallback_counters.py` | End-to-end refiner-fallback and freshness regression | `uv run pytest tests/rag/test_pipeline_refiner_fallback_counters.py -q` | Returned block equals the stage-produced block byte for byte; a second request returns only its own block |
| `tests/rag/test_rag_pipeline.py`, `tests/rag/test_pipeline_refiner_fallback_counters.py`, `tests/rag/test_rag_quality_regression.py` | Mock contract updates | `uv run pytest tests/rag -q` | Green; all eight constructions pass `augment_result=` |
| `scripts/rag/stages/augment.py` (unchanged), stage records | Stage status and outcome vocabulary | `uv run pytest tests/rag/test_rag_pipeline_stage.py tests/rag/test_rag_stages.py tests/rag/test_stage_lifecycle.py tests/rag/test_pipeline_outcomes.py tests/rag/test_stage_observability.py -q` | Pass with no assertion removed |
| `scripts/rag/` boundary | Import contract after removing one intra-layer import | `PYTHONPATH=scripts uv run lint-imports` | 10 contracts kept, 0 broken |
| `scripts/rag/`, `docs/21_rag/` whole change | Full gate sequence and diff coverage | `uv run python tools/run_validation_gates.py --full` | All gates green; diff-cover at or above the 90% threshold |
| `docs/21_rag/` generated content | Generated-reference drift | `uv run python tools/generate_reference_table.py --check` | No drift: RAG generated content is configuration tables only |
| ADR-cited invariant tests | Blocking CI invariant run | `uv run python .github/run_cited_adr_tests.py` | The four ADR-009 cited tests still exist and pass |

## Risks
- **Risk**: the required field makes every `PipelineRunResult` mock state the block, so a future mock that forgets it fails at construction rather than silently returning `""`. → **Mitigation**: AC-4 checks all eight constructions; mypy (AC-2) reports a missing argument in any new caller.
- **Risk**: the stage formats the block on every run even when the refiner produces the final text, so the work is done and discarded on the refined path. → **Mitigation**: this matches today's behavior (`scripts/rag/stages/augment.py:54` already runs on every path) and adds no cost; `piprev002` owns any further consolidation of formatting work, and the docs must state that the field is the fallback value.
- **Risk**: `scripts/rag/pipeline.py` is the highest-churn file in the change and holds both the outcome derivation and the fallback chain. → **Mitigation**: the edit is limited to the import block, one expression at the raw-chunk return, and the docstring; AC-3 and AC-5 pin the output and the empty contract, and `tests/rag/test_pipeline_outcomes.py` pins the outcome vocabulary unchanged.
- **Risk**: `piprev010` and `piprev013` touch `scripts/rag/stage.py`, `scripts/rag/stage_lifecycle.py`, and `scripts/rag/types.py`, so a later merge can collide with this diff. → **Mitigation**: land this Plan as its own commit and rebase whichever lands second; the Dependencies note records it and Step 8b's overlap report found no frozen Plan sharing these files.
- **Risk**: a documentation edit could accidentally restate the sanitization invariant that `piprev002` consolidates. → **Mitigation**: Implementation step 10 leaves `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md:64` untouched, and the invariant is Out-of-Scope in `Scope`.
- **Risk**: renaming or deleting an ADR-cited test while updating the stage tests would break a blocking CI gate. → **Mitigation**: no stage test is edited by this Plan; the cited names are recorded in Reference Files and verified by `uv run python .github/run_cited_adr_tests.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the required `augment_result` field to `PipelineRunResult` in `scripts/rag/types.py` | Completed | — | 20261216-142640 | REQ-001 |
| 2 | Populate `augment_result` in `RagPipelineStageLifecycle.run()` in `scripts/rag/stage_lifecycle.py` | Completed | — | 20261216-142640 | REQ-002 |
| 3 | Read the DTO value and drop the formatter import in `scripts/rag/pipeline.py` | Completed | — | 20261216-142640 | REQ-003, REQ-007 |
| 4 | Update the mocked construction and keep the empty-result contract in `tests/rag/test_rag_pipeline.py` | Completed | — | 20261216-142640 | REQ-004, REQ-005 |
| 5 | Update four constructions and add parity plus freshness regressions in `tests/rag/test_pipeline_refiner_fallback_counters.py` | Completed | — | 20261216-142640 | REQ-004, REQ-005 |
| 6 | Update three constructions in `tests/rag/test_rag_quality_regression.py` | Completed | — | 20261216-142640 | REQ-004 |
| 7 | Rewrite the producer and status text in `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md` | Completed | — | 20261216-143237 | REQ-006 |
| 8 | Name the consumer of `augment_result` in `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md` | Completed | — | 20261216-143237 | REQ-006 |
| 9 | Add the field to `docs/21_rag/rag_04_dto-models-types.md` | Completed | — | 20261216-143237 | REQ-006 |
| 10 | State the block origin in `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md` | Completed | — | 20261216-143237 | REQ-006 |
| 11 | Run the full gate sequence and hand off deployment | Completed | — | — | REQ-001 to REQ-007; deploy is the user's decision; deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261215-212855_01_scripts_rag_types.py.md | 1,11 | Procedure | Completed | — | — |
| implementations/20261215-212855_02_scripts_rag_stage_lifecycle.py.md | 2,11 | Procedure | Completed | — | — |
| implementations/20261215-212855_03_scripts_rag_pipeline.py.md | 3,11 | Procedure | Completed | — | — |
| implementations/20261215-212855_04_tests_rag_test_rag_pipeline.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261215-212855_05_tests_rag_test_pipeline_refiner_fallback_counters.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261215-212855_06_tests_rag_test_rag_quality_regression.py.md | 6 | Procedure | Completed | — | — |
| implementations/20261215-212855_07_docs_21_rag_rag_03_05_query_pipeline-augment-stages.md.md | 7 | Procedure | Completed | — | — |
| implementations/20261215-212855_08_docs_21_rag_rag_03_03_query_pipeline-context-and-diagnostics.md.md | 8 | Procedure | Completed | — | — |
| implementations/20261215-212855_09_docs_21_rag_rag_04_dto-models-types.md.md | 9 | Procedure | Completed | — | — |
| implementations/20261215-212855_10_docs_21_rag_rag_03_06_query_pipeline-helpers-and-cache.md.md | 10 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-204001_piprev001_augment-stage-output-unread.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261215-070915
- **Evidence revision**: 7f878cd0fedc9ddde8692dce62d4445a2361b2d0
- **Related target files**: `scripts/rag/types.py`, `scripts/rag/stage_lifecycle.py`, `scripts/rag/pipeline.py`, `tests/rag/test_rag_pipeline.py`, `tests/rag/test_pipeline_refiner_fallback_counters.py`, `tests/rag/test_rag_quality_regression.py`, `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md`, `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md`, `docs/21_rag/rag_04_dto-models-types.md`, `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Summary and Requirements (Option A); Step 2 read `scripts/rag/types.py:34-43` and confirmed the six fields and the absence of `augment_result` | `scripts/rag/types.py` | 1 | AC-1, AC-2, AC-8 | `tests/rag/test_stage_lifecycle.py` | Confirmed by repository evidence |
| REQ-002 | Issue Requirements (move stage output to `PipelineRunResult`); Step 2 read `scripts/rag/stage_lifecycle.py:117` and `:163-170` | `scripts/rag/stage_lifecycle.py` | 2 | AC-1, AC-2, AC-8 | `tests/rag/test_stage_lifecycle.py`, `tests/rag/test_rag_pipeline_stage.py` | Confirmed by repository evidence |
| REQ-007 | Issue Requirements ("Preserve the stage record"); Step 2 confirmed `derive_outcome` (`scripts/rag/pipeline.py:74-75`) already reports the augment stage status, which the lifecycle record feeds | `scripts/rag/stage_lifecycle.py` | 2 | AC-7, AC-8 | `tests/rag/test_stage_lifecycle.py`, `tests/rag/test_pipeline_outcomes.py` | Confirmed by repository evidence |
| REQ-003 | Issue Requirements ("Remove or consume the stage output"); Step 2 read `scripts/rag/pipeline.py:44-46`, `:245-246`, `:265` | `scripts/rag/pipeline.py` | 3 | AC-1, AC-3, AC-5, AC-8 | `tests/rag/test_rag_pipeline.py`, `tests/rag/test_pipeline_refiner_fallback_counters.py` | Confirmed by repository evidence |
| REQ-007 | Issue Requirements ("Preserve the sanitization invariants"); Step 2 read `derive_outcome` (`scripts/rag/pipeline.py:52-76`) and `scripts/rag/utils.py:56-57` | `scripts/rag/pipeline.py` | 3 | AC-7, AC-8 | `tests/rag/test_pipeline_outcomes.py`, `tests/rag/test_stage_observability.py` | Confirmed by repository evidence |
| REQ-004 | Step 2 finding the Issue did not list: eight `PipelineRunResult` constructions in tests use keyword arguments and `reranked=[]` | `tests/rag/test_rag_pipeline.py` | 4 | AC-4, AC-8 | `tests/rag/test_rag_pipeline.py` | Derived from confirmed evidence |
| REQ-005 | Issue Requirements ("Keep the empty-result contract") plus this Plan's new parity and freshness regressions; Step 2 read `tests/rag/test_rag_pipeline.py:352-377` and `:599-611` | `tests/rag/test_rag_pipeline.py` | 4 | AC-3, AC-4, AC-5, AC-8 | `tests/rag/test_rag_pipeline.py` | Confirmed by repository evidence |
| REQ-004 | Step 2 finding the Issue did not list: constructions at `tests/rag/test_pipeline_refiner_fallback_counters.py:101,130,159,188` | `tests/rag/test_pipeline_refiner_fallback_counters.py` | 5 | AC-4, AC-8 | `tests/rag/test_pipeline_refiner_fallback_counters.py` | Derived from confirmed evidence |
| REQ-005 | Issue Options and Requirements; Step 3 read the patched-search helper at `tests/rag/test_pipeline_refiner_fallback_counters.py:68-84` as the place the fallback path is already driven end to end | `tests/rag/test_pipeline_refiner_fallback_counters.py` | 5 | AC-3, AC-4, AC-8 | `tests/rag/test_pipeline_refiner_fallback_counters.py` | Confirmed by repository evidence |
| REQ-004 | Step 2 finding the Issue did not list: constructions at `tests/rag/test_rag_quality_regression.py:270,311,352`; the Issue's Implementation Target Files omitted this file | `tests/rag/test_rag_quality_regression.py` | 6 | AC-4, AC-8 | `tests/rag/test_rag_quality_regression.py` | Derived from confirmed evidence |
| REQ-006 | Issue Documentation Impact; Step 2 read `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md:41,45,50` | `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md` | 7 | AC-6, AC-8 | `tests/rag/test_rag_pipeline_stage.py` | Confirmed by repository evidence |
| REQ-006 | Issue Requirements and Unresolved Question 1; Step 2 read `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md:34,53` | `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md` | 8 | AC-6, AC-8 | `tests/rag/test_stage_lifecycle.py` | Confirmed by repository evidence |
| REQ-006 | Issue Documentation Impact; Step 2 read `docs/21_rag/rag_04_dto-models-types.md:97` | `docs/21_rag/rag_04_dto-models-types.md` | 9 | AC-6, AC-8 | `tests/rag/test_stage_lifecycle.py` | Confirmed by repository evidence |
| REQ-006 | Step 2 finding the Issue did not list: `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md:68-70` documents the same DTO and was absent from the Issue's Documentation Impact | `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md` | 10 | AC-6, AC-8 | `tests/rag/test_rag_pipeline.py` | Derived from confirmed evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261215-212855 -->
