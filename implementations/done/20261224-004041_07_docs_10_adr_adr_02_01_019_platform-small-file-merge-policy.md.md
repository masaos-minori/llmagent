## Goal
- Modify: add a dated note that `deploy/start_agent.sh` and `deploy/setup_services.sh` also launch `agent.workflow.validate`.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`.

## Assumptions
- rg 'agent.workflow.validate' deploy (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`
### Procedure
- Modify: add a dated note that `deploy/start_agent.sh` and `deploy/setup_services.sh` also launch `agent.workflow.validate`.
### Method
- Direct edit of the file.
### Details
- `REQ-003`: The `reconciliation_required` comment and the ADR-019 validate entry match the code.

## Compatibility considerations
N/A: see the Plan's Risks section.

## Security considerations
N/A: see the Plan's Risks section.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Targeted tests of the changed module, then the repository validation gates.

## Completion criteria
- The comment names `retire_replay_directives` and ADR-019 names all three deploy scripts.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261224-015124 | 20261224-015124 |  |
| 2 | Run the documentation checkers (`uv run python tools/run_validation_gates.py`) | Completed | 20261224-015124 | 20261224-015124 |  |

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
- **Requirement ID**: `REQ-003`
- **Source issue**: issues/done/20261223-235212_workflow003_remove-unused-workflow-exports.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-002417_workflow003_remove-unused-workflow-exports.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-004041
- **Related target files**: `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`
