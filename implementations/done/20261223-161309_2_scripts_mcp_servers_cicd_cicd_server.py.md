## Goal
The client is closed on every exit path of the lifespan, including a failed startup (REQ-001, REQ-002).

## Scope
**Release unit**: lifespan-fix
- In scope: `scripts/mcp_servers/cicd/cicd_server.py`.
- Out of scope: Probe policy and the service factory.

## Assumptions
- `async with` on `httpx.AsyncClient` closes the client through the same close as `aclose()`.
- The failing-start tests reuse the `lifespan_state` fixture to restore the module globals.

## Design decisions
- Bind the client's ownership to its construction with `async with`, so the build and the probe run inside the block that closes it.

## Alternatives considered
N/A: widening the existing `try` was rejected in the Plan Design because it leaves ownership separated from construction.

## Implementation
### Target file
`scripts/mcp_servers/cicd/cicd_server.py`

### Procedure
Put the build, the probe and the `yield` inside an `async with` block that owns the client, and remove the explicit `aclose` `try` block.

### Method
Edit the file.

### Details
In `_lifespan` replace the assignment and the later `try/finally` with
`async with httpx.AsyncClient(timeout=30.0) as http_client:` then `_http_client = http_client`, `_service = build_service(_cfg, http_client)`, `_probe_outcome = await run_read_permission_probe(_cfg, http_client, resolve_effective_credential(_cfg))`, `yield`. The `global` statement, the globals' names, and the docstring wording stay; an exception from the build or the probe propagates unchanged after the client is closed.

### Companion test files
- `tests/mcp_servers/cicd/test_cicd_lifecycle.py`
  - Procedure: In `TestLifespanOwnership` add two tests using `lifespan_state`: (1) `build_service` replaced by a function raising `RuntimeError`; (2) `run_read_permission_probe` replaced by an async stub raising `RuntimeError` (not `httpx.HTTPError`). Each enters `cicd_server._lifespan(cicd_server.app)` with `asyncio.run`, expects the `RuntimeError`, and asserts `cicd_server._http_client.is_closed`. Run them before the source change to confirm they fail.
  - Validation: `uv run pytest tests/mcp_servers/cicd/test_cicd_lifecycle.py -q -p no:randomly`: pass; both new tests fail on the unchanged source.

## Compatibility considerations
Global names and normal startup and shutdown are unchanged.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/cicd -q -p no:randomly -n logical`: pass.
- `uv run mypy scripts/mcp_servers/cicd/cicd_server.py`: no issue.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-1`, `AC-2`: failure paths close the client; normal startup and shutdown behave as before.

## Out of Scope
- Probe policy and the service factory.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-161411 | 20261223-161411 | Implemented; tests pass |
| 2 | Run the targeted tests and the checkers per Validation plan | Completed | 20261223-161411 | 20261223-161411 | Implemented; tests pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-161411 | 20261223-161411 | Implemented; tests pass |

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
- **Requirement ID**: REQ-001, REQ-002
- **Source issue**: issues/20261223-004352_srvref007_cicd-lifespan-client-cleanup.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-024733_srvref007_cicd-lifespan-client-cleanup.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-161309
- **Related target files**: `scripts/mcp_servers/cicd/cicd_server.py`, `tests/mcp_servers/cicd/test_cicd_lifecycle.py`
