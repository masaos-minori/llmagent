## Goal
The baseline has no row for the removed module (REQ-003).

## Scope
**Release unit**: factory-move
- In scope: `tools/check_docstrings_baseline.txt`.
- Out of scope: Other baseline rows.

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
`tools/check_docstrings_baseline.txt`

### Procedure
Remove the row `mcp_servers/cicd/cicd_service_init.py	missing separator`.

### Method
Edit the file.

### Details
Remove exactly that line; other rows stay.

## Compatibility considerations
Tool data file only.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docstrings.py`: no new violation.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-3`: the docstring checker passes and no stale row remains.

## Out of Scope
- Other baseline rows.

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
- **Requirement ID**: REQ-003
- **Source issue**: issues/20261223-004355_srvref010_merge-cicd-service-init.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-025255_srvref010_merge-cicd-service-init.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-161638
- **Related target files**: `tools/check_docstrings_baseline.txt`
