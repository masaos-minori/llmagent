## Goal
- Stop `rag_run_pipeline` and `rag_debug_pipeline` from reading per-request state out of the shared `RagPipeline.last_*` fields, by returning a typed per-request result from the pipeline and giving the refiner a request-local stage record, so that overlapping requests cannot receive each other's hits, timings, stage records, or outcome.

## Priority
Medium

## Scope
- **In-Scope**: a per-request result type and a new `RagPipeline.augment_run` that returns it; `augment` kept as a thin wrapper returning its text; the refiner returning its own stage record instead of appending to a shared list; `PipelineRunResult` carrying the fetch result and timings; the service reading only that result for `selected_hits`, `elapsed`, and the outcome; an overlapping-request regression test; the tests and documents that pin the replaced internals.
- **Out-of-Scope**: retiring the `last_*` fields (kept as a documented latest-run snapshot because more than ten test files read them); `PipelineContext` in-run state; the MCP dispatch concurrency model and agent-side call serialization; an `asyncio.Lock` (not chosen); response payload shape of the tools; `get_diagnostics()` keys.
- **Dependencies**: the min-score plan changes the same fetch-result construction in `scripts/rag/stage_lifecycle.py` and must land first. The dead-exports plan edits `scripts/rag/stage.py` `__all__` lines only. The MQE-context plan and the vec0 plan edit other files or sections of the same documents; named by title (see Assumptions).
  - **Depends on**: plans/20261222-153002_ragrev003_min-score-applied-misreport.md | phase all | both plans change the fetch-result construction in `scripts/rag/stage_lifecycle.py`; this Plan builds on `ctx.min_score_applied`.

## Background
Verified at current source (Step 2, 2026-12-22):
- `Explicit in code`: `RagPipelineMCPService.start` builds one `RagPipeline` reused by every request (`scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py` `start`, `_pipeline_or_raise`); `call_tool` is an `async def` endpoint (`scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` `:285`); no `asyncio.Lock` or `Semaphore` exists in `scripts/mcp_servers` (checked in Step 2).
- `Explicit in code`: the service reads three shared fields after the await: `pipeline.last_fetch_result` in `run_pipeline` and `run_debug_pipeline` (`:183`, `:213`), `pipeline.last_timings` in `run_debug_pipeline` (`:222`), and `pipeline.last_outcome` in `fmt_run_pipeline` (`:238`), which chooses between the empty-result text, the failure error, and the augmented text (checked in Step 2).
- `Explicit in code`: `RagPipeline.run` copies the per-run lifecycle values into `self.last_*` (`scripts/rag/pipeline.py` `:157-166`), and `augment` merges `self.last_stage_results` with the refiner's list after `await run_refiner(...)` and re-derives `self.last_outcome` (`:241-255`) (checked in Step 2).
- `Explicit in code`: `AugmentRefiner` keeps one `_last_stage_results` list, `reset_request_state()` replaces it at the top of every `augment`, and `run_refiner` appends to the current list (`scripts/rag/augment.py` `:47-64`, `:87-94`); a request that starts while another awaits the refiner therefore receives or erases the other's record (checked in Step 2).
- `Explicit in code`: the result types do not carry what the service needs: `PipelineRunResult` (`scripts/rag/stage.py` `:76-90`) has queries, hits, `augment_result`, stage results, and diagnostics, but no fetch result, no timings, and no outcome, and `augment()` returns a `str` (checked in Step 2).
- `Explicit in code`: `RagPipelineStageLifecycle` is created per `RagPipeline.run` (`scripts/rag/pipeline.py` `:134-140`), so `ctx` and the lifecycle's own `last_*` are request-local; the sharing exists only from `RagPipeline.run` upward (checked in Step 2).
- `Verified by test` (blast radius): `last_*` and `get_diagnostics()` are referenced in more than ten test files, about 130 references; `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py` and `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` build fake pipelines with `augment` plus `last_fetch_result`, `last_timings`, `last_outcome`; `tests/rag/test_pipeline_refiner_fallback_counters.py` pins `reset_request_state` through `_augment_refiner.last_stage_results`; `tests/rag/test_augment_refiner.py` and `tests/rag/test_augment_integration.py` pin the `last_stage_results` property (checked in Step 2).
- `Documentation only`: `docs/21_rag/rag_03_01_query_pipeline-overview.md` `:62` and `docs/21_rag/rag_04_dto-models-types.md` `:94`, `:98` describe `last_outcome` and `PipelineRunResult`; `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md` `:45`, `:71-86` describe the refiner's own stage tracking; `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md` `:47-53` describes `get_diagnostics()` as the last execution (checked in Step 2).
- Coverage baseline at HEAD (targeted run, Step 5): `scripts/rag/pipeline.py` 98% (uncovered `:123`, `:208`), `scripts/rag/augment.py` 100%, `scripts/rag/stage.py` 100%, `scripts/rag/stage_lifecycle.py` 100%, `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py` 100%; 1493 tests of `tests/rag` and `tests/mcp_servers/rag_pipeline` passed before any change.
- Path B: 16 target rows (more than 3 files).

