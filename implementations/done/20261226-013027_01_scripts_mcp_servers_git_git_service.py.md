# Implementation: scripts/mcp_servers/git/git_service.py

Source plan: `plans/20261226-013020_gitreject001_render-git-pipeline-rejections.md`

## Goal
`REQ-001`: raise `GitPolicyError` for a `Rejection`.

## Scope
**In:**
- Raise `GitPolicyError` for a `Rejection`.

**Out:**
- Which operations are protected; the Stage 5b string rejection.

**Release unit**: N/A: not part of a release unit

## Assumptions
1. The Plan's recommended owner decisions apply.

## Design decisions
- Owner decision (recommended option): the `_validate_repo` rejection carries the same `Rejection` object, so it is fixed the same way.

## Alternatives considered
N/A: small row.

## Implementation

### Target file
`scripts/mcp_servers/git/git_service.py`

### Procedure
1. Raise `GitPolicyError` for a `Rejection`.

### Method
Edit in place.

### Details
Follow the Requirement text.

### Companion test files
- `tests/mcp_servers/git/test_git_rejection_rendering.py` (new)
  - Procedure: add the failing tests first.
  - Validation: `uv run pytest tests/mcp_servers/git -q -n logical`.

## Compatibility considerations
N/A: small row.

## Security considerations
N/A: small row.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Check | Command | Expected |
|---|---|---|
| Change | `uv run pytest tests/mcp_servers/git -q -n logical` | pass |

## Completion criteria
- The Plan's Acceptance Criteria for `REQ-001` hold.

## Out of Scope
- Which operations are protected; the Stage 5b string rejection.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Make the change | Completed |  |  |  |
| 2 | Add or update tests | Completed |  |  |  |
| 3 | Validate | Completed |  |  |  |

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
- **Source issue**: issues/20261226-010724_gitreject001_render-git-pipeline-rejections.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-013020_gitreject001_render-git-pipeline-rejections.md
- **Source implementation procedure**: N/A: this document is the procedure
- **Generated at**: 20261226-013027
- **Related target files**: `scripts/mcp_servers/git/git_service.py`, `tests/mcp_servers/git/test_git_rejection_rendering.py`
