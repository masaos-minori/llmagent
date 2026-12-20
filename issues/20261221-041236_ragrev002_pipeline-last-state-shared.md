# Stop reading per-run pipeline state from shared last_* instance fields

## Priority
Medium

## Summary

`RagPipelineService` reuses one `RagPipeline` instance for every request, and per-run state lives in `last_*` instance fields written across await boundaries, so concurrent `rag_run_pipeline` calls interleave: a later request overwrites the fields while an earlier request is still awaiting, and the earlier response carries the later request's hits, stage records, and diagnostics.

## Background

`scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py` builds one `RagPipeline` in `start()` and reuses it via `_pipeline_or_raise`. `scripts/rag/pipeline.py` writes `self.last_timings`, `self.last_stage_results`, `self.last_fetch_result`, and `self.last_outcome` across await boundaries (the refiner is an LLM call bounded by `refiner_timeout`); `run_pipeline`/`run_debug_pipeline` read `pipeline.last_fetch_result` after `await pipeline.augment(...)` to build `selected_hits`. No `asyncio.Lock` or `Semaphore` exists in the service, the server `call_tool` endpoint, or `scripts/mcp_servers/dispatch.py`. `AugmentRefiner.reset_request_state` at the top of each `augment` can also clear records an in-flight request has not yet merged. `issues/done/20260913-163623_race002_pipeline_context_concurrency.md` closed the `PipelineContext` in-run state question; the pipeline-instance `last_*` surface across requests was not named there and no commit implemented a guard.

## Problem

When request B finishes its `run()` while request A awaits its refiner, A's response can mix B's `selected_hits`, stage records, and `last_search_diagnostics`; diagnostics and outcomes can be attributed to the wrong query whenever the agent issues parallel RAG tool calls.

## Reason for Change

The typed `PipelineRunResult`/`RefineResult` already carry `stage_results`, `diagnostics`, and `augment_result`; process-lifetime mutable run state on a shared object is the concurrency shape this repository has already ruled against (race002).

## Implementation Intent

Have the service read per-run state from the returned result objects instead of `last_*` fields, and either retire the `last_*` fields or keep them only for single-caller debug use with an explicit docstring claim; alternatively serialize the service's pipeline calls with an `asyncio.Lock` — the result-object route is preferred because it removes the sharing rather than gating it.

## Target Files or Areas

- `scripts/rag/pipeline.py` (`last_*` fields, `run`, `augment`)
- `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py` (`run_pipeline`, `run_debug_pipeline`, `selected_hits`)
- `scripts/mcp_servers/rag_pipeline/rag_pipeline_tools.py` (debug path consumer, reference)
- `tests/rag/test_pipeline_outcomes.py`, `tests/rag/test_rag_pipeline.py`

## Required Changes

- `run_pipeline`/`run_debug_pipeline` no longer read `pipeline.last_*` (or the calls are serialized and the sharing is explicitly documented).
- A test runs two overlapping `augment` calls and asserts each response carries its own query's hits and diagnostics.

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

## Unresolved Questions

- Whether a deployment-level guarantee serializes rag_pipeline calls (`Needs confirmation`; decides whether the lock alternative is ever needed).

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
