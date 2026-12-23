## Goal
- Modify: define `TOOL_LIST` here.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `scripts/mcp_servers/shell/shell_server.py`, with its companion tests.

## Assumptions
- import of shell_tools.TOOL_LIST (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`scripts/mcp_servers/shell/shell_server.py`
### Procedure
- Modify: define `TOOL_LIST` here.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: `github_tools.py`, `shell_tools.py`, `index_delete.py`, and `cicd_credential.py` are merged into their importers and deleted with unchanged behavior.
- `REQ-002`: The contract-drift check, the static `inputSchema` scan, and every test still cover the moved definitions.

### Companion test files
- `tests/mcp_servers/shell/test_shell_tool_schema.py`
  - Procedure: Modify: read `TOOL_LIST` from `shell_server`.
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
- The four files do not exist, `uv run lint-imports` keeps all contracts, and the module size check passes.
- The `inputSchema` scan includes `shell_server.py` and the contract-drift check passes.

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
- **Source issue**: issues/done/20261223-235344_mcpboot004_merge-single-importer-modules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-002449_mcpboot004_merge-single-importer-modules.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-004159
- **Related target files**: `scripts/mcp_servers/shell/shell_server.py`, `tests/mcp_servers/shell/test_shell_tool_schema.py`
