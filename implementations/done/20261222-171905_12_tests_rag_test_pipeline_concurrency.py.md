## Goal
Add the missing regression layer: two overlapping requests on one `RagPipeline` each return their own text, hits, stage records, outcome, and timings (REQ-001, REQ-002, REQ-006).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: the new test module. Not in scope: production code.

## Assumptions
- Design chosen in the Plan (Step 2): a per-request result object, not a lock. The `last_*` fields stay as a documented latest-run snapshot because about 130 test references read them; the service stops reading them.
- Procedures of this Plan are implemented in `seq` order within one batch; between the refiner procedure and the pipeline procedure the package does not import cleanly (the pipeline still expects the old refiner return), so run the validators and tests only after the last code procedure of the batch.
- This Plan depends on the min-score Plan, which has landed: the fetch result is already built from `ctx.min_score_applied` in `scripts/rag/stage_lifecycle.py`.
- The helper pattern (`_make_pipeline`, the patched `RagDatabaseConnection`, `rag.stages.search._search_all_queries`, `rag.augment.refine_reranked_chunks`) is in `tests/rag/test_pipeline_refiner_fallback_counters.py` and is copied here instead of imported (a private test helper is not a shared fixture).
- The mocks do not suspend, so synchronization uses `asyncio.Event` objects: the first request blocks inside the patched refiner until the second request has finished.

## Design decisions
- Request A returns a refiner result that degrades (`text=None` with a reason); request B returns refined text and succeeds, so outcomes, stage records, and text all differ.
- Run with `asyncio.gather`; request A reaches the refiner first and waits on an event that the test sets after request B returned.
- Assert on each returned `AugmentRunResult` only (not on `last_*`), plus that `last_*` holds one of the two finished runs.

## Alternatives considered
N/A: the design was fixed in the Plan.

## Implementation
### Target file
`tests/rag/test_pipeline_concurrency.py` (new)

### Procedure
1. Create the module with imports and a `_make_pipeline` helper (real `RagPipeline` with `use_search=True`, `use_refiner=True`, MQE off and rerank off, as the counters test does).
2. Add `test_overlapping_requests_do_not_mix_results` (new): patch the database connection, the search leg (distinct hits per request chosen by the query text), and the refiner (blocks request A until an event); gather both requests; assert for each result: its own text, its own `fetch_result.hits`, its own refiner stage record (A degraded with its reason, B success), and its own outcome (A degraded, B success).
3. Add `test_last_snapshot_holds_a_finished_run` (new): after both finish, `last_outcome` equals one of the two results' outcomes and `last_stage_results` equals one of their stage-result tuples.

### Method
Demonstrate the hazard once on the pre-change code with an ad-hoc script kept in the scratchpad and not committed: overlap two `augment()` calls the same way and print `last_outcome` and `last_stage_results` to show the mixing; the committed test targets the new API.

### Details
Use `pytest.mark.asyncio`; no sleeps.

## Compatibility considerations
N/A: tests only.

## Security considerations
N/A: no input, trust boundary, or credential is touched.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/test_pipeline_concurrency.py -v` passes.
- Run once per batch after the last code procedure: `uv run pytest tests/rag tests/mcp_servers/rag_pipeline -q`; `uv run ruff format --check` and `uv run ruff check` on the changed files; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`; `PYTHONPATH=scripts uv run lint-imports`; `uv run python tools/run_validation_gates.py`; diff-cover per `rules/toolchain.md` section 7.

## Completion criteria
- Both tests exist and pass; the pre-change hazard was demonstrated once with the ad-hoc script.

## Out of Scope
- Production files.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create the two overlap tests | Completed | 20261222-174300 | 20261222-174300 | ragrev002 implemented; batch validation passed |
| 2 | Demonstrate the hazard once on the pre-change code, then run the targeted tests and the validation sequence | Completed | 20261222-174300 | 20261222-174300 | ragrev002 implemented; batch validation passed |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-006` (overlap regression)
- **Source issue**: `issues/20261221-041236_ragrev002_pipeline-last-state-shared.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261222-153302_ragrev002_pipeline-last-state-shared.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-171905
- **Related target files**: `tests/rag/test_pipeline_concurrency.py`
