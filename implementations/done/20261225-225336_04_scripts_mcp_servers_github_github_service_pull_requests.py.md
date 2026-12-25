## Goal
Delete the passthrough `__init__`.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- None beyond the Plan.

## Design decisions
- `self._gh` stays `Any`, so no call site is retyped.

## Alternatives considered
N/A: small change.

## Implementation
### Target file
`scripts/mcp_servers/github/github_service_pull_requests.py`
### Procedure
Delete the passthrough `__init__`.
### Method
Direct edit.
### Details
REQ-001: Delete the five passthrough `__init__` methods; type the base `gh: Github`; import the `github_models_config` names once at the top.

## Compatibility considerations
N/A: behavior is unchanged.

## Security considerations
N/A: no control is removed or weakened.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/github -q`

## Completion criteria
- REQ-001 holds and the validation passes.

## Out of Scope
- Error mapping and search scoping.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change | Completed | 20261225-225400 | 20261225-225400 |  |
| 2 | Run the validation | Completed | 20261225-225400 | 20261225-225400 |  |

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
- **Source issue**: issues/20261225-210917_ghtype001_remove-passthrough-constructors-and.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-223858_ghtype001_remove-passthrough-constructors-and.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-225336
- **Related target files**: `scripts/mcp_servers/github/github_service_pull_requests.py`
