## Goal
- Modify: describe the cap and remove `publish_rate`, including the capacity sentence on replay.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `docs/24_eventbus/eventbus_07_configuration-and-operations.md`.

## Assumptions
- `rg subscriber_count docs/24_eventbus` (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`docs/24_eventbus/eventbus_07_configuration-and-operations.md`
### Procedure
- Modify: describe the cap and remove `publish_rate`, including the capacity sentence on replay.
### Method
- Direct edit of the file.
### Details
- `REQ-003`: The documents and ADR-006 state both facts.

## Compatibility considerations
N/A: see the Plan's Risks section.

## Security considerations
N/A: see the Plan's Risks section.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Targeted tests of the changed module, then the repository validation gates.

## Completion criteria
- eventbus_07 and ADR-006 describe the rejection and no longer mention a known gap for these keys.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261224-105603 | 20261224-105603 |  |
| 2 | Run the documentation checkers (`uv run python tools/run_validation_gates.py`) | Completed | 20261224-105603 | 20261224-105603 |  |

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
- **Source issue**: issues/20261224-095523_eventbus001_decide-capacity-keys.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-104530_eventbus001_decide-capacity-keys.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-105107
- **Related target files**: `docs/24_eventbus/eventbus_07_configuration-and-operations.md`
