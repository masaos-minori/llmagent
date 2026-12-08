## Goal

Prove that the lifespan refuses a failed posture before the service starts and starts normally with a validated posture (`REQ-001`).

## Scope
**Release unit**: readiness semantics with its tests

New cases in `tests/mcp_servers/rag_pipeline/test_rag_pipeline_lifespan.py`; no production code.

## Assumptions

- Dependency (done): the runtime-contracts Plan landed the frozen DTO; the gate function `_enforce_posture_gate()` is called by the lifespan (server procedure of this Plan).
- Plan correction 2026-12-08: this test file became its own procedure because `append_plan_work_items.py` allows at most one companion per document; the endpoint test stays the server procedure's companion.
- `SystemExit` raised in the lifespan propagates at TestClient context entry; the direct call enters the async context manager of `_lifespan`.

## Design decisions

- Reuse `_cfg()` and the patch style of `TestFailedStart`; use `_posture_with`-like replacement of `server_module._security_posture` through `monkeypatch`.

## Alternatives considered

N/A: test-only addition.

## Implementation
### Target file
`tests/mcp_servers/rag_pipeline/test_rag_pipeline_lifespan.py`

### Procedure
- Add `TestLifespanGate` (new): with a failed posture, `async with server_module._lifespan(server_module.app)` raises `SystemExit` with code 1 and `RagPipelineMCPService.start` is not awaited.
- Add the happy path: with a validated posture the lifespan awaits `start` once and `stop` once on exit.

### Method
- Build a failed `SecurityPosture` by reusing the construction used in `test_rag_pipeline_health_posture.py` (`_posture_with` pattern) or by patching `_security_posture.validated`.

### Details
- Do not edit production code.

## Compatibility considerations

Test-only.

## Security considerations

N/A: stubs only.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- Run `uv run ruff format`, `uv run ruff check` and `uv run mypy` on the changed test file, then `uv run python tools/run_validation_gates.py`.
- `uv run pytest tests/mcp_servers/rag_pipeline/test_rag_pipeline_lifespan.py`.

## Completion criteria

- Both cases pass.

## Out of Scope

- Production changes.
- Endpoint and health-posture tests (other procedures).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-150726 | 20261208-150726 |  |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261208-150726 | 20261208-150726 |  |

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
- **Requirement ID**: `REQ-001` (startup-path tests for the lifespan gate)
- **Source issue**: issues/20261125-093147_ragrem002_rag-startup-posture-readiness.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/done/20261206-195143_ragrem002_rag-startup-posture-readiness.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-143304
- **Related target files**: `tests/mcp_servers/rag_pipeline/test_rag_pipeline_lifespan.py`
