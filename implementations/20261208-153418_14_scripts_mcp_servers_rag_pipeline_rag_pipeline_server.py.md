## Goal

Return `is_error=true` for tool failures from the structured outcome instead of raising to the transport (`REQ-005`).

## Scope
**Release unit**: service-boundary outcome-derived response

`_dispatch_rag_tool` and the call path of `/v1/call_tool`. Its companion tests are the endpoint tests.

## Assumptions

- Dependency (done): the runtime-contracts Plan (ragrem001) landed the frozen `RagPipelineConfig`; the service boundary reads that one object. The startup-posture Plan (ragrem002) already added the lifespan gate and probes to the same server and service modules.
- Plan correction 2026-12-08: test rows no longer list themselves in Related Tests, so only three tests are companions (refiner counters of the augment procedure, service tests and endpoint tests of their code procedures); every other test file is its own procedure.
- Sequencing: the rerank-context-trust Plan (ragrem005) waits for this Plan; the contract-drift Plan (ragrem010) also waits and targets some of the same server and service files.
- Vocabulary decided by the Plan (D1 to D6) and used by every procedure of this Plan: `PipelineOutcome` StrEnum `success`, `empty`, `degraded`, `failure`; canonical stage statuses `success`, `degraded`, `skipped`, `disabled`, `failure` (the retired `fallback` status becomes `degraded`, or `disabled` for a configured disablement); `PipelineStageName.REFINER = "refiner"` replaces the literal `"Refiner"`; `StageResult` stays a `TypedDict` with `stage_name`, `status`, `elapsed_seconds`, `fallback_reason`; the shared `ctx._fallback_reason` slot is removed and each stage keeps its own reason; the per-run outcome is derived once in `pipeline.py` and exposed as `RagPipeline.last_outcome`.

## Design decisions

- `_dispatch_rag_tool` catches `RagPipelineServiceError` and returns a `DispatchResult` with `is_error` true and a safe message (no path or host); other exceptions keep their current behavior.
- The existing 503 exception handler stays for non-tool paths.

## Alternatives considered

N/A: the Plan's Design section records the alternatives (D1 to D6).

## Implementation
### Target file
`scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`

### Procedure
- Read `DispatchResult` in `scripts/mcp_servers/dispatch.py` for its fields first (reference only).

### Method
- A zero-hit search stays a 200 non-error text.

### Details
- `docs/22_mcp/mcp_02_01_endpoints-and-transport.md` already documents the tool-level `is_error` contract and is not edited.

### Companion test files
- `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py`
  - Procedure: Add: a failure outcome returns `is_error` true (HTTP 200 body) with a safe message; a zero-hit search returns the documented text non-error; a degraded run returns the context non-error.
  - Validation: `uv run pytest tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py`.

## Compatibility considerations

Observable status strings change from `fallback` to `degraded` or `disabled` and the Refiner stage name to `refiner`; every consumer is a target row of this Plan.

## Security considerations

N/A: no new input handling.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- Run `uv run ruff format`, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` and `uv run bandit` on the changed Python files, then `uv run python tools/run_validation_gates.py` after `git add -N` of new files.
- `uv run pytest tests/mcp_servers/rag_pipeline tests/mcp_servers/test_dispatch*.py`.

## Completion criteria

- The change is applied as described and the end-of-unit run passes.

## Out of Scope

- Rerank validation and context boundaries (ragrem005).
- Public tool names and input schemas; the documented empty-result text.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | |
| 2 | Add or update tests per Validation plan | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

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
- **Requirement ID**: `REQ-005`
- **Source issue**: issues/20261125-093149_ragrem004_rag-pipeline-outcomes.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261206-201136_ragrem004_rag-pipeline-outcomes.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-153418
- **Related target files**: `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`, `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py`
