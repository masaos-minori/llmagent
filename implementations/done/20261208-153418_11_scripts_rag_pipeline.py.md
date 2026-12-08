## Goal

Derive the per-run outcome once from the structured stage results and keep a DB-open failure a structured failure (`REQ-001`, `REQ-005`).

## Scope
**Release unit**: canonical stage-status vocabulary with its pinned-test remapping

`RagPipeline.run`, `augment` and a new `last_outcome` attribute.

## Assumptions

- Dependency (done): the runtime-contracts Plan (ragrem001) landed the frozen `RagPipelineConfig`; the service boundary reads that one object. The startup-posture Plan (ragrem002) already added the lifespan gate and probes to the same server and service modules.
- Plan correction 2026-12-08: test rows no longer list themselves in Related Tests, so only three tests are companions (refiner counters of the augment procedure, service tests and endpoint tests of their code procedures); every other test file is its own procedure.
- Sequencing: the rerank-context-trust Plan (ragrem005) waits for this Plan; the contract-drift Plan (ragrem010) also waits and targets some of the same server and service files.
- Vocabulary decided by the Plan (D1 to D6) and used by every procedure of this Plan: `PipelineOutcome` StrEnum `success`, `empty`, `degraded`, `failure`; canonical stage statuses `success`, `degraded`, `skipped`, `disabled`, `failure` (the retired `fallback` status becomes `degraded`, or `disabled` for a configured disablement); `PipelineStageName.REFINER = "refiner"` replaces the literal `"Refiner"`; `StageResult` stays a `TypedDict` with `stage_name`, `status`, `elapsed_seconds`, `fallback_reason`; the shared `ctx._fallback_reason` slot is removed and each stage keeps its own reason; the per-run outcome is derived once in `pipeline.py` and exposed as `RagPipeline.last_outcome`.
- Needs confirmation (non-blocking): a run with zero hits where one leg failed and another succeeded is classified `empty` per the Plan text; the diagnostics still show the failed leg.

## Design decisions

- `derive_outcome(stage_results, diagnostics, has_results)` (new, module level) returns `PipelineOutcome`: `failure` when any stage failed or every attempted retrieval leg failed; else `empty` when there are no results and at least one leg succeeded; else `degraded` when a non-disabled stage is `degraded` and results are usable; else `success`.
- `RagPipeline.last_outcome` (new) is set by `augment` and `run` (`failure` before raising `RagPipelineError` for a DB-open failure).
- The refiner result joins the same collection; `augment` still returns `""` for an empty result, and presentation text is not decided here.

## Alternatives considered

N/A: the Plan's Design section records the alternatives (D1 to D6).

## Implementation
### Target file
`scripts/rag/pipeline.py`

### Procedure
- Add the function and the attribute; keep `augment`'s signature.

### Method
- `get_diagnostics` also exposes `outcome` (additive key) only if the diagnostics procedure adds it; otherwise it is read through `last_outcome`.

### Details
- Zero hits with a failed leg and a succeeded leg is `empty` (literal Plan rule); recorded in Assumptions.

## Compatibility considerations

Observable status strings change from `fallback` to `degraded` or `disabled` and the Refiner stage name to `refiner`; every consumer is a target row of this Plan.

## Security considerations

N/A: no new input handling.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- Run `uv run ruff format`, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` and `uv run bandit` on the changed Python files, then `uv run python tools/run_validation_gates.py` after `git add -N` of new files.
- `uv run pytest tests/rag tests/mcp_servers/rag_pipeline` at the end of the release unit.

## Completion criteria

- The change is applied as described and the end-of-unit run passes.

## Out of Scope

- Rerank validation and context boundaries (ragrem005).
- Public tool names and input schemas; the documented empty-result text.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261209-081816 | 20261209-081816 | Verified: pipeline.py had neither derive_outcome nor last_outcome. Done: derive_outcome() (failure, empty, degraded, success in that order), last_outcome property, the refiner records merged into the tuple, has_results reads the nested search results, and a DB-open failure records failure before raising RagPipelineError. |
| 2 | Add or update tests per Validation plan | Completed | 20261209-081816 | 20261209-081816 | Verified by test_pipeline_outcomes.py (9 passed, including the all-legs-failed condition evaluated on its own) and test_rag_pipeline.py (52 passed). |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261209-081914 | 20261209-081914 | Tests: test_pipeline_outcomes.py (9 passed), test_rag_pipeline.py (52 passed). Validation sequence: ruff format --check and ruff check pass on the changed files; mypy clean for this scope (the only reported errors are the pre-existing scripts/mcp_servers/shell/shell_service.py ones from batch 20261207-161213); bandit -ll clean on the changed files; lint-imports 10 contracts kept; run_validation_gates.py checkers pass for this scope; full suite 18382 passed, 4 skipped, 11 failed - every failure belongs to the shell batch (20261207-161213) except the pre-existing tests/mcp_servers/cicd/test_mcp_server_health_status.py case, which is unrelated to this batch. diff-cover: every changed line of this batch is 100% covered; the suite gate reports 81% only because of the shell batch's uncovered changed lines. |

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
- **Requirement ID**: `REQ-001`, `REQ-005`
- **Source issue**: issues/20261125-093149_ragrem004_rag-pipeline-outcomes.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261206-201136_ragrem004_rag-pipeline-outcomes.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-153418
- **Related target files**: `scripts/rag/pipeline.py`
