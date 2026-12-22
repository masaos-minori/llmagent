## Goal
Return the run's fetch result and an independent copy of its timings in the `PipelineRunResult` the lifecycle already builds (REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: the final `PipelineRunResult(...)` construction in `RagPipelineStageLifecycle.run`. Not in scope: the stage loop, `last_*` attributes of the lifecycle (kept), the fetch-result construction.

## Assumptions
- Design chosen in the Plan (Step 2): a per-request result object, not a lock. The `last_*` fields stay as a documented latest-run snapshot because about 130 test references read them; the service stops reading them.
- Procedures of this Plan are implemented in `seq` order within one batch; between the refiner procedure and the pipeline procedure the package does not import cleanly (the pipeline still expects the old refiner return), so run the validators and tests only after the last code procedure of the batch.
- This Plan depends on the min-score Plan, which has landed: the fetch result is already built from `ctx.min_score_applied` in `scripts/rag/stage_lifecycle.py`.
- Verified in Plan Step 2: the lifecycle holds `TwoStageFetchResult` and `last_timings` locally but returns neither; it is created per run, so these values are request-local.
- Overlap judgment (Plan Step 8b): the min-score Plan changed one line of the fetch-result construction and landed first; this edit is after it.

## Design decisions
- Reuse the object already built for `last_fetch_result` as the returned `fetch_result` (one construction, two readers).
- Return `dict(self.last_timings)` so the result's timings are independent of the lifecycle attribute.

## Alternatives considered
N/A: a two-field addition to an existing return.

## Implementation
### Target file
`scripts/rag/stage_lifecycle.py`

### Procedure
1. In `RagPipelineStageLifecycle.run`, bind the `TwoStageFetchResult(...)` to a local before assigning `self.last_fetch_result`.
2. Pass `fetch_result=` and `timings=dict(self.last_timings)` to the returned `PipelineRunResult`.

### Method
Keep the assignment order of the `last_*` attributes unchanged; only the returned object gains two arguments.

### Details
These fields exist after the previous procedure of this Plan added them to `PipelineRunResult`.

## Compatibility considerations
N/A: the returned dataclass gains defaulted fields; existing readers ignore them.

## Security considerations
N/A: no input, trust boundary, or credential is touched.

## Rollback considerations
N/A: revert the commit (the code and test procedures of this Plan form one change and are reverted together).

## Validation plan
- Run once per batch after the last code procedure: `uv run pytest tests/rag tests/mcp_servers/rag_pipeline -q`; `uv run ruff format --check` and `uv run ruff check` on the changed files; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`; `PYTHONPATH=scripts uv run lint-imports`; `uv run python tools/run_validation_gates.py`; diff-cover per `rules/toolchain.md` section 7.

## Completion criteria
- The returned `PipelineRunResult` carries the run's fetch result and a timings copy.
- Lifecycle tests pass at the end of the batch.

## Out of Scope
- The refiner, the pipeline, and the service.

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
- **Requirement ID**: `REQ-003` (run result carries the fetch result and timings)
- **Source issue**: `issues/20261221-041236_ragrev002_pipeline-last-state-shared.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261222-153302_ragrev002_pipeline-last-state-shared.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-171905
- **Related target files**: `scripts/rag/stage_lifecycle.py`
