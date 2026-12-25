## Goal
Delete the moved functions and unused imports.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- None beyond the Plan.

## Design decisions
- Pure move: constants `_ACCEPTED_REMOTE_SCHEMES` and `_REMOTE_DEFAULT_PORTS` move with `remote_identity`.

## Alternatives considered
N/A: small change.

## Implementation
### Target file
`scripts/mcp_servers/git/format_output.py`
### Procedure
Delete the moved functions and unused imports.
### Method
Direct edit.
### Details
REQ-001: Pin authorization-before-subprocess and check order in tests, then move the functions unedited into `remote_write.py`; no re-export.

### Companion test files
- `tests/mcp_servers/git/test_format_output.py`
  - Procedure: Follow the change of the target; keep every assertion.
  - Validation: `uv run pytest tests/mcp_servers/git/test_format_output.py -q`
- `tests/mcp_servers/git/test_git_write_postconditions.py`
  - Procedure: Follow the change of the target; keep every assertion.
  - Validation: `uv run pytest tests/mcp_servers/git/test_git_write_postconditions.py -q`
- `tests/mcp_servers/git/test_git_security_compliance.py`
  - Procedure: Follow the change of the target; keep every assertion.
  - Validation: `uv run pytest tests/mcp_servers/git/test_git_security_compliance.py -q`
- `tests/mcp_servers/git/test_git_service_dispatch.py`
  - Procedure: Follow the change of the target; keep every assertion.
  - Validation: `uv run pytest tests/mcp_servers/git/test_git_service_dispatch.py -q`

## Compatibility considerations
N/A: behavior is unchanged.

## Security considerations
N/A: no control is removed or weakened.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/git -q`

## Completion criteria
- REQ-001 holds and the validation passes.

## Out of Scope
- Reconcile block merging, `format_checkout`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change | Completed | 20261225-224535 | 20261225-224535 |  |
| 2 | Run the validation | Completed | 20261225-224535 | 20261225-224535 |  |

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
- **Source issue**: issues/20261225-210915_gitwrite001_move-git-write-execution.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-223853_gitwrite001_move-git-write-execution.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-224257
- **Related target files**: `scripts/mcp_servers/git/format_output.py`, `tests/mcp_servers/git/test_format_output.py`, `tests/mcp_servers/git/test_git_write_postconditions.py`, `tests/mcp_servers/git/test_git_security_compliance.py`, `tests/mcp_servers/git/test_git_service_dispatch.py`
