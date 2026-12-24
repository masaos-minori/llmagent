## Goal
- Modify: map `SubscriberLimitReachedError` (new) to 503.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `scripts/eventbus/subscribe_route.py`, with its companion tests.

## Assumptions
- `broker.subscribe` call in `subscribe` (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`scripts/eventbus/subscribe_route.py`
### Procedure
- Modify: map `SubscriberLimitReachedError` (new) to 503.
### Method
- Direct edit of the file.
### Details
- `REQ-002`: `/subscribe` rejects a new subscriber with 503 at capacity and writes no offset.

### Companion test files
- `tests/eventbus/test_eventbus_subscribe.py`
  - Procedure: Modify: add at-capacity and duplicate cases.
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
- With the capacity reached, a new consumer gets 503 and a duplicate consumer gets 409; offsets are unchanged.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261224-105603 | 20261224-105603 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261224-105603 | 20261224-105603 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261224-105603 | 20261224-105603 |  |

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
- **Source issue**: issues/20261224-095523_eventbus001_decide-capacity-keys.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-104530_eventbus001_decide-capacity-keys.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-105107
- **Related target files**: `scripts/eventbus/subscribe_route.py`, `tests/eventbus/test_eventbus_subscribe.py`
