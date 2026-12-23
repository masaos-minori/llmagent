## Goal
The lifecycle tests reach `build_service` through the server module and read its warning from the server logger (REQ-001, REQ-002).

## Scope
**Release unit**: factory-move
- In scope: `tests/mcp_servers/cicd/test_cicd_lifecycle.py`.
- Out of scope: Other tests of the module.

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
`tests/mcp_servers/cicd/test_cicd_lifecycle.py`

### Procedure
Import `build_service` from `mcp_servers.cicd.cicd_server`, capture the warning on the server logger, and correct the module docstring.

### Method
Edit the file.

### Details
- Replace `from mcp_servers.cicd.cicd_service_init import build_service` by `build_service` taken from `cicd_server` (the module is already imported, so use `cicd_server.build_service` or add it to an import from `mcp_servers.cicd.cicd_server`).
- In `test_missing_credential_keeps_the_rate_limit_warning` wrap the call in `caplog.at_level(logging.WARNING, logger="mcp_servers.cicd.cicd_server")` (add `import logging`) and keep the `60 req/hr` assertion.
- Module docstring: name `scripts/mcp_servers/cicd/cicd_server.py` instead of `cicd_service_init.py`.

## Compatibility considerations
Test only.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/cicd -q -p no:randomly -n logical`: pass.
- `uv run python tools/check_mock_patch_targets.py`: ok.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-1`, `AC-2`: no reference to the removed module and the warning is captured from the server logger.

## Out of Scope
- Other tests of the module.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-161942 | 20261223-161942 | Implemented; tests pass |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-161942 | 20261223-161942 | Implemented; tests pass |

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
- **Source issue**: issues/20261223-004355_srvref010_merge-cicd-service-init.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-025255_srvref010_merge-cicd-service-init.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-161638
- **Related target files**: `tests/mcp_servers/cicd/test_cicd_lifecycle.py`
