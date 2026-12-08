## Goal

Show the documented empty-result text only for the `empty` outcome and convert domain exceptions to `RagPipelineServiceError` at the service boundary (`REQ-001`, `REQ-005`, `REQ-006`).

## Scope
**Release unit**: service-boundary outcome-derived response

`RagPipelineLike`, `run_pipeline`, `run_debug_pipeline`, `fmt_run_pipeline`. Its companion tests are the service tests.

## Assumptions

- Dependency (done): the runtime-contracts Plan (ragrem001) landed the frozen `RagPipelineConfig`; the service boundary reads that one object. The startup-posture Plan (ragrem002) already added the lifespan gate and probes to the same server and service modules.
- Plan correction 2026-12-08: test rows no longer list themselves in Related Tests, so only three tests are companions (refiner counters of the augment procedure, service tests and endpoint tests of their code procedures); every other test file is its own procedure.
- Sequencing: the rerank-context-trust Plan (ragrem005) waits for this Plan; the contract-drift Plan (ragrem010) also waits and targets some of the same server and service files.
- Vocabulary decided by the Plan (D1 to D6) and used by every procedure of this Plan: `PipelineOutcome` StrEnum `success`, `empty`, `degraded`, `failure`; canonical stage statuses `success`, `degraded`, `skipped`, `disabled`, `failure` (the retired `fallback` status becomes `degraded`, or `disabled` for a configured disablement); `PipelineStageName.REFINER = "refiner"` replaces the literal `"Refiner"`; `StageResult` stays a `TypedDict` with `stage_name`, `status`, `elapsed_seconds`, `fallback_reason`; the shared `ctx._fallback_reason` slot is removed and each stage keeps its own reason; the per-run outcome is derived once in `pipeline.py` and exposed as `RagPipeline.last_outcome`.

## Design decisions

- `RagPipelineLike` gains `last_outcome` (new member of the protocol).
- `run_pipeline` and `run_debug_pipeline` wrap `pipeline.augment` and convert `RagLayerError` (including `RagPipelineError`) into `RagPipelineServiceError` with the original as cause.
- `fmt_run_pipeline` returns the empty text only when `last_outcome` is `PipelineOutcome.EMPTY`; a `failure` outcome raises `RagPipelineServiceError`; `success` / `degraded` return the context.

## Alternatives considered

N/A: the Plan's Design section records the alternatives (D1 to D6).

## Implementation
### Target file
`scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py`

### Procedure
- Import the enum from `rag.enums` lazily or through the protocol to keep the layer contract (`mcp_servers` may import `rag` only at runtime as today).

### Method
- Presentation text stays in the formatter; the decision uses the outcome only.

### Details
- The existing argument checks from the runtime-contracts Plan stay unchanged.

### Companion test files
- `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py`
  - Procedure: Add formatter tests: `empty` outcome returns the documented text; `failure` raises `RagPipelineServiceError`; `degraded` returns the context; a `RagPipelineError` from `augment` is converted with its cause kept.
  - Validation: `uv run pytest tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py`.

## Compatibility considerations

Observable status strings change from `fallback` to `degraded` or `disabled` and the Refiner stage name to `refiner`; every consumer is a target row of this Plan.

## Security considerations

N/A: no new input handling.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- Run `uv run ruff format`, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` and `uv run bandit` on the changed Python files, then `uv run python tools/run_validation_gates.py` after `git add -N` of new files.
- `uv run pytest tests/mcp_servers/rag_pipeline tests/rag`.

## Completion criteria

- The change is applied as described and the end-of-unit run passes.

## Out of Scope

- Rerank validation and context boundaries (ragrem005).
- Public tool names and input schemas; the documented empty-result text.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261209-081816 | 20261209-081816 | Verified: RagPipelineLike lacked last_outcome; RagPipelineServiceError is a RuntimeError in rag_pipeline_models.py:28; the import-layer contract allows mcp_servers -> rag so the suggested lazy import is unnecessary. Done: last_outcome added to the protocol, _augment_or_convert() converts RagLayerError with the cause kept, and the formatter decides from the outcome (empty -> documented text, failure -> error, success/degraded -> context). |
| 2 | Add or update tests per Validation plan | Completed | 20261209-081816 | 20261209-081816 | Companion tests in test_rag_pipeline_mcp_service.py: new _pipeline() helper and success/degraded/empty/failure cases plus the cause-kept conversion; 47 passed. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261209-081914 | 20261209-081914 | Tests: test_rag_pipeline_mcp_service.py (47 passed). Validation sequence: ruff format --check and ruff check pass on the changed files; mypy clean for this scope (the only reported errors are the pre-existing scripts/mcp_servers/shell/shell_service.py ones from batch 20261207-161213); bandit -ll clean on the changed files; lint-imports 10 contracts kept; run_validation_gates.py checkers pass for this scope; full suite 18382 passed, 4 skipped, 11 failed - every failure belongs to the shell batch (20261207-161213) except the pre-existing tests/mcp_servers/cicd/test_mcp_server_health_status.py case, which is unrelated to this batch. diff-cover: every changed line of this batch is 100% covered; the suite gate reports 81% only because of the shell batch's uncovered changed lines. |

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
- **Requirement ID**: `REQ-001`, `REQ-005`, `REQ-006`
- **Source issue**: issues/20261125-093149_ragrem004_rag-pipeline-outcomes.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261206-201136_ragrem004_rag-pipeline-outcomes.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-153418
- **Related target files**: `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py`, `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py`
