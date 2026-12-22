# Stop reading per-run pipeline state from shared last_* instance fields

## Priority
Medium

## Summary

`RagPipelineService` reuses one `RagPipeline` instance for every request, and per-run state lives in `last_*` instance fields written across await boundaries, so concurrent `rag_run_pipeline` calls interleave: a later request overwrites the fields while an earlier request is still awaiting, and the earlier response carries the later request's hits, stage records, and diagnostics.

## Background

`scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py` builds one `RagPipeline` in `start()` and reuses it via `_pipeline_or_raise`. `scripts/rag/pipeline.py` writes `self.last_timings`, `self.last_stage_results`, `self.last_fetch_result`, and `self.last_outcome` across await boundaries (the refiner is an LLM call bounded by `refiner_timeout`); `run_pipeline`/`run_debug_pipeline` read `pipeline.last_fetch_result` after `await pipeline.augment(...)` to build `selected_hits`. No `asyncio.Lock` or `Semaphore` exists in the service, the server `call_tool` endpoint, or `scripts/mcp_servers/dispatch.py`. `AugmentRefiner.reset_request_state` at the top of each `augment` can also clear records an in-flight request has not yet merged. `issues/done/20260913-163623_race002_pipeline_context_concurrency.md` closed the `PipelineContext` in-run state question; the pipeline-instance `last_*` surface across requests was not named there and no commit implemented a guard.

Adversarial verification (2026-12-22, against current source):

- `Explicit in code` (confirmed): `RagPipelineMCPService.start` builds one `RagPipeline`; `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` serves `call_tool` as an `async def` endpoint; `rg` finds no `asyncio.Lock` or `Semaphore` in `scripts/mcp_servers` (the only locks are `threading.Lock` in unrelated modules). Two overlapping `rag_run_pipeline` calls on one process therefore interleave at every `await`.
- `Explicit in code` (correction, the issue understates the surface): the service reads three shared fields after the await, not one. `run_pipeline` and `run_debug_pipeline` read `pipeline.last_fetch_result`; `run_debug_pipeline` also reads `pipeline.last_timings` for `elapsed`; `fmt_run_pipeline` reads `pipeline.last_outcome` to choose between the empty-result text, the failure error, and the augmented text. The `last_outcome` read is the most harmful: a request can return "no relevant documents" or raise a pipeline failure because of another request's outcome.
- `Explicit in code` (correction, new): the result objects do not carry what the service needs. `PipelineRunResult` holds `queries`, `search_results`, `merged`, `reranked`, `augment_result`, `stage_results`, and `diagnostics`, but no fetch result, no timings, and no outcome; the outcome is derived inside `RagPipeline.run` and `augment` from the shared fields. `augment()` returns only a `str`. The result-object route therefore needs a new typed return value, not only a change of the readers.
- `Explicit in code` (new, a second shared surface): `RagPipeline.augment` merges `self.last_stage_results + tuple(self._augment_refiner.last_stage_results)` after `await run_refiner(...)`, and `AugmentRefiner.run_refiner` appends to its own shared list, while `reset_request_state()` at the top of every `augment` replaces that list. A second request starting during the first request's refiner call erases the first request's refiner record before it is merged. This is inside `RagPipeline`, so a service-level change alone cannot fix it.
- `Explicit in code` (confirmed, scoping): `RagPipelineStageLifecycle` is created per `RagPipeline.run`, so `ctx` and the lifecycle's own `last_*` are request-local; the sharing exists only from `RagPipeline.run` upward.
- `Verified by test` (new, blast radius): `last_*` fields and `get_diagnostics()` are referenced in more than ten test files (about 130 references; the largest are `test_pipeline_refiner_fallback_counters.py`, `test_rag_pipeline_mcp_service.py`, `test_rag_pipeline.py`, `test_stage_lifecycle.py`, `test_pipeline_outcomes.py`). Retiring the fields is therefore a large change; keeping them as a documented latest-run snapshot is small. `get_diagnostics()` has no production caller under `scripts/`.
- `Needs confirmation` (unchanged): whether the Agent actually issues overlapping `rag_run_pipeline` calls; no repository guard prevents it, so the plan must not rely on it.

## Problem

When request B finishes its `run()` while request A awaits its refiner, A's response can mix B's `selected_hits`, stage records, and `last_search_diagnostics`; diagnostics and outcomes can be attributed to the wrong query whenever the agent issues parallel RAG tool calls.

