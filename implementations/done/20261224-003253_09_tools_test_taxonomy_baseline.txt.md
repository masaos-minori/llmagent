## Goal
- Modify: remove the line for `tests/agent/services/test_routing_drift.py`.

## Scope
**Release unit**: change
- One target file: `tools/test_taxonomy_baseline.txt`.

## Assumptions
- `rg test_routing_drift tools` (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`tools/test_taxonomy_baseline.txt`
### Procedure
- Modify: remove the line for `tests/agent/services/test_routing_drift.py`.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: The `routing_drift` stage and `check_routing_safety_tiers` are removed and startup results are unchanged.

## Compatibility considerations
N/A: see the Plan's Risks section.

## Security considerations
N/A: see the Plan's Risks section.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Targeted tests of the changed module, then the repository validation gates.

## Completion criteria
- `rg -n 'check_routing_safety_tiers|"routing_drift"' scripts tests` finds nothing and the startup tests pass.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261224-011055 | 20261224-011055 |  |
| 2 | Run the documentation checkers (`uv run python tools/run_validation_gates.py`) | Completed | 20261224-011055 | 20261224-011055 |  |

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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/done/20261223-234330_agentboot002_remove-inert-routing-drift.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-000722_agentboot002_remove-inert-routing-drift.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-003253
- **Related target files**: `tools/test_taxonomy_baseline.txt`
