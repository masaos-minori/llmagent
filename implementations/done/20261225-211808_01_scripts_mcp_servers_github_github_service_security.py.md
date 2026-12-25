## Goal
- Modify `_assert_allowed_path` and `_assert_allowed_branch`; add `_assert_no_dot_segments` (new).

## Scope
**Release unit**: N/A: not part of a release unit
- Only `scripts/mcp_servers/github/github_service_security.py`.

## Assumptions
- Git forbids `.`/`..` components in tree paths and ref names.

## Design decisions
- Split on `/` and refuse a segment equal to `.` or `..`; percent forms are re-encoded by `quote`, so they cannot act as dot segments.

## Alternatives considered
N/A: small change

## Implementation
### Target file
`scripts/mcp_servers/github/github_service_security.py`
### Procedure
Add static `_assert_no_dot_segments(value, label)`; call it from `_assert_allowed_path` and `_assert_allowed_branch`.
### Method
Edit in place.
### Details
PyGithub leaves dot segments in URLs.

## Compatibility considerations
N/A: only the refusals the Plan states

## Security considerations
N/A: covered by the Plan's requirements

## Rollback considerations
N/A: revert the commit

## Validation plan
| Check | Command | Expected |
|---|---|---|
| Tests or gates | `uv run pytest tests/mcp_servers/github -q` | Pass |

## Completion criteria
- Traversal paths and branches raise `GitHubAuthorizationError` and call no API.

## Out of Scope
- `ref` query parameter, `get_commit`, cross-fork `head`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-212037 | 20261225-212037 | Implemented; tests/mcp_servers/cicd and github: 1050 passed |
| 2 | Add or update tests per Validation plan | Completed | 20261225-212037 | 20261225-212037 | Implemented; tests/mcp_servers/cicd and github: 1050 passed |
| 3 | Run the validation sequence | Completed | 20261225-212037 | 20261225-212037 | Implemented; tests/mcp_servers/cicd and github: 1050 passed |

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
- **Source issue**: issues/20261225-211650_ghpath001_refuse-dot-segments-in.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-211724_ghpath001_refuse-dot-segments-in.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-211808
- **Related target files**: `scripts/mcp_servers/github/github_service_security.py`
