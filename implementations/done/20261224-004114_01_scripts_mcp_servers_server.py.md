## Goal
- Modify: remove the `ConfigMissingError` catch and both warning branches, and raise for an empty `server_key` after the own-config-file check.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `scripts/mcp_servers/server.py`, with its companion tests.

## Assumptions
- events dedup_bootstrap_missing_config, audit_client_bootstrap_missing_server_key (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`scripts/mcp_servers/server.py`
### Procedure
- Modify: remove the `ConfigMissingError` catch and both warning branches, and raise for an empty `server_key` after the own-config-file check.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: A missing own config file stops `run_http` with `ConfigMissingError` before the store opens.
- `REQ-002`: An empty `server_key` stops `run_http` with `ConfigIsolationError`.

### Companion test files
- `tests/mcp_servers/test_mcp_server_base.py`
  - Procedure: Modify: give the fixture servers a `server_key` and a patched or written own config with a `[dedup]` table.
  - Validation: the file's tests pass, or the file is gone when deleted.
- `tests/mcp_servers/test_config_isolation_fail_closed.py`
  - Procedure: Modify: turn the missing-file warning test into a fail-closed test, add an empty-key test, and give the probe server a key.
  - Validation: the file's tests pass, or the file is gone when deleted.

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
- A test with an empty key sees `ConfigIsolationError` and uvicorn is not reached.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261224-021721 | 20261224-021721 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261224-021721 | 20261224-021721 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261224-021721 | 20261224-021721 |  |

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
- **Requirement ID**: `REQ-001`, `REQ-002`
- **Source issue**: issues/done/20261223-235345_mcpboot005_require-server-config-sections.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-002430_mcpboot005_require-server-config-sections.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-004114
- **Related target files**: `scripts/mcp_servers/server.py`, `tests/mcp_servers/test_mcp_server_base.py`, `tests/mcp_servers/test_config_isolation_fail_closed.py`
