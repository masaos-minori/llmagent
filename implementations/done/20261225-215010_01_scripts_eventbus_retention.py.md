## Goal
Modify `run_retention_cycle` and the two SQL constants.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- None beyond the Plan.

## Design decisions
- See the Plan Design section.

## Alternatives considered
N/A: small single-module change.

## Implementation
### Target file
`scripts/eventbus/retention.py`
### Procedure
Add _BLOCKER_PREDICATE; build both queries from it. Read state inside the `try`; write failures through a new _record_cycle_failure that does not update the floor.
### Method
Direct edit.
### Details
REQ-001, REQ-002: The state read is outside the `try`; the predicate is duplicated.

### Companion test files
- `tests/eventbus/test_eventbus_retention.py`
  - Procedure: add or update cases for REQ-001, REQ-002.
  - Validation: `uv run pytest tests/eventbus/test_eventbus_retention.py -q`

## Compatibility considerations
N/A: small single-module change.

## Security considerations
N/A: no control is removed or weakened.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/eventbus -q`

## Completion criteria
- REQ-001, REQ-002 holds and the validation passes.

## Out of Scope
- Other files.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change | Completed | 20261225-215151 | 20261225-215151 | implemented and validated |
| 2 | Run the validation | Completed | 20261225-215151 | 20261225-215151 | implemented and validated |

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
- **Requirement ID**: REQ-001, REQ-002
- **Source issue**: issues/20261225-211413_retloop001_keep-retention-task-alive.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-215003_retloop001_keep-retention-task-alive.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-215010
- **Related target files**: `scripts/eventbus/retention.py`, `tests/eventbus/test_eventbus_retention.py`