## Problem
When request B finishes its run while request A awaits its refiner, A's response can carry B's selected hits, timings, stage records, and outcome; an outcome of "empty" or "failure" can be returned for the wrong query. This happens whenever the Agent issues parallel RAG tool calls, and the existing tests never overlap two requests.

## Reason for Change
The pipeline already computes per-run state locally (lifecycle, `PipelineRunResult`); exposing it only through process-lifetime mutable fields on a shared object is the concurrency shape this repository has already ruled against for `PipelineContext`. No repository guard serializes the calls, so the exposure exists today.

## Implementation Intent
- Return the per-request state: a frozen `AugmentRunResult` (text, fetch result, timings, stage results including the refiner record, diagnostics, derived outcome) from a new `RagPipeline.augment_run`; `augment` becomes `(await self.augment_run(...)).text`. Extend `PipelineRunResult` with the fetch result and timings the lifecycle already holds.
- Make the refiner stateless across requests: `run_refiner` returns a `RefinerRun` holding the `RefineResult` and its `StageResult`; the shared list, its property, and `reset_request_state` are removed because nothing remains to reset.
- Keep the `last_*` fields as a documented snapshot of the latest completed run of a shared instance, assigned once, synchronously, from the result at the end of `run` and `augment_run` (no await between the writes). They stay for `get_diagnostics()` and the many tests; they are not request-scoped and the service stops reading them.
- Switch the service to `augment_run`: `selected_hits`, `elapsed`, and the outcome come from the returned result; the response payloads are unchanged.
- Chosen over an `asyncio.Lock` because it removes the sharing instead of gating it and adds no head-of-line blocking behind a slow LLM call. The Issue's constraint that `AugmentRefiner` state handling stays within its own object is read as "no redesign beyond what the sharing requires"; the verified hazard is that object itself, and the change removes its state.

