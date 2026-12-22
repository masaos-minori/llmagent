## Goal
Make `AugmentRefiner` hold no cross-request state: `run_refiner` returns its stage record with the refine result, and the shared list, its property, and `reset_request_state` are removed (REQ-002), adapting the tests that pinned them (REQ-006).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: `scripts/rag/augment.py` and its two companion test files. Not in scope: `RefineResult`, `refine_reranked_chunks`, the pipeline (next procedure).

## Assumptions
- Design chosen in the Plan (Step 2): a per-request result object, not a lock. The `last_*` fields stay as a documented latest-run snapshot because about 130 test references read them; the service stops reading them.
- Procedures of this Plan are implemented in `seq` order within one batch; between the refiner procedure and the pipeline procedure the package does not import cleanly (the pipeline still expects the old refiner return), so run the validators and tests only after the last code procedure of the batch.
- This Plan depends on the min-score Plan, which has landed: the fetch result is already built from `ctx.min_score_applied` in `scripts/rag/stage_lifecycle.py`.
- Verified in Plan Step 2: one `_last_stage_results` list per refiner, replaced by `reset_request_state()` at the top of every `augment()` and appended to inside `run_refiner`, so overlapping requests overwrite or inherit each other's record. `run_refiner` has one production caller (`RagPipeline.augment`).
- The tests call `run_refiner` three times in `test_augment_refiner.py` and read `last_stage_results == []` in two files; `test_stage_records_held_by_first_request_are_not_mutated` pins the shared-list identity semantics.

## Design decisions
- `RefinerRun` (new): `@dataclasses.dataclass(frozen=True)` holding `refined: RefineResult` and `stage_result: StageResult`.
- `run_refiner` keeps its signature and `ValueError` when no LLM is injected, but returns `RefinerRun` (new); the stage record is built locally with the same fields as today.
- Remove `_last_stage_results`, the `last_stage_results` property and `reset_request_state`; nothing remains to reset.

## Alternatives considered
N/A: the route was chosen in the Plan.

## Implementation
### Target file
`scripts/rag/augment.py`

### Procedure
1. Define `RefinerRun` (new) near the top of the module.
2. Remove the state attribute, the property and `reset_request_state` from `AugmentRefiner`.
3. In `run_refiner`, build the `StageResult` into a local and return `RefinerRun(refined=refined, stage_result=stage_result)`.
4. Update the class and method docstrings (no per-request state; the record is returned).

### Method
The record keeps `stage_name=RefinerStageName.REFINER.value`, `status` success when `refined.text` is not None else degraded, `elapsed_seconds`, and `fallback_reason=refined.reason`; the INFO log on fallback stays.

### Details
Remove the now-unused imports if any (the list type); keep `StageResult` and `RefinerStageName`.

### Companion test files
- `tests/rag/test_augment_refiner.py`
  - Procedure: remove `test_last_stage_results_returns_empty_when_no_diagnostics`; in the three tests that call `run_refiner` (the canonical-block, boundary-marker, and audit-trail tests) read `result.refined.text` and `result.refined.reason` instead of `result.text` and `result.reason`; add one assertion in the canonical-block test that `result.stage_result` has status `success` and no fallback reason.
  - Validation: `uv run pytest tests/rag/test_augment_refiner.py -v` passes.
- `tests/rag/test_pipeline_refiner_fallback_counters.py`
  - Procedure: replace `test_stage_records_held_by_first_request_are_not_mutated` with `test_refiner_records_of_two_requests_are_independent` (new): run two `augment()` calls on one pipeline with different refine results and assert each request's refiner record (from the pipeline snapshot after each call) is its own and the first held record equals its copy after the second request; no reference to a refiner-owned list remains. Leave the other tests unchanged.
  - Validation: `uv run pytest tests/rag/test_pipeline_refiner_fallback_counters.py -v` passes (after the pipeline procedure of this Plan is also implemented).
## Compatibility considerations
- `AugmentRefiner.last_stage_results` and `reset_request_state` are removed (a deliberate breaking change inside the package); the only production caller is updated in the next procedure, and `rg` over `scripts`, `tests`, and `tools` found no other user (Plan Step 3 scan).
- `run_refiner` now returns `RefinerRun` (new) instead of `RefineResult`.

## Security considerations
N/A: no input, trust boundary, or credential is touched.

## Rollback considerations
N/A: revert the commit (the code and test procedures of this Plan form one change and are reverted together).

## Validation plan
- Run once per batch after the last code procedure: `uv run pytest tests/rag tests/mcp_servers/rag_pipeline -q`; `uv run ruff format --check` and `uv run ruff check` on the changed files; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`; `PYTHONPATH=scripts uv run lint-imports`; `uv run python tools/run_validation_gates.py`; diff-cover per `rules/toolchain.md` section 7.

## Completion criteria
- `AugmentRefiner` has no per-request state, no `last_stage_results`, no `reset_request_state`; `run_refiner` returns `RefinerRun` (new).
- The two companion test files are adapted and the independence test exists; they pass once the pipeline procedure is implemented.

## Out of Scope
- `scripts/rag/pipeline.py` and the service (separate procedures of this Plan).
- `tests/rag/test_augment_integration.py` (its own procedure).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261222-172445 | 20261222-174300 | ragrev002 implemented; batch validation passed |
| 2 | Adapt the two companion test files | Completed | 20261222-172445 | 20261222-174300 | ragrev002 implemented; batch validation passed |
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
- **Requirement ID**: `REQ-002` (stateless refiner), `REQ-006` (adapt the pinning tests)
- **Source issue**: `issues/20261221-041236_ragrev002_pipeline-last-state-shared.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261222-153302_ragrev002_pipeline-last-state-shared.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-171905
- **Related target files**: `scripts/rag/augment.py`, `tests/rag/test_augment_refiner.py`, `tests/rag/test_pipeline_refiner_fallback_counters.py`
