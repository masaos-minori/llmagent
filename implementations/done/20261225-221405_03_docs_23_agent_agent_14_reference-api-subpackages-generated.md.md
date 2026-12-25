## Goal
Modify by regeneration.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- None beyond the Plan.

## Design decisions
- See the Plan Design section.

## Alternatives considered
N/A: small change.

## Implementation
### Target file
`docs/23_agent/agent_14_reference-api-subpackages-generated.md`
### Procedure
Modify by regeneration.
### Method
`uv run python tools/generate_reference_table.py --type agent_subpackages`
### Details
REQ-001: regenerate the reference table.

## Compatibility considerations
N/A: behavior is unchanged.

## Security considerations
N/A: no control is removed or weakened.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/generate_reference_table.py --type agent_subpackages --check`

## Completion criteria
- REQ-001 holds and the validation passes.

## Out of Scope
- The `progress` line of `/jobs status`, the `/jobs` commands.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change | Completed | 20261225-222515 | 20261225-222515 | implemented and validated |
| 2 | Run the validation | Completed | 20261225-222515 | 20261225-222515 | implemented and validated |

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
- **Source issue**: issues/20261225-210328_jobsurf001_remove-unused-job-surface.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-221316_jobsurf001_remove-unused-job-surface.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-221405
- **Related target files**: `docs/23_agent/agent_14_reference-api-subpackages-generated.md`
