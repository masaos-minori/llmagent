## Goal
Delete `_open_repo`.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- None beyond the Plan.

## Design decisions
- Pure deletion.

## Alternatives considered
N/A: small change.

## Implementation
### Target file
`scripts/mcp_servers/git/git_service.py`
### Procedure
Delete `_open_repo`.
### Method
Direct edit.
### Details
REQ-001: Delete `_open_repo`, the two properties and `PipelineStage.failed`; drop the inert mocks and keep every other assertion.

### Companion test files
- `tests/mcp_servers/git/test_git_service_dispatch.py`
  - Procedure: Follow the change of the target; keep every assertion.
  - Validation: `uv run pytest tests/mcp_servers/git/test_git_service_dispatch.py -q`
- `tests/mcp_servers/git/test_git_security_compliance.py`
  - Procedure: Follow the change of the target; keep every assertion.
  - Validation: `uv run pytest tests/mcp_servers/git/test_git_security_compliance.py -q`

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
- What the pipeline records or checks.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change | Completed | 20261225-224207 | 20261225-224207 |  |
| 2 | Run the validation | Completed | 20261225-224207 | 20261225-224207 |  |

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
- **Source issue**: issues/20261225-210915_gitdead001_remove-test-only-gitservice.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-223852_gitdead001_remove-test-only-gitservice.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-223957
- **Related target files**: `scripts/mcp_servers/git/git_service.py`, `tests/mcp_servers/git/test_git_service_dispatch.py`, `tests/mcp_servers/git/test_git_security_compliance.py`
