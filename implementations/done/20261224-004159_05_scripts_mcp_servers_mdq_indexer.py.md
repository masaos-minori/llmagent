## Goal
- Modify: define `delete_file_from_index` here and fix the dependency line of the docstring.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `scripts/mcp_servers/mdq/indexer.py`, with its companion tests.

## Assumptions
- import of index_delete (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`scripts/mcp_servers/mdq/indexer.py`
### Procedure
- Modify: define `delete_file_from_index` here and fix the dependency line of the docstring.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: `github_tools.py`, `shell_tools.py`, `index_delete.py`, and `cicd_credential.py` are merged into their importers and deleted with unchanged behavior.

### Companion test files
- `tests/mcp_servers/mdq/test_index_delete.py`
  - Procedure: Modify: import `delete_file_from_index` from `indexer` and fix the docstring.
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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/done/20261223-235344_mcpboot004_merge-single-importer-modules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-002449_mcpboot004_merge-single-importer-modules.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-004159
- **Related target files**: `scripts/mcp_servers/mdq/indexer.py`, `tests/mcp_servers/mdq/test_index_delete.py`
