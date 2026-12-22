## Goal
Pin that the lifecycle's run result carries the fetch result and an independent copy of the timings (REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: new tests in `tests/rag/test_stage_lifecycle.py`. Not in scope: the min-score tests already there.

## Assumptions
- Design chosen in the Plan (Step 2): a per-request result object, not a lock. The `last_*` fields stay as a documented latest-run snapshot because about 130 test references read them; the service stops reading them.
- Procedures of this Plan are implemented in `seq` order within one batch; between the refiner procedure and the pipeline procedure the package does not import cleanly (the pipeline still expects the old refiner return), so run the validators and tests only after the last code procedure of the batch.
- This Plan depends on the min-score Plan, which has landed: the fetch result is already built from `ctx.min_score_applied` in `scripts/rag/stage_lifecycle.py`.
- The existing `test_last_fetch_result_set` and `test_timing_dict_reset_on_each_run` show the fixtures (`lifecycle`, `mock_cfg`, patched `_run_stage`) to reuse.

## Design decisions
- Two tests: identity of the returned fetch result with `last_fetch_result`, and independence of the returned timings from later runs.

## Alternatives considered
N/A: tests only.

## Implementation
### Target file
`tests/rag/test_stage_lifecycle.py`

### Procedure
1. Add `test_run_result_carries_the_fetch_result` (new): after `lifecycle.run(...)` with `_run_stage` patched, assert `result.fetch_result is lifecycle.last_fetch_result` and that its `hits` equal the context's reranked hits.
2. Add `test_run_result_timings_are_an_independent_copy` (new): mutate `lifecycle.last_timings` after the run (or run a second time) and assert `result.timings` is unchanged and is not the same object.

### Method
Use the same `patch.object(lifecycle, "_run_stage")` pattern as the neighboring tests.

### Details
Keep each test independent of the others; no module-level state.

## Compatibility considerations
N/A: tests only.

## Security considerations
N/A: no input, trust boundary, or credential is touched.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/test_stage_lifecycle.py -v` passes.
- Run once per batch after the last code procedure: `uv run pytest tests/rag tests/mcp_servers/rag_pipeline -q`; `uv run ruff format --check` and `uv run ruff check` on the changed files; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`; `PYTHONPATH=scripts uv run lint-imports`; `uv run python tools/run_validation_gates.py`; diff-cover per `rules/toolchain.md` section 7.

## Completion criteria
- Both tests exist and pass; the first fails when the lifecycle does not pass `fetch_result` (verified once).

## Out of Scope
- Production files.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the two lifecycle tests | Completed | 20261222-174300 | 20261222-174300 | ragrev002 implemented; batch validation passed |
| 2 | Run the targeted tests and the validation sequence once the whole batch is implemented | Completed | 20261222-174300 | 20261222-174300 | ragrev002 implemented; batch validation passed |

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
- **Requirement ID**: `REQ-003` (pin the new result fields)
- **Source issue**: `issues/20261221-041236_ragrev002_pipeline-last-state-shared.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261222-153302_ragrev002_pipeline-last-state-shared.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-171905
- **Related target files**: `tests/rag/test_stage_lifecycle.py`
