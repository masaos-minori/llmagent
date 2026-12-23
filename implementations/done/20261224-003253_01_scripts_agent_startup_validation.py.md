## Goal
- Modify: delete `check_routing_safety_tiers`, the config-stage `routing_drift` block, and the drift wording in the module docstring.

## Scope
**Release unit**: change
- One target file: `scripts/agent/startup_validation.py`, with its companion tests.

## Assumptions
- `check_config` runs before `_discover_tools` (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`scripts/agent/startup_validation.py`
### Procedure
- Modify: delete `check_routing_safety_tiers`, the config-stage `routing_drift` block, and the drift wording in the module docstring.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: The `routing_drift` stage and `check_routing_safety_tiers` are removed and startup results are unchanged.

### Companion test files
- `tests/agent/test_startup_validation.py`
  - Procedure: Modify: remove the drift-stage tests and `check_routing_safety_tiers` mocks.
  - Validation: the file's tests pass, or the file is gone when deleted.
- `tests/agent/shared/test_startup_validation_pipeline.py`
  - Procedure: Modify: remove the drift patch strings, the two `check_routing_safety_tiers` tests with their import, and the safety-tier stage-failure case.
  - Validation: the file's tests pass, or the file is gone when deleted.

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
| 2 | Add or update tests per Validation plan | Completed | 20261224-011055 | 20261224-011055 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261224-011055 | 20261224-011055 |  |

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
- **Related target files**: `scripts/agent/startup_validation.py`, `tests/agent/test_startup_validation.py`, `tests/agent/shared/test_startup_validation_pipeline.py`
