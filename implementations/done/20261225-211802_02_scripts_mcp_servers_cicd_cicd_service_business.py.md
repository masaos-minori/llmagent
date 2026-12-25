## Goal
- Modify `handle_get_workflow_runs` to validate `workflow`.

## Scope
**Release unit**: N/A: not part of a release unit
- Only `scripts/mcp_servers/cicd/cicd_service_business.py`.

## Assumptions
- Workflow file names are never `.` or `..`.

## Design decisions
- The handler calls `_canonical_or_denied` for validation only and passes the original string, so URLs for valid names are unchanged.

## Alternatives considered
N/A: small change

## Implementation
### Target file
`scripts/mcp_servers/cicd/cicd_service_business.py`
### Procedure
In `handle_get_workflow_runs`, call `_canonical_or_denied(req.workflow, canonical_workflow_id)` after the repo check; pass `req.workflow` on unchanged.
### Method
Edit in place.
### Details
It passes the raw value.

## Compatibility considerations
N/A: only the refusals the Plan states

## Security considerations
N/A: covered by the Plan's requirements

## Rollback considerations
N/A: revert the commit

## Validation plan
| Check | Command | Expected |
|---|---|---|
| Tests or gates | `uv run pytest tests/mcp_servers/cicd -q` | Pass |

## Completion criteria
- `/`, `\`, `%`, `*`, `.`, `..` in `workflow` raise the authorization denial and send no request.

## Out of Scope
- Repository allowlist rules; gating reads by `workflow_allowlist`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-212010 | 20261225-212010 | Implemented; tests/mcp_servers/cicd and github: 1050 passed |
| 2 | Add or update tests per Validation plan | Completed | 20261225-212010 | 20261225-212010 | Implemented; tests/mcp_servers/cicd and github: 1050 passed |
| 3 | Run the validation sequence | Completed | 20261225-212010 | 20261225-212010 | Implemented; tests/mcp_servers/cicd and github: 1050 passed |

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
- **Requirement ID**: REQ-002
- **Source issue**: issues/20261225-210818_cicdpath001_canonicalize-workflow-in-get.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-211559_cicdpath001_canonicalize-workflow-in-get.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-211802
- **Related target files**: `scripts/mcp_servers/cicd/cicd_service_business.py`
