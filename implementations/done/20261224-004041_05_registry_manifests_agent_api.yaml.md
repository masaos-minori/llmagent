## Goal
- Modify: regenerate to include the new public function.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `registry/manifests/agent_api.yaml`.

## Assumptions
- task_ops entries (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`registry/manifests/agent_api.yaml`
### Procedure
- Modify: regenerate to include the new public function.
### Method
- Direct edit of the file.
### Details
- `REQ-002`: `StateStore._scalar_count` is gone and `get_execute_attempt_count` delegates to `task_ops`.

## Compatibility considerations
N/A: see the Plan's Risks section.

## Security considerations
N/A: see the Plan's Risks section.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Targeted tests of the changed module, then the repository validation gates.

## Completion criteria
- The attempt-count tests pass with unchanged results.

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
- **Requirement ID**: `REQ-002`
- **Source issue**: issues/done/20261223-235212_workflow003_remove-unused-workflow-exports.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-002417_workflow003_remove-unused-workflow-exports.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-004041
- **Related target files**: `registry/manifests/agent_api.yaml`
