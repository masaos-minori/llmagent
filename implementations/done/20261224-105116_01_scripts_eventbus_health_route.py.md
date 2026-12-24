## Goal
- Modify: add the `GET /metrics` route.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `scripts/eventbus/health_route.py`, with its companion tests.

## Assumptions
- `rg '/metrics' scripts/eventbus` finds nothing (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`scripts/eventbus/health_route.py`
### Procedure
- Modify: add the `GET /metrics` route.
### Method
- Direct edit of the file.
### Details
- `REQ-002`: `GET /metrics` returns the registry to the Monitoring role only.

### Companion test files
- `tests/eventbus/test_eventbus_auth.py`
  - Procedure: Modify: add the 401, 403, and 200 cases.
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
- `/metrics` returns 401 without a token, 403 for other roles, and 200 with the counter names for Monitoring.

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
- **Requirement ID**: `REQ-002`
- **Source issue**: issues/20261224-095524_eventbus002_expose-eventbus-metrics.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-104537_eventbus002_expose-eventbus-metrics.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-105116
- **Related target files**: `scripts/eventbus/health_route.py`, `tests/eventbus/test_eventbus_auth.py`
