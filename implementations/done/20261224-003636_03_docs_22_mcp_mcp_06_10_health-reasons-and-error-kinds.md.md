## Goal
- Modify: replace the priority table and its consumer notes with the _display_reason rule (first readiness reason code, empty when the body is refused or has no code) and remove the priority-table test citation.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`.

## Assumptions
- services/mcp_status.py _display_reason (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`
### Procedure
- Modify: replace the priority table and its consumer notes with the _display_reason rule (first readiness reason code, empty when the body is refused or has no code) and remove the priority-table test citation.
### Method
- Direct edit of the file.
### Details
- `REQ-002`: The display-reason section and verification list describe _display_reason, and the manifest and reference match.

## Compatibility considerations
N/A: see the Plan's Risks section.

## Security considerations
N/A: see the Plan's Risks section.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Targeted tests of the changed module, then the repository validation gates.

## Completion criteria
- The section names _display_reason and uv run python tools/generate_reference_table.py --check passes.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261224-013258 | 20261224-013258 |  |
| 2 | Run the documentation checkers (`uv run python tools/run_validation_gates.py`) | Completed | 20261224-013258 | 20261224-013258 |  |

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
- **Requirement ID**: `REQ-002`
- **Source issue**: issues/done/20261223-234825_mcpcall002_remove-dead-health-reason.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-001657_mcpcall002_remove-dead-health-reason.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-003636
- **Related target files**: `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`
