## Goal
Make the MCP service read `selected_hits`, `elapsed`, and the outcome from the `AugmentRunResult` of its own request instead of the shared `pipeline.last_*` fields, without changing any tool response payload (REQ-004), and rebuild the test fakes (REQ-006).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: the protocol, `run_pipeline`, `run_debug_pipeline`, `fmt_run_pipeline`, and the helper that calls the pipeline, in `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py`, plus the two companion test files. Not in scope: `RagRunResponse` and `RagDebugResponse` shapes, `fmt_debug_pipeline` output, the tool definitions.

## Assumptions
- Design chosen in the Plan (Step 2): a per-request result object, not a lock. The `last_*` fields stay as a documented latest-run snapshot because about 130 test references read them; the service stops reading them.
- Procedures of this Plan are implemented in `seq` order within one batch; between the refiner procedure and the pipeline procedure the package does not import cleanly (the pipeline still expects the old refiner return), so run the validators and tests only after the last code procedure of the batch.
- This Plan depends on the min-score Plan, which has landed: the fetch result is already built from `ctx.min_score_applied` in `scripts/rag/stage_lifecycle.py`.
- Verified in Plan Step 2: after the `await`, the service reads `pipeline.last_fetch_result` (in `run_pipeline` and `run_debug_pipeline`), `pipeline.last_timings` (debug), and `pipeline.last_outcome` (`fmt_run_pipeline`).
- `fmt_run_pipeline` currently calls `run_pipeline` and then reads `pipeline.last_outcome`; `run_pipeline` returns `RagRunResponse`, which has no outcome, so a private helper returning the `AugmentRunResult` serves both.

## Design decisions
- `RagPipelineLike` declares `augment_run(...) -> AugmentRunResult` and drops `augment` and the three `last_*` attributes.
- `_augment_or_convert` keeps its name and the `RagLayerError` to `RagPipelineServiceError` conversion but returns the `AugmentRunResult` from `pipeline.augment_run`.
- A private `_run_result(req, debug_fn)` (new) builds the history string and calls `_augment_or_convert`; `run_pipeline`, `run_debug_pipeline`, and `fmt_run_pipeline` call it, so the outcome comes from the same request as the text.
- `_build_selected_hits` takes the result's `fetch_result`; `elapsed` is `dict(result.timings)`.

## Alternatives considered
N/A: the route was chosen in the Plan.

## Implementation
### Target file
`scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py`

### Procedure
1. Import `AugmentRunResult` from `rag.stage`; update `RagPipelineLike` (remove the `last_*` attributes and the unused `TwoStageFetchResult` import only if nothing else uses it).
2. Change `_augment_or_convert` to return `AugmentRunResult` via `pipeline.augment_run`.
3. Add `_run_result` (new) and use it in `run_pipeline` (text and hits from the result), `run_debug_pipeline` (adds `elapsed` from the result), and `fmt_run_pipeline` (outcome from the result; keep the EMPTY text, FAILURE error, and plain text branches).
4. `rg "pipeline\.last_" scripts/mcp_servers` must return nothing.

### Method
`fmt_run_pipeline` keeps the argument validation and `RagRunRequest` construction; it no longer calls `self.run_pipeline`.

### Details
Behavior for `use_search=False` improves: the result is the default success outcome of that request instead of a stale `last_outcome`.

### Companion test files
- `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py`
  - Procedure: rebuild the fake pipelines (about 25 sites) so `augment_run` is an `AsyncMock` returning an `AugmentRunResult` with the case's text, fetch result, timings, and outcome, and drop the `augment` and `last_*` attributes; the debug-closure tests keep calling the supplied `debug_fn` from inside the fake `augment_run`; keep every behavioral assertion (empty text, failure error, debug payload, `history_context` newline join, `debug_fn` only when requested).
  - Validation: `uv run pytest tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py -v` passes.
- `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py`
  - Procedure: rebuild the fake pipeline helper (around lines 736-739 and 769) around `augment_run` returning an `AugmentRunResult`.
  - Validation: `uv run pytest tests/mcp_servers/rag_pipeline -v` passes.
## Compatibility considerations
- Tool response payloads are unchanged. `RagPipelineLike` is an internal structural protocol; its only implementer is `RagPipeline` (updated in the previous procedure).

## Security considerations
N/A: no input, trust boundary, or credential is touched.

## Rollback considerations
N/A: revert the commit (the code and test procedures of this Plan form one change and are reverted together).

## Validation plan
- Run once per batch after the last code procedure: `uv run pytest tests/rag tests/mcp_servers/rag_pipeline -q`; `uv run ruff format --check` and `uv run ruff check` on the changed files; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`; `PYTHONPATH=scripts uv run lint-imports`; `uv run python tools/run_validation_gates.py`; diff-cover per `rules/toolchain.md` section 7.
- `rg "pipeline\.last_" scripts/mcp_servers` returns no match.

## Completion criteria
- The service reads only the returned result; no `pipeline.last_*` use remains in `scripts/mcp_servers`.
- The rebuilt service and endpoint tests pass with every behavioral assertion kept.

## Out of Scope
- Response model shapes; any change to the pipeline.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261222-172445 | 20261222-174300 | ragrev002 implemented; batch validation passed |
| 2 | Rebuild the fakes of the two companion test files | Completed | 20261222-172445 | 20261222-174300 | ragrev002 implemented; batch validation passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) once after the last code procedure of the batch | Completed | 20261222-172445 | 20261222-174300 | ragrev002 implemented; batch validation passed |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-004` (the service reads the returned result), `REQ-006` (rebuild the fakes)
- **Source issue**: `issues/20261221-041236_ragrev002_pipeline-last-state-shared.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261222-153302_ragrev002_pipeline-last-state-shared.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-171905
- **Related target files**: `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py`, `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py`, `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py`
