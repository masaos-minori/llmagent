## Goal
- Delete the never-instantiated GitSecurityGuards and state where the protected-branch rule really runs.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- None beyond the source Plan.

## Design decisions
- Behavior-preserving change; see the source Plan.

## Alternatives considered
N/A: small row

## Implementation
### Target file
`tests/mcp_servers/git/test_git_live_enforcement.py`

### Procedure
Create a running-path protected-branch enforcement test.

### Method
Deletion and rewording.

### Details
Existing live tests mock the snapshot and pipeline.

## Compatibility considerations
N/A: no external interface change

## Security considerations
No runtime control changes; enforcement is covered by the running-path test.

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/mcp_servers` passes.

## Completion criteria
- The change above is applied and validation passes.

## Out of Scope
- Anything outside the named code location.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-182308 | 20261225-182308 | Implemented and validated |
| 2 | Add or update tests per Validation plan | Completed | 20261225-182308 | 20261225-182308 | Implemented and validated |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-182308 | 20261225-182308 | Implemented and validated |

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
- **Requirement ID**: REQ-003
- **Source issue**: issues/20261225-165153_gitguard001_remove-unused-git-guards.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-181924_gitguard001_remove-unused-git-guards.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-181931
- **Related target files**: `tests/mcp_servers/git/test_git_live_enforcement.py`
