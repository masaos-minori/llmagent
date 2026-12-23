## Goal
The one-function factory module no longer exists (REQ-001).

## Scope
**Release unit**: factory-move
- In scope: `scripts/mcp_servers/cicd/cicd_service_init.py`.
- Out of scope: Other modules of the cicd package.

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
`scripts/mcp_servers/cicd/cicd_service_init.py`

### Procedure
Delete the module.

### Method
Delete the file.

### Details
Delete the file once rows 1 and 2 are in place; `rg -n cicd_service_init scripts tests tools` must print nothing afterwards (the dated ADR-019 inventory under `docs/` is excluded by design).

## Compatibility considerations
The only production importer was `cicd_server.py` (row 2).

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `rg -n cicd_service_init scripts tests tools` prints nothing.
- `uv run pytest tests/mcp_servers/cicd -q -p no:randomly -n logical`: pass.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-1`: no reference remains.

## Out of Scope
- Other modules of the cicd package.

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
- **Requirement ID**: REQ-001
- **Source issue**: issues/20261223-004355_srvref010_merge-cicd-service-init.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-025255_srvref010_merge-cicd-service-init.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-161638
- **Related target files**: `scripts/mcp_servers/cicd/cicd_service_init.py`
