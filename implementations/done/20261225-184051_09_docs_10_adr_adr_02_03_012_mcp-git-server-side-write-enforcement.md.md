## Goal
- Delete the unread git audit serialization and verify ADR-012 INV-07/INV-10 against the written record.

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
`docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md`

### Procedure
Modify the INV-07, INV-10 verification row to the new test path.

### Method
Test addition, then deletion.

### Details
The row names tests that are replaced.

## Compatibility considerations
N/A: no external interface change

## Security considerations
The written audit record is unchanged; its verification becomes stricter.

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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-184138 | 20261225-184138 | Implemented and validated |
| 2 | Add or update tests per Validation plan | Completed | 20261225-184138 | 20261225-184138 | Implemented and validated |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-184138 | 20261225-184138 | Implemented and validated |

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
- **Source issue**: issues/20261225-165154_gitstate001_unify-git-state-serialization.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-184044_gitstate001_unify-git-state-serialization.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-184051
- **Related target files**: `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md`
