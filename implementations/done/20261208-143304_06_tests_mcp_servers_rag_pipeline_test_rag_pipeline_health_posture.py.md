## Goal

Extend the posture tests from the bind-only gate to the lifespan gate and assert the new dependency values leak no path, host or token (`REQ-001`, `REQ-007`).

## Scope
**Release unit**: readiness semantics with its tests

Existing classes `TestBindGate` and the no-secrets assertions of `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_posture.py`. No production code.

## Assumptions

- Dependency (done): the runtime-contracts Plan (ragrem001) landed the frozen `RagPipelineConfig` DTO, so `_cfg` in the server is immutable and carries `use_mqe`, `use_rerank`, `use_refiner`, `rag_db_path`, `sqlite_vec_so`, `llm_url`, `embed_url`; the posture view already derives from `_cfg.non_secret_view()`.
- Plan correction 2026-12-08: the required-table set is derived from the public RAG DDL builder (the only constant, `scripts/db/recovery.py` `_REQUIRED_TABLE_BY_DOMAIN`, is private and lists only `documents`); test rows no longer list themselves in Related Tests so the companions resolve.
- Overlap judgment (sequencing, via the Plans' `Depends on` bullets): the pipeline-outcomes and contract-drift Plans (ragrem004, ragrem010) also target this module or its tests and wait for this Plan.
- `_posture_with` already uses `dataclasses.replace` and `monkeypatch.context` (changed by the runtime-contracts Plan); new cases reuse it.
- The test-client start of a failed posture raises `SystemExit` at context entry (companion lifespan tests cover the direct lifespan call).

## Design decisions

- Add a `TestLifespanGate` (new) class using `_posture_with` and `TestClient(rag_pipeline_server.app)` as a context manager.
- Extend the no-secrets test to the new `/health` dependency values by forcing each probe failure through stubs.

## Alternatives considered

N/A: the Plan's Design section records the alternatives (D1 to D5).

## Implementation
### Target file
`tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_posture.py`

### Procedure
- Add `test_failed_posture_refuses_a_test_client_start` (new): with a failed posture (`sqlite_vec_so="/nonexistent/vec0.so"`) entering the `TestClient` context raises `SystemExit` with code 1.
- Add `test_validated_posture_starts_through_the_lifespan` (new) (the happy path with the service `start` patched).
- Extend `test_block_carries_no_path_url_or_token` with the new dependency values: each stubbed failure state is a fixed string and contains none of the configured path, extension path, host or token.

### Method
- Patch `RagPipelineMCPService.start` / `stop` and the probe functions so no real database or network is used.

### Details
- Keep the existing bind-gate tests unchanged.

## Compatibility considerations

Test-only.

## Security considerations

N/A: stubs only.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- Run `uv run ruff format`, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` and `uv run bandit` on the changed Python files, then `uv run python tools/run_validation_gates.py` after `git add -N` of new files.
- `uv run pytest tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_posture.py`.

## Completion criteria

- The lifespan-gate and no-secrets cases pass.

## Out of Scope

- Production changes.
- Endpoint tests (server procedure companion).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-150726 | 20261208-150726 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261208-150726 | 20261208-150726 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261208-150726 | 20261208-150726 |  |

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
- **Requirement ID**: `REQ-001`, `REQ-007` (lifespan gate, no secrets in the new probe outputs)
- **Source issue**: issues/20261125-093147_ragrem002_rag-startup-posture-readiness.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261206-195143_ragrem002_rag-startup-posture-readiness.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-143304
- **Related target files**: `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_posture.py`
