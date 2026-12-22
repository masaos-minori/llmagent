## Goal
Add `RagPipeline.augment_run` returning an `AugmentRunResult` built only from the request's own values, make `augment` its text wrapper, and keep `last_*` as a documented latest-run snapshot assigned once and synchronously (REQ-001, REQ-005).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: `RagPipeline.augment`, the new `augment_run` (new), the `last_*` field comments, and the `get_diagnostics` docstring in `scripts/rag/pipeline.py`. Not in scope: `run`'s behavior and its `last_*` assignments, `derive_outcome`.

## Assumptions
- Design chosen in the Plan (Step 2): a per-request result object, not a lock. The `last_*` fields stay as a documented latest-run snapshot because about 130 test references read them; the service stops reading them.
- Procedures of this Plan are implemented in `seq` order within one batch; between the refiner procedure and the pipeline procedure the package does not import cleanly (the pipeline still expects the old refiner return), so run the validators and tests only after the last code procedure of the batch.
- This Plan depends on the min-score Plan, which has landed: the fetch result is already built from `ctx.min_score_applied` in `scripts/rag/stage_lifecycle.py`.
- Verified in Plan Step 2: `augment` merges `self.last_stage_results` with the refiner's list after `await run_refiner(...)` and re-derives `self.last_outcome`; the service reads `last_*` after the await.
- Behavior to preserve: `use_search=False` returns text `""` without touching `last_*`; a database open failure sets `last_outcome` to failure and raises `RagPipelineError`; `debug_fn` is called with the run's queries, results, merged, reranked hits and the rrf configuration; an empty `reranked` returns text `""` with the outcome derived from the run's stage results.

## Design decisions
- `augment_run(query, debug_fn=None, history_context="") -> AugmentRunResult` (new) carries the former `augment` body, computing every value from locals: the run result (`fetch_result`, `timings`, `diagnostics`, `stage_results`), the `RefinerRun.stage_result`, and `derive_outcome(...)` over the locally merged stage results with `has_results` from the run result.
- `augment` becomes `return (await self.augment_run(...)).text` with its docstring condensed to point at `augment_run` (new).
- The `last_*` snapshot is assigned in one contiguous block with no `await` (`last_stage_results`, `last_outcome`); `run` already assigns the rest synchronously. The `use_search=False` path returns `AugmentRunResult()` and leaves `last_*` untouched.
- Remove the `reset_request_state()` call.

## Alternatives considered
N/A: the route was chosen in the Plan.

## Implementation
### Target file
`scripts/rag/pipeline.py`

### Procedure
1. Add `augment_run` (new) as above; move the body of `augment` into it, replacing reads of `self.last_*` with the locals.
2. Make `augment` delegate and return the text.
3. After the refiner step, build the merged stage-result tuple as `tuple(pipeline_result.stage_results) + (refiner_run.stage_result,)` when the refiner ran, derive the outcome, build the result, then assign `self.last_stage_results` and `self.last_outcome` in one block.
4. Add comments to the `last_*` field declarations and the `get_diagnostics` docstring: they describe the latest completed run of a shared instance and are not request-scoped; the service uses the returned result.
5. Import `AugmentRunResult` from `rag.stage`; remove imports that become unused.

### Method
Text selection is unchanged: the refiner's text when present, else `pipeline_result.augment_result`, and `""` when `reranked` is empty. `timings` is `dict(pipeline_result.timings)`; `stage_results` is a tuple.

### Details
Keep the `RuntimeError` handling around the database open exactly as it is, including the failure outcome and the chained `RagPipelineError`.

## Compatibility considerations
- `augment`'s return value and exceptions are unchanged; `last_*` remain and hold the latest completed run after `run` and `augment_run` (new).
- New public method `augment_run` (new).

## Security considerations
N/A: no input, trust boundary, or credential is touched.

## Rollback considerations
N/A: revert the commit (the code and test procedures of this Plan form one change and are reverted together).

## Validation plan
- Run once per batch after the last code procedure: `uv run pytest tests/rag tests/mcp_servers/rag_pipeline -q`; `uv run ruff format --check` and `uv run ruff check` on the changed files; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`; `PYTHONPATH=scripts uv run lint-imports`; `uv run python tools/run_validation_gates.py`; diff-cover per `rules/toolchain.md` section 7.
- `uv run pytest tests/rag/test_pipeline_outcomes.py tests/rag/test_rag_pipeline.py tests/rag/test_pipeline_refiner_fallback_counters.py -v` pass.

## Completion criteria
- `augment_run` (new) returns the result described; `augment` returns the same text as before; `last_*` snapshot assigned once synchronously and documented; `reset_request_state` call removed.
- The existing outcome and counter tests pass unchanged.

## Out of Scope
- The service and the tests (separate procedures of this Plan); retiring `last_*` (Plan UNK-03).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261222-172445 | 20261222-174300 | ragrev002 implemented; batch validation passed |
| 2 | Run the validation sequence (`rules/toolchain.md`) once after the last code procedure of the batch | Completed | 20261222-172445 | 20261222-174300 | ragrev002 implemented; batch validation passed |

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
- **Requirement ID**: `REQ-001` (per-request augment result), `REQ-005` (documented latest-run snapshot)
- **Source issue**: `issues/20261221-041236_ragrev002_pipeline-last-state-shared.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261222-153302_ragrev002_pipeline-last-state-shared.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-171905
- **Related target files**: `scripts/rag/pipeline.py`