## Reason for Change

The typed `PipelineRunResult`/`RefineResult` already carry `stage_results`, `diagnostics`, and `augment_result`; process-lifetime mutable run state on a shared object is the concurrency shape this repository has already ruled against (race002).

## Implementation Intent

Add a typed per-request result to the pipeline (the text, the selected fetch result, the timings, the stage records including the refiner record, the diagnostics, and the derived outcome) returned by a new method, and have the service read only that object. Keep `augment()` as a thin wrapper that returns the text of the new method, so the many existing callers and tests keep working. Keep the `last_*` fields, written from the returned result, with an explicit docstring claim that they describe the latest completed run of a shared instance and are not request-scoped. Make the refiner return its own stage record instead of appending to a shared list, which also makes `reset_request_state` unnecessary for the new path. The result-object route is selected over an `asyncio.Lock` because it removes the sharing rather than gating it and adds no head-of-line blocking behind a slow LLM call.

## Target Files or Areas

- `scripts/rag/pipeline.py` (`last_*` fields, `run`, `augment`, the stage-record merge)
- `scripts/rag/augment.py` (`AugmentRefiner.run_refiner`, `reset_request_state`)
- `scripts/rag/stage.py` (the new result type, or `models_result.py`; placement decided in the Plan)
- `scripts/rag/stage_lifecycle.py` (supplies the fetch result and timings to the result)
- `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py` (`run_pipeline`, `run_debug_pipeline`, `selected_hits`)
- `scripts/mcp_servers/rag_pipeline/rag_pipeline_tools.py` (debug path consumer, reference)
- `tests/rag/test_pipeline_outcomes.py`, `tests/rag/test_rag_pipeline.py`

## Required Changes

- `run_pipeline`, `run_debug_pipeline`, and `fmt_run_pipeline` no longer read `pipeline.last_fetch_result`, `last_timings`, or `last_outcome`; they read the returned per-request result.
- The refiner stage record travels in the refiner's return value; no request can erase another request's record.
- `RagPipelineLike` (the service's protocol) describes the new method.
- A test runs two overlapping requests (a slow refiner on the first) and asserts each response carries its own query's hits, stage records, outcome, and timings, including the empty-versus-non-empty outcome case.

## Constraints

- Response payload shape unchanged.
- `AugmentRefiner` internal state handling stays within its own object.
- If a deployment-level guarantee already serializes rag_pipeline calls, the finding narrows to direct construction paths — see Unresolved Questions; the result-object route is safe under either.

## Acceptance Criteria

- An overlapping-request test shows no cross-request mixing.
- `rg` shows no `pipeline.last_` reads in the service after the result-object route lands.

## Testing Expectations

Targeted pytest on `tests/rag/test_pipeline_outcomes.py` and `tests/rag/test_rag_pipeline.py` plus a new overlap test. No full-suite run.

## Documentation Impact

If RAG pipeline docs describe per-request diagnostics ownership, confirm one sentence reflects result-object reads.

## Out of Scope

`PipelineContext` in-run state (closed by race002); MCP dispatch concurrency model; agent-side call serialization.

## Dependencies

- `issues/done/20260913-163623_race002_pipeline_context_concurrency.md` (landed) — this issue extends the same posture to the pipeline-instance surface.
- Order: file after `issues/20261221-041237_ragrev003_min-score-applied-misreport.md` (both change the fetch-result construction in `scripts/rag/stage_lifecycle.py`; ragrev003 first so this issue builds on the settled `min_score_applied` source). Also related, same files: `issues/20261221-041238_ragrev004_dead-prompt-stage-exports.md` (`scripts/rag/stage.py` `__all__`).

## Unresolved Questions

- Whether a deployment-level guarantee serializes rag_pipeline calls: no guarantee exists in the repository (see Background); the result-object route is selected because it is safe under either answer, so this stays `Needs confirmation` only for the operations record, not for the design.
- Whether `last_*` should be removed in a later issue once the production readers are gone (`Needs confirmation`; out of scope here because of the test blast radius).

## AI Implementation Instruction

Result-object route by default; do not add locks unless the owner records why result objects are insufficient.

## Traceability

- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-041236
- **Related target files**: `scripts/rag/pipeline.py`, `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py`
