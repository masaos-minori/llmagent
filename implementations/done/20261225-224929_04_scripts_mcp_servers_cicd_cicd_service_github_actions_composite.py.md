## Goal
Delete `_split_repo`.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- None beyond the Plan.

## Design decisions
- `_parse_repo` stays as the service entry point so its tests are unchanged.

## Alternatives considered
N/A: small change.

## Implementation
### Target file
`scripts/mcp_servers/cicd/cicd_service_github_actions_composite.py`
### Procedure
Delete `_split_repo`.
### Method
Direct edit.
### Details
REQ-001: One `split_repo_slug` function in `cicd_models.py`, used by `_parse_repo` and `canonical_repo_key`; delete both `_split_repo` methods.

### Companion test files
- `tests/mcp_servers/cicd/test_service_github_actions_composite.py`
  - Procedure: Follow the change of the target; keep every assertion.
  - Validation: `uv run pytest tests/mcp_servers/cicd/test_service_github_actions_composite.py -q`

## Compatibility considerations
N/A: behavior is unchanged.

## Security considerations
N/A: no control is removed or weakened.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/cicd -q`

## Completion criteria
- REQ-001 holds and the validation passes.

## Out of Scope
- Other backend delegation.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change | Completed | 20261225-225020 | 20261225-225020 |  |
| 2 | Run the validation | Completed | 20261225-225020 | 20261225-225020 |  |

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
- **Source issue**: issues/20261225-210916_repocicd001_remove-the-ci-cd.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-223856_repocicd001_remove-the-ci-cd.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-224929
- **Related target files**: `scripts/mcp_servers/cicd/cicd_service_github_actions_composite.py`, `tests/mcp_servers/cicd/test_service_github_actions_composite.py`