## Requirements
- `REQ-001`: `RagPipeline.augment_run` returns an `AugmentRunResult` built only from the request's own values (the run result, the refiner's returned record, and the locally derived outcome); `augment` returns the same text as before.
- `REQ-002`: `AugmentRefiner.run_refiner` returns its stage record with the refine result and holds no cross-request state; `last_stage_results` and `reset_request_state` no longer exist.
- `REQ-003`: `PipelineRunResult` carries the fetch result and timings of the run, defaulted so existing constructions stay valid.
- `REQ-004`: the service reads `selected_hits`, `elapsed`, and the outcome from the returned result and no longer reads `pipeline.last_fetch_result`, `last_timings`, or `last_outcome`; tool response payloads are unchanged.
- `REQ-005`: the `last_*` fields remain and hold the latest completed run after `run` and `augment_run`, and their documentation states they are not request-scoped.
- `REQ-006`: tests pin the behavior: two overlapping requests each return their own hits, stage records, outcome, and timings; the changed fakes and pinned internals are updated.
- `REQ-007`: the documents that describe `last_outcome`, `PipelineRunResult`, the refiner's stage tracking, and `get_diagnostics()` match the code.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/stage.py` | Modify: add defaulted `fetch_result` and `timings` fields to `PipelineRunResult` and define the frozen `AugmentRunResult` | the result types carry neither the fetch result, the timings, nor the outcome | REQ-001; REQ-003; AC-1; AC-3 | `scripts/rag/stage.py` `PipelineRunResult` `:76-90`; `TwoStageFetchResult` in `scripts/rag/models_data.py` `:84-90` (no import cycle: it imports `shared.types` under `TYPE_CHECKING` only) (checked in Step 3) | `tests/rag/test_stage_lifecycle.py`; `tests/rag/test_pipeline_concurrency.py` | Verified |
| `scripts/rag/stage_lifecycle.py` | Modify: pass the run's fetch result and a copy of its timings into the returned `PipelineRunResult` | the lifecycle holds both values locally but does not return them | REQ-003; AC-3 | `scripts/rag/stage_lifecycle.py` fetch-result construction and the `PipelineRunResult(...)` return at the end of `run` (checked in Step 2) | `tests/rag/test_stage_lifecycle.py` | Verified |
| `tests/rag/test_stage_lifecycle.py` | Modify: add tests that the run result carries the fetch result and an independent copy of the timings | pins REQ-003 | REQ-003; AC-3 | `tests/rag/test_stage_lifecycle.py` `test_last_fetch_result_set` `:191`, `test_timing_dict_reset_on_each_run` `:156` (checked in Step 2) | itself | Verified |
| `scripts/rag/augment.py` | Modify: define the frozen `RefinerRun`, return it from `run_refiner`, and remove `_last_stage_results`, `last_stage_results`, and `reset_request_state` | the shared list is overwritten and appended to across requests | REQ-002; AC-2 | `scripts/rag/augment.py` `:47-64` (state and reset) and `run_refiner` `:66-104` (checked in Step 2) | `tests/rag/test_augment_refiner.py`; `tests/rag/test_pipeline_refiner_fallback_counters.py` | Verified |
| `scripts/rag/pipeline.py` | Modify: add `augment_run`, make `augment` its text wrapper, build every value from local results, derive the outcome locally, assign the `last_*` snapshot once at the end, drop the refiner reset call, and document the snapshot semantics on the fields and `get_diagnostics` | the shared fields are written across await boundaries and read by the service | REQ-001; REQ-005; AC-1; AC-4 | `scripts/rag/pipeline.py` `last_*` fields `:97-105`, `run` `:134-170`, `augment` `:172-258`, `get_diagnostics` `:262-278` (checked in Step 2) | `tests/rag/test_pipeline_outcomes.py`; `tests/rag/test_rag_pipeline.py`; `tests/rag/test_pipeline_concurrency.py` | Verified |
| `tests/rag/test_augment_refiner.py` | Modify: adapt the `run_refiner` tests to the `RefinerRun` return and remove the `last_stage_results` property test | the return type and the property change | REQ-002; REQ-006; AC-2 | `tests/rag/test_augment_refiner.py` `:87-90` (property test) and `:281`, `:299`, `:317` (`run_refiner` results) (checked in Step 2) | itself | Verified |
| `tests/rag/test_augment_integration.py` | Modify: remove the `last_stage_results` property test | the property is removed | REQ-002; REQ-006; AC-2 | `tests/rag/test_augment_integration.py` `:80-83` (checked in Step 2) | itself | Verified |
| `tests/rag/test_pipeline_refiner_fallback_counters.py` | Modify: replace the `reset_request_state` test with one that two requests keep independent refiner records without a shared list | it pins the implementation detail that this Plan removes | REQ-002; REQ-006; AC-2; AC-5 | `tests/rag/test_pipeline_refiner_fallback_counters.py` `test_stage_records_held_by_first_request_are_not_mutated` `:313-340` and the `_augment_with_refiner` helper `:67-83` (checked in Step 2) | itself | Verified |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py` | Modify: replace the `last_*` attributes of `RagPipelineLike` with `augment_run`, make one helper return the `AugmentRunResult`, and build `selected_hits`, `elapsed`, and the outcome decision from it | the service reads three shared fields after the await | REQ-004; AC-3; AC-6 | `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py` protocol `:37-51`, `_build_selected_hits` `:164-170`, `run_pipeline` `:172-190`, `_augment_or_convert` `:192-203`, `run_debug_pipeline` `:205-225`, `fmt_run_pipeline` `:227-246` (checked in Step 2) | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py`; `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | Verified |
| `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py` | Modify: rebuild the fake pipelines around `augment_run` returning an `AugmentRunResult` instead of `augment` plus `last_*` attributes | the service no longer calls `augment` or reads `last_*` | REQ-004; REQ-006; AC-3; AC-6 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py` fakes `:89-308` (checked in Step 2) | itself | Verified |
| `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | Modify: rebuild the fake pipeline helper around `augment_run` | same reason | REQ-004; REQ-006; AC-6 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` `:736-739`, `:769` (checked in Step 2) | itself | Verified |
| `tests/rag/test_pipeline_concurrency.py` | Create: new test that runs two overlapping requests on one `RagPipeline` (the first blocked in its refiner until the second completes) and asserts each result carries its own text, hits, stage records, outcome, and timings | the Issue's missing regression layer | REQ-001; REQ-002; REQ-006; AC-1; AC-5 | `tests/rag/test_pipeline_refiner_fallback_counters.py` `_make_pipeline` and `_augment_with_refiner` `:46-83` (the patch pattern for the database and search leg) (checked in Step 2) | itself | Verified |
| `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md` | Modify: describe that `run_refiner` returns the refine result with its stage record and that the refiner holds no cross-request state | the document says the class maintains its own `StageResult` tracking and that `run_refiner` appends one | REQ-007; AC-7 | `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md` `:45`, `:71-86` (checked in Step 2) | N/A: documentation | Verified |
| `docs/21_rag/rag_04_dto-models-types.md` | Modify: add the new fields of `PipelineRunResult`, describe `AugmentRunResult`, and state that the outcome is carried by the result and mirrored in `last_outcome` | the document names `last_outcome` as the exposure | REQ-007; AC-7 | `docs/21_rag/rag_04_dto-models-types.md` `:94`, `:98` (checked in Step 2) | N/A: documentation | Verified |
| `docs/21_rag/rag_03_01_query_pipeline-overview.md` | Modify: change the outcome sentence to say it is derived once per request and returned in the per-request result | the sentence says the outcome is exposed as `RagPipeline.last_outcome` | REQ-007; AC-7 | `docs/21_rag/rag_03_01_query_pipeline-overview.md` `:62` (checked in Step 2) | N/A: documentation | Verified |
| `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md` | Modify: state that `get_diagnostics()` describes the latest completed run of a shared instance and is not request-scoped | the document describes it as the last execution without that limit | REQ-005; REQ-007; AC-7 | `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md` `:45-53` (checked in Step 2) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/rag/pipeline_refiner.py` | `RefineResult` (`text`, `reason`) is returned by `refine_reranked_chunks` and stays unchanged | `scripts/rag/augment.py`; REQ-002 |
| `scripts/rag/models_data.py` | `TwoStageFetchResult` definition used by the new result types | `scripts/rag/stage.py`; REQ-001 |
| `scripts/rag/diagnostics.py` | `PipelineDiagnostics` builds `get_diagnostics()` from the snapshot fields | `scripts/rag/pipeline.py`; REQ-005 |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` | The async `call_tool` endpoint that makes overlapping requests possible | REQ-004 |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py` | `RagRunResponse` and `RagDebugResponse` payload shapes that must not change | `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py`; REQ-004 |
| `tests/rag/test_pipeline_outcomes.py` | Reads `last_outcome` after `augment`; must stay green through the snapshot | `scripts/rag/pipeline.py`; REQ-005 |
| `tests/rag/test_rag_pipeline.py` | Reads `last_*` after `run`; must stay green | `scripts/rag/pipeline.py`; REQ-005 |

## Acceptance Criteria
- AC-1 (REQ-001): `augment_run` returns an `AugmentRunResult` whose text, fetch result, timings, stage records (including the refiner record), diagnostics, and outcome come from that request; `augment` returns the same text as before.
- AC-2 (REQ-002): `AugmentRefiner` has no `last_stage_results` or `reset_request_state`, and two requests cannot see each other's refiner record.
- AC-3 (REQ-003, REQ-004): `PipelineRunResult` carries `fetch_result` and `timings`, defaulted, and the service builds `selected_hits` and `elapsed` from the returned result.
- AC-4 (REQ-005): after `run` and after `augment_run`, `last_*` equals the finished run's values, and the field comments and `get_diagnostics` docstring state that they are not request-scoped.
- AC-5 (REQ-006): the overlap test shows no cross-request mixing and fails on the pre-change code (verified locally once).
- AC-6 (REQ-004): `rg "pipeline\.last_" scripts/mcp_servers` returns nothing, and the tool response payloads are unchanged.
- AC-7 (REQ-007): the four documents match the code and `uv run python tools/check_docs_consistency.py --domain rag` exits 0.

## Tests
- Overlap test (`tests/rag/test_pipeline_concurrency.py`, REQ-001, REQ-002, REQ-006): two requests on one pipeline, the first blocked in the refiner until the second completes; assert per-request text, hits, stage records, outcome, and timings, including an empty outcome for one request and a non-empty one for the other.
- Lifecycle and refiner tests as in the target rows (REQ-002, REQ-003, REQ-006).
- Service and endpoint tests rebuilt around `augment_run` (REQ-004, REQ-006), keeping every existing behavioral assertion (empty text, failure error, debug payload).
- Regression: `tests/rag` and `tests/mcp_servers/rag_pipeline` stay green (1493 passed at baseline); any further test that pins the replaced internals is fixed within the rows above or the Plan is amended.
- diff-cover: the changed `scripts/` lines are executed by the new and updated tests (`rules/toolchain.md` section 7).

## Documentation Impact
Yes (REQ-007): the four documents in the target rows, named through `docs/00_index.md`'s RAG pipeline rows. State intent and boundaries (per-request result, snapshot semantics, stateless refiner), not code listings (`skills/DESIGN.md` Avoid implementation-reference duplication).

## Assumptions
- Result-object route chosen over a lock (Step 2). It is safe whether or not a deployment-level guarantee serializes the calls.
- The Issue's constraint "`AugmentRefiner` internal state handling stays within its own object" is read as no redesign beyond what the sharing requires; the verified hazard is that object's shared list, which the change removes (judgment during analysis, not an unverified claim).
- Keeping `last_*` as a snapshot, assigned once and synchronously at the end of `run` and `augment_run`, is acceptable because the service stops reading them; their remaining readers are tests and `get_diagnostics`, which the documentation now labels as latest-run, not request-scoped.
- With `use_search=False`, `augment` returns an empty text without touching `last_*` today; `augment_run` returns an empty result with the default success outcome and also leaves `last_*` untouched, so the `fmt_run_pipeline` text for that configuration is unchanged.
- Overlap judgment (Step 8b): `scripts/rag/stage.py` is also a target of the dead-exports plan (`__all__` lines) and the min-score plan (a `PipelineContext` field), both compatible with adding result types in a different region; `scripts/rag/stage_lifecycle.py` is also a target of the min-score plan, which this Plan follows (`Depends on` above); `tests/rag/test_stage_lifecycle.py` is also a target of the min-score plan, which edits other tests of the same file, so they are compatible. `docs/21_rag/rag_03_01_query_pipeline-overview.md`, `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md`, and `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md` are not targets of another plan.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the Agent actually issues overlapping `rag_run_pipeline` calls, and whether a deployment-level guarantee serializes them | No call-concurrency record and no repository guard | None needed for the design; read tool-call logs after deploy for the operations record | False |
| UNK-02 | Whether another test outside the target rows pins `reset_request_state`, `last_stage_results`, or the `augment`-plus-`last_*` service fakes | Only the files found by `rg` over `tests/` were read | The implementation phase runs `uv run pytest tests/rag tests/mcp_servers/rag_pipeline`; a failure in an unlisted file is a Plan amendment (`tools/amend_plan.py`) | False |
| UNK-03 | Whether `last_*` should be removed in a later issue once only tests read them | No decision recorded; the blast radius is about 130 test references | File a separate issue after this Plan lands | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/stage.py` | Modify | Medium: result types used by lifecycle and pipeline; new fields are defaulted | 4 | High (91% single author) | not applicable (rsynced) |
| `scripts/rag/stage_lifecycle.py` | Modify | Low: two values added to one return | 7 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/test_stage_lifecycle.py` | Modify | Low | 6 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/augment.py` | Modify | Medium: removes a public property and method; one production caller (`RagPipeline.augment`) | 3 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/pipeline.py` | Modify | High: the pipeline entry point; one production caller (the service) and many tests | 7 | High (98% single author) | not applicable (rsynced) |
| `tests/rag/test_augment_refiner.py` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/test_augment_integration.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/test_pipeline_refiner_fallback_counters.py` | Modify | Low | 5 | High (100% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py` | Modify | Medium: the tool-facing service; payloads unchanged | 4 | High (93% single author) | not applicable (rsynced) |
| `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py` | Modify | Medium: about 25 fake sites | 5 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | Modify | Low | 8 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/test_pipeline_concurrency.py` | Create | Low | N/A (new) | N/A (new) | not applicable (rsynced) |
| `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md` | Modify | Low | 6 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_04_dto-models-types.md` | Modify | Low | 9 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_03_01_query_pipeline-overview.md` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md` | Modify | Low | 5 | High (100% single author) | not applicable (rsynced) |

## Design
- Architecture (Step 3): the new types live in `rag.stage` (already imported by the lifecycle and pipeline) and `rag.augment`; the service imports `rag.stage` types only under its existing lazy-import discipline for `rag.pipeline`; `lint-imports` reports 10 contracts kept at HEAD, `mcp_servers.rag_pipeline` must not import `mcp_servers.mdq` (unaffected).
- Consumer scan (`rg`, Step 3): production readers of the shared fields are only the service lines named above and `RagPipeline.get_diagnostics`; production callers of `augment` are the service only; `run_refiner` has one production caller (`RagPipeline.augment`); `last_stage_results`, `reset_request_state` have no other production reader. Tests are the target rows.
- Result types: `AugmentRunResult` is frozen and built from locals (`PipelineRunResult`, `RefinerRun.stage_result`, `derive_outcome`); `timings` is copied so a later run cannot mutate it.
- Failure behavior unchanged: a database open failure still raises `RagPipelineError` and sets `last_outcome` to failure; `RagLayerError` still converts to `RagPipelineServiceError` in the service before any result is read.
- Snapshot discipline: the `last_*` assignment is one contiguous block with no await, so a reader never sees a half-written snapshot, although it may see another request's finished run.
- Predictable fallout: module sizes are far below the 32768 B gate (`scripts/rag/pipeline.py` 11728 B, `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py` 12097 B); no `tools/` change; `generate_reference_table.py --check` reports no drift for `scripts/rag` at HEAD, and the removed `AugmentRefiner` members are not in a generated-reference domain (not affected); pinned counts: none found for these members.
- Persisted schema check: not applicable.
- Operational dependency inspection (Step 3): no process holds `/opt/llm/db/rag.sqlite`; no MCP server listens on the development host, so a live overlap probe is not possible here and the overlap test stands in for it.

## Implementation steps
1. **Phase 1: Result types**
   - [ ] Add the defaulted `fetch_result` and `timings` fields to `PipelineRunResult` and define `AugmentRunResult` (REQ-001; REQ-003; `scripts/rag/stage.py`).
   - [ ] Return the run's fetch result and a copy of its timings from the lifecycle (REQ-003; `scripts/rag/stage_lifecycle.py`).
   - [ ] Add the lifecycle tests for the new fields (REQ-003; `tests/rag/test_stage_lifecycle.py`).
2. **Phase 2: Stateless refiner and per-request pipeline result**
   - [ ] Define `RefinerRun`, return it from `run_refiner`, and remove the shared list, its property, and `reset_request_state` (REQ-002; `scripts/rag/augment.py`).
   - [ ] Add `augment_run`, make `augment` its wrapper, derive everything locally, assign the `last_*` snapshot once, and document the snapshot (REQ-001; REQ-005; `scripts/rag/pipeline.py`).
   - [ ] Adapt the refiner tests and remove the property tests (REQ-002; REQ-006; `tests/rag/test_augment_refiner.py`; `tests/rag/test_augment_integration.py`).
   - [ ] Replace the `reset_request_state` test with the independence test (REQ-002; REQ-006; `tests/rag/test_pipeline_refiner_fallback_counters.py`).
3. **Phase 3: Service reads the result**
   - [ ] Switch the protocol and the service to `augment_run` and the returned result (REQ-004; `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py`).
   - [ ] Rebuild the service and endpoint test fakes (REQ-004; REQ-006; `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py`; `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py`).
4. **Phase 4: Overlap regression test**
   - [ ] Create the overlapping-request test and verify once locally that it fails on the pre-change code (REQ-006; `tests/rag/test_pipeline_concurrency.py`).
5. **Phase 5: Documentation**
   - [ ] Update the refiner, result-type, outcome, and diagnostics descriptions (REQ-007; `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md`; `docs/21_rag/rag_04_dto-models-types.md`; `docs/21_rag/rag_03_01_query_pipeline-overview.md`; `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md`).
6. **Phase 6: Deployment & Verification**
   - [ ] Hand-off to `skills/deploy/SKILL.md`: the change is committed and pushed first, and deploying is the user's decision (approval gate); the `mcp_rag_pipeline` binary needs the normal rebuild and deploy. Then run the fast validation gates, the diff-cover run, and the docs consistency check (REQ-004; `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/rag/stage.py`, `scripts/rag/stage_lifecycle.py` | Unit | `uv run pytest tests/rag/test_stage_lifecycle.py -v` | new field tests pass |
| `scripts/rag/augment.py`, `scripts/rag/pipeline.py` | Unit | `uv run pytest tests/rag/test_augment_refiner.py tests/rag/test_augment_integration.py tests/rag/test_pipeline_refiner_fallback_counters.py tests/rag/test_pipeline_outcomes.py tests/rag/test_rag_pipeline.py -v` | all pass |
| `tests/rag/test_pipeline_concurrency.py` | Concurrency regression | `uv run pytest tests/rag/test_pipeline_concurrency.py -v`; then run it once against the pre-change code (stash the production edits locally, do not commit) | passes after the change; fails before it |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py` | Unit | `uv run pytest tests/mcp_servers/rag_pipeline -v`; `rg "pipeline\.last_" scripts/mcp_servers` | all pass; no match |
| `scripts/rag/` and the service | Regression | `uv run pytest tests/rag tests/mcp_servers/rag_pipeline -q` | all pass (1493 at baseline plus the new tests) |
| all changed Python files | Lint and types | `uv run ruff format --check` and `uv run ruff check` on the changed files; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`; `PYTHONPATH=scripts uv run lint-imports` | no finding |
| the four documents | Docs consistency | `uv run python tools/check_docs_consistency.py --domain rag` | exit 0 |
| whole diff | Gates and coverage | `uv run python tools/run_validation_gates.py`; diff-cover per `rules/toolchain.md` section 7 | no Fail; `--fail-under=90` reached |

## Risks
- **Risk**: a test outside the target rows pins a replaced internal (high likelihood given about 130 references to `last_*`) → **Mitigation**: the snapshot keeps `last_*` valid, the affected files found by `rg` are target rows, and UNK-02 routes any further file through a Plan amendment instead of an unplanned edit.
- **Risk**: removing `last_stage_results` and `reset_request_state` breaks a consumer outside the scanned set → **Mitigation**: `rg` over `scripts`, `tests`, `tools`, and `docs` found only the listed sites; mypy fails on any remaining attribute access.
- **Risk**: the service rewrite changes a tool response by accident → **Mitigation**: REQ-004 fixes the payload shape, and the rebuilt service tests keep every behavioral assertion (empty text, failure error, debug payload).
- **Risk**: the snapshot still lets `get_diagnostics()` report another request's run → **Mitigation**: stated as not request-scoped in the code comments and the documentation (REQ-005, REQ-007); the service no longer depends on it.
- **Risk**: the same lifecycle lines are changed by the min-score plan → **Mitigation**: this Plan depends on that Plan and builds on its `ctx.min_score_applied`.
- **Risk**: the overlap test is timing-sensitive → **Mitigation**: it synchronizes with `asyncio.Event` objects instead of sleeps, so the interleaving is deterministic.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the result types and return the fetch result and timings from the lifecycle | Completed | — | 20261222-174314 |  |
| 2 | Make the refiner stateless and add `augment_run` with the `last_*` snapshot | Completed | — | 20261222-174314 |  |
| 3 | Switch the service and its test fakes to `augment_run` | Completed | — | 20261222-174314 |  |
| 4 | Create the overlapping-request regression test | Completed | — | 20261222-174314 |  |
| 5 | Update the four RAG documents | Completed | — | 20261222-174314 |  |
| 6 | Deploy hand-off and verification gates | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261222-171905_1_scripts_rag_stage.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261222-171905_2_scripts_rag_stage_lifecycle.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261222-171905_3_tests_rag_test_stage_lifecycle.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261222-171905_4_scripts_rag_augment.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261222-171905_5_scripts_rag_pipeline.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261222-171905_7_tests_rag_test_augment_integration.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261222-171905_9_scripts_mcp_servers_rag_pipeline_rag_pipeline_service.py.md | 3,6 | Procedure | Completed | — | — |
| implementations/20261222-171905_12_tests_rag_test_pipeline_concurrency.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261222-171905_13_docs_21_rag_rag_03_05_query_pipeline-augment-stages.md.md | 5 | Procedure | Completed | — | — |
| implementations/20261222-171905_14_docs_21_rag_rag_04_dto-models-types.md.md | 5 | Procedure | Completed | — | — |
| implementations/20261222-171905_15_docs_21_rag_rag_03_01_query_pipeline-overview.md.md | 5 | Procedure | Completed | — | — |
| implementations/20261222-171905_16_docs_21_rag_rag_03_03_query_pipeline-context-and-diagnostics.md.md | 5 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261221-041236_ragrev002_pipeline-last-state-shared.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261222-153302
- **Evidence revision**: 1ce800106462dce4c7f1c05ee11d385612f37f9d
- **Related target files**: `scripts/rag/stage.py`, `scripts/rag/stage_lifecycle.py`, `tests/rag/test_stage_lifecycle.py`, `scripts/rag/augment.py`, `scripts/rag/pipeline.py`, `tests/rag/test_augment_refiner.py`, `tests/rag/test_augment_integration.py`, `tests/rag/test_pipeline_refiner_fallback_counters.py`, `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py`, `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py`, `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py`, `tests/rag/test_pipeline_concurrency.py`, `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md`, `docs/21_rag/rag_04_dto-models-types.md`, `docs/21_rag/rag_03_01_query_pipeline-overview.md`, `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Implementation Intent; result types lack the needed values and `augment()` returns a str (Step 2) | `scripts/rag/stage.py` | 1 | AC-1, AC-3 | `tests/rag/test_stage_lifecycle.py`, `tests/rag/test_pipeline_concurrency.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes; `PipelineRunResult` has no fetch result or timings (Step 2) | `scripts/rag/stage.py` | 1 | AC-1, AC-3 | `tests/rag/test_stage_lifecycle.py`, `tests/rag/test_pipeline_concurrency.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes; `PipelineRunResult` has no fetch result or timings (Step 2) | `scripts/rag/stage_lifecycle.py` | 1 | AC-3 | `tests/rag/test_stage_lifecycle.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes; `PipelineRunResult` has no fetch result or timings (Step 2) | `tests/rag/test_stage_lifecycle.py` | 1 | AC-3 | `tests/rag/test_stage_lifecycle.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes (verification found the refiner's shared list is itself shared); `scripts/rag/augment.py` (Step 2) | `scripts/rag/augment.py` | 2 | AC-2 | `tests/rag/test_augment_refiner.py`, `tests/rag/test_pipeline_refiner_fallback_counters.py` | Derived from confirmed evidence |
| REQ-001 | Implementation Intent; result types lack the needed values and `augment()` returns a str (Step 2) | `scripts/rag/pipeline.py` | 2 | AC-1, AC-4 | `tests/rag/test_pipeline_outcomes.py`, `tests/rag/test_rag_pipeline.py`, `tests/rag/test_pipeline_concurrency.py` | Confirmed by repository evidence |
| REQ-005 | Implementation Intent (keep or retire `last_*`); about 130 test references (Step 2) | `scripts/rag/pipeline.py` | 2 | AC-1, AC-4 | `tests/rag/test_pipeline_outcomes.py`, `tests/rag/test_rag_pipeline.py`, `tests/rag/test_pipeline_concurrency.py` | Derived from confirmed evidence |
| REQ-002 | Required Changes (verification found the refiner's shared list is itself shared); `scripts/rag/augment.py` (Step 2) | `tests/rag/test_augment_refiner.py` | 2 | AC-2 | `tests/rag/test_augment_refiner.py` | Derived from confirmed evidence |
| REQ-006 | Required Changes and Acceptance Criteria (overlap test); fakes and pinned internals found in Step 2 | `tests/rag/test_augment_refiner.py` | 2 | AC-2 | `tests/rag/test_augment_refiner.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes (verification found the refiner's shared list is itself shared); `scripts/rag/augment.py` (Step 2) | `tests/rag/test_augment_integration.py` | 2 | AC-2 | `tests/rag/test_augment_integration.py` | Derived from confirmed evidence |
| REQ-006 | Required Changes and Acceptance Criteria (overlap test); fakes and pinned internals found in Step 2 | `tests/rag/test_augment_integration.py` | 2 | AC-2 | `tests/rag/test_augment_integration.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes (verification found the refiner's shared list is itself shared); `scripts/rag/augment.py` (Step 2) | `tests/rag/test_pipeline_refiner_fallback_counters.py` | 2 | AC-2, AC-5 | `tests/rag/test_pipeline_refiner_fallback_counters.py` | Derived from confirmed evidence |
| REQ-006 | Required Changes and Acceptance Criteria (overlap test); fakes and pinned internals found in Step 2 | `tests/rag/test_pipeline_refiner_fallback_counters.py` | 2 | AC-2, AC-5 | `tests/rag/test_pipeline_refiner_fallback_counters.py` | Confirmed by repository evidence |
| REQ-004 | Required Changes; the service reads three shared fields after the await (Step 2) | `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py` | 3, 6 | AC-3, AC-6 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py`, `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | Confirmed by repository evidence |
| REQ-004 | Required Changes; the service reads three shared fields after the await (Step 2) | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py` | 3 | AC-3, AC-6 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py` | Confirmed by repository evidence |
| REQ-006 | Required Changes and Acceptance Criteria (overlap test); fakes and pinned internals found in Step 2 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py` | 3 | AC-3, AC-6 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py` | Confirmed by repository evidence |
| REQ-004 | Required Changes; the service reads three shared fields after the await (Step 2) | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | 3 | AC-6 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | Confirmed by repository evidence |
| REQ-006 | Required Changes and Acceptance Criteria (overlap test); fakes and pinned internals found in Step 2 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | 3 | AC-6 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | Confirmed by repository evidence |
| REQ-001 | Implementation Intent; result types lack the needed values and `augment()` returns a str (Step 2) | `tests/rag/test_pipeline_concurrency.py` | 4 | AC-1, AC-5 | `tests/rag/test_pipeline_concurrency.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes (verification found the refiner's shared list is itself shared); `scripts/rag/augment.py` (Step 2) | `tests/rag/test_pipeline_concurrency.py` | 4 | AC-1, AC-5 | `tests/rag/test_pipeline_concurrency.py` | Derived from confirmed evidence |
| REQ-006 | Required Changes and Acceptance Criteria (overlap test); fakes and pinned internals found in Step 2 | `tests/rag/test_pipeline_concurrency.py` | 4 | AC-1, AC-5 | `tests/rag/test_pipeline_concurrency.py` | Confirmed by repository evidence |
| REQ-007 | Documentation Impact; documents describing `last_outcome`, `PipelineRunResult`, and the refiner found in Step 2 | `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md` | 5 | AC-7 | Validation plan row 7 (docs consistency check) | Confirmed by repository evidence |
| REQ-007 | Documentation Impact; documents describing `last_outcome`, `PipelineRunResult`, and the refiner found in Step 2 | `docs/21_rag/rag_04_dto-models-types.md` | 5 | AC-7 | Validation plan row 7 (docs consistency check) | Confirmed by repository evidence |
| REQ-007 | Documentation Impact; documents describing `last_outcome`, `PipelineRunResult`, and the refiner found in Step 2 | `docs/21_rag/rag_03_01_query_pipeline-overview.md` | 5 | AC-7 | Validation plan row 7 (docs consistency check) | Confirmed by repository evidence |
| REQ-005 | Implementation Intent (keep or retire `last_*`); about 130 test references (Step 2) | `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md` | 5 | AC-7 | N/A | Derived from confirmed evidence |
| REQ-007 | Documentation Impact; documents describing `last_outcome`, `PipelineRunResult`, and the refiner found in Step 2 | `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md` | 5 | AC-7 | Validation plan row 7 (docs consistency check) | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261222-171905 -->
