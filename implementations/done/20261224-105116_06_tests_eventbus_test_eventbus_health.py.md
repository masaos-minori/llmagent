## Goal
- Modify: add counter increment cases.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `tests/eventbus/test_eventbus_health.py`.

## Assumptions
- existing health tests (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`tests/eventbus/test_eventbus_health.py`
### Procedure
- Modify: add counter increment cases.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: Publish, ACK, NACK, and DLQ promotion are counted after a successful write.

## Compatibility considerations
N/A: see the Plan's Risks section.

## Security considerations
N/A: see the Plan's Risks section.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Targeted tests of the changed module, then the repository validation gates.

## Completion criteria
- Each operation raises its counter by one; a duplicate or rejected request does not.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261224-105933 | 20261224-105933 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261224-105933 | 20261224-105933 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261224-105933 | 20261224-105933 |  |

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
- **Source issue**: issues/20261224-095524_eventbus002_expose-eventbus-metrics.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-104537_eventbus002_expose-eventbus-metrics.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-105116
- **Related target files**: `tests/eventbus/test_eventbus_health.py`
