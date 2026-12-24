## Goal
- Modify: remove the metrics known gap and name the counters.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`.

## Assumptions
- the metrics bullet (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`
### Procedure
- Modify: remove the metrics known gap and name the counters.
### Method
- Direct edit of the file.
### Details
- `REQ-003`: The route tables, the manifest, and the documents include the route.

## Compatibility considerations
N/A: see the Plan's Risks section.

## Security considerations
N/A: see the Plan's Risks section.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Targeted tests of the changed module, then the repository validation gates.

## Completion criteria
- ADR-006, ADR-013, and eventbus_07 describe the route; the known gap is removed.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261224-105933 | 20261224-105933 |  |
| 2 | Run the documentation checkers (`uv run python tools/run_validation_gates.py`) | Completed | 20261224-105933 | 20261224-105933 |  |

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
- **Source issue**: issues/20261224-095524_eventbus002_expose-eventbus-metrics.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-104537_eventbus002_expose-eventbus-metrics.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-105116
- **Related target files**: `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`
