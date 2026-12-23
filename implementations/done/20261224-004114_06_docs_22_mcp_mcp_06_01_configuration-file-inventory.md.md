## Goal
- Modify: state that a missing own config file refuses startup.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `docs/22_mcp/mcp_06_01_configuration-file-inventory.md`.

## Assumptions
- 'warns and continues' sentence (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`docs/22_mcp/mcp_06_01_configuration-file-inventory.md`
### Procedure
- Modify: state that a missing own config file refuses startup.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: A missing own config file stops `run_http` with `ConfigMissingError` before the store opens.

## Compatibility considerations
N/A: see the Plan's Risks section.

## Security considerations
N/A: see the Plan's Risks section.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Targeted tests of the changed module, then the repository validation gates.

## Completion criteria
- A test with a missing own config sees `ConfigMissingError` and uvicorn is not reached.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261224-021721 | 20261224-021721 |  |
| 2 | Run the documentation checkers (`uv run python tools/run_validation_gates.py`) | Completed | 20261224-021721 | 20261224-021721 |  |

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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/done/20261223-235345_mcpboot005_require-server-config-sections.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-002430_mcpboot005_require-server-config-sections.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-004114
- **Related target files**: `docs/22_mcp/mcp_06_01_configuration-file-inventory.md`
