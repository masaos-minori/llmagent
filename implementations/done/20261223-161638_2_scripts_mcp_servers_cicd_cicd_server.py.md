## Goal
`build_service` is defined in the server module with the same signature, construction and result (REQ-001, REQ-002, REQ-004).

## Scope
**Release unit**: factory-move
- In scope: `scripts/mcp_servers/cicd/cicd_server.py`.
- Out of scope: Factory behavior, credential module, tool schemas.

## Assumptions
- Merge approval for the ADR-019 candidate is taken under the owner's standing instruction (option A of the Plan Design); it is not an individually given approval.
- The dated ADR-019 inventory row stays as a record; no other document cites the module.
- The `_propagate_server_loggers` fixture in `tests/mcp_servers/conftest.py` already restores propagation for `mcp_servers.cicd.cicd_server`, so `caplog` captures the server logger.

## Design decisions
- Move the function unchanged except for the logger it writes to, then delete the source module.

## Alternatives considered
Option B (keep the factory module) was rejected in the Plan Design: it keeps a seam only tests use.

## Implementation
### Target file
`scripts/mcp_servers/cicd/cicd_server.py`

### Procedure
Define `build_service` above `_lifespan`, import `CiBackend`, and drop the import of the factory module.

### Method
Edit the file.

### Details
- Delete `from mcp_servers.cicd.cicd_service_init import build_service`; add `from mcp_servers.cicd.cicd_service_defs import CiBackend, _GITHUB_API_BASE, build_auth_headers` merged into the existing `cicd_service_defs` import line.
- Add `def build_service(cfg: CicdConfig, http: httpx.AsyncClient) -> CiCdService:` (new body of the factory, unchanged): `github_token = resolve_effective_credential(cfg)`; if empty, `logger.warning("cicd-mcp: GITHUB_TOKEN is not set; API rate limit will be 60 req/hr")` through the server `logger`; the function-local import of `GitHubActionsCompositeBackend` stays; `backend: CiBackend = GitHubActionsCompositeBackend(github_token=github_token, max_log_size_kb=cfg.max_log_size_kb, http=http)`; `return CiCdService(cfg=cfg, backend=backend)`. Docstring: the client is injected by the caller, the lifespan owns it.
- Update the comment near `_http_client` only if it names the removed module.

## Compatibility considerations
Same signature and returned object; the warning text is identical.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/cicd -q -p no:randomly -n logical`: pass.
- `uv run lint-imports`: contracts kept.
- `uv run python tools/check_module_size.py`: ok.
- `uv run mypy scripts/mcp_servers/cicd/cicd_server.py`: no issue.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-1`, `AC-2`, `AC-4`: one definition, same message through the server logger, size and import contracts kept.

## Out of Scope
- Factory behavior, credential module, tool schemas.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-161942 | 20261223-161942 | Implemented; tests pass |
| 2 | Run the targeted tests and the checkers per Validation plan | Completed | 20261223-161942 | 20261223-161942 | Implemented; tests pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-161942 | 20261223-161942 | Implemented; tests pass |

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
- **Requirement ID**: REQ-001, REQ-002, REQ-004
- **Source issue**: issues/20261223-004355_srvref010_merge-cicd-service-init.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-025255_srvref010_merge-cicd-service-init.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-161638
- **Related target files**: `scripts/mcp_servers/cicd/cicd_server.py`
