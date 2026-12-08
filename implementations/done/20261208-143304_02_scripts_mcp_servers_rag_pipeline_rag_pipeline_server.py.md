## Goal

Run the posture gate at the start of the lifespan on every launch path and drive `/health` from the active process configuration with the new probes (`REQ-001`, `REQ-002`, `REQ-006`, `REQ-007`).

## Scope
**Release unit**: readiness semantics with its tests

`_lifespan`, `_check_health_deps` and the gate function's docstring. The endpoint test is the companion; the lifespan and health-posture tests are their own procedures.

## Assumptions

- Dependency (done): the runtime-contracts Plan (ragrem001) landed the frozen `RagPipelineConfig` DTO, so `_cfg` in the server is immutable and carries `use_mqe`, `use_rerank`, `use_refiner`, `rag_db_path`, `sqlite_vec_so`, `llm_url`, `embed_url`; the posture view already derives from `_cfg.non_secret_view()`.
- Plan correction 2026-12-08: the required-table set is derived from the public RAG DDL builder (the only constant, `scripts/db/recovery.py` `_REQUIRED_TABLE_BY_DOMAIN`, is private and lists only `documents`); test rows no longer list themselves in Related Tests so the companions resolve.
- Overlap judgment (sequencing, via the Plans' `Depends on` bullets): the pipeline-outcomes and contract-drift Plans (ragrem004, ragrem010) also target this module or its tests and wait for this Plan.
- Verified: the gate `_enforce_posture_gate()` runs only under `if __name__ == "__main__"`; `_check_health_deps()` reloads the TOML with `ConfigLoader` on every request and probes only the embedding URL.
- `make_health_response` and the fingerprint-bearing `security` block are unchanged (D3, D5); readiness stays derived from dependencies plus `validated`.
- Under TestClient a `SystemExit` raised in the lifespan propagates at context entry; the owning ASGI server treats a startup failure as fatal. UNK-02 (operator confirmation of the exit code under the deployed server) stays `Needs confirmation`, non-blocking.
- Dispatch cannot be reached before the lifespan startup completes (`scripts/mcp_servers/server.py` reference), so no dispatch-layer gate is added.

## Design decisions

- `_lifespan` calls `_enforce_posture_gate()` first, then `svc.start(_cfg)`; the `__main__` block keeps calling the same function before `run_http()`.
- `_check_health_deps()` builds `deps` from `_cfg` only: `embed_url` (`not configured` / `unreachable`), `rag_db` (state from `probe_rag_db`), the sqlite-vec load state, and `llm_url` only when `_cfg.use_mqe`, `_cfg.use_rerank` or `_cfg.use_refiner`; every value is a fixed string with no path or host.
- The blanket `except Exception` that reported `config: check failed` stays around the probe calls so a probe fault never breaks `/health`.

## Alternatives considered

N/A: the Plan's Design section records the alternatives (D1 to D5).

## Implementation
### Target file
`scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`

### Procedure
- Add the gate call at the top of `_lifespan` before `await svc.start(_cfg)`.
- Rewrite `_check_health_deps()` to read `_cfg` and call the new probes; remove the `ConfigLoader` import.
- Update the `_enforce_posture_gate` docstring: it runs at lifespan start and in the direct start path.

### Method
- Keep `_embed_reachable` and its import of `probe_embed_reachable` so the existing patch targets keep working.
- Run the three probes with `asyncio.gather` only when each applies, so liveness never waits on them.

### Details
- The module is omitted from the coverage configuration; changed lines are covered by the companion tests and diff-cover.
- `rg -n '_check_health_deps|ConfigLoader' tests` lists the tests to rework.

### Companion test files
- `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py`
  - Procedure: Rework the per-request reload tests to patch `server._cfg` with `dataclasses.replace`; replace `test_config_load_failure_reports_degraded` with a probe-fault test; add: editing the TOML after startup does not change the probed endpoints, each probe failure state degrades readiness, the LLM probe runs only when a stage that needs it is enabled, and the dependency values contain no path or host.
  - Validation: `uv run pytest tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py tests/mcp_servers/test_health_response.py`.

## Compatibility considerations

A failed posture now refuses ASGI and test-client starts; `/health` readiness gains database, extension and LLM dependencies, so a deployment with an unusable store reports not ready.

## Security considerations

REQ-007: dependency values and log lines carry states only.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- Run `uv run ruff format`, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` and `uv run bandit` on the changed Python files, then `uv run python tools/run_validation_gates.py` after `git add -N` of new files.
- `uv run pytest tests/mcp_servers`.

## Completion criteria

- The gate runs at lifespan start on all paths; readiness reads only `_cfg`; the end-of-unit run passes.

## Out of Scope

- `make_health_response`.
- Agent-side validation.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-150726 | 20261208-150726 | Step 3b design adjustment: the lifespan converts the gate's SystemExit into RuntimeError('security posture failed') because TestClient reports a SystemExit in a lifespan as a cancelled portal call; the direct path keeps SystemExit(1). Probe uses a plain read-only sqlite3 connection (SQLiteHelper logs the extension path on a load failure, which REQ-007 forbids). |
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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-006`, `REQ-007` (lifespan gate, active-config readiness)
- **Source issue**: issues/20261125-093147_ragrem002_rag-startup-posture-readiness.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261206-195143_ragrem002_rag-startup-posture-readiness.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-143304
- **Related target files**: `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`, `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py`
