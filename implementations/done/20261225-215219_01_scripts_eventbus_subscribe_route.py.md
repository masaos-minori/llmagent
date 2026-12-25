## Goal
Modify `_parse_last_event_id`, `_reject_stale_last_event_id`, `_live_events`.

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
`scripts/eventbus/subscribe_route.py`
### Procedure
Query `SELECT seq FROM sqlite_sequence WHERE name = 'events'`; return None for a negative header; wrap the `asyncio.wait` call in `try/finally` that cancels both tasks.
### Method
Direct edit.
### Details
REQ-001, REQ-002, REQ-003: 500 on an empty table; tasks leak on cancel.

### Companion test files
- `tests/eventbus/test_eventbus_replay_floor.py`
  - Procedure: add or update cases for REQ-001, REQ-002, REQ-003.
  - Validation: `uv run pytest tests/eventbus/test_eventbus_replay_floor.py -q`

## Compatibility considerations
N/A: small single-module change.

## Security considerations
N/A: no control is removed or weakened.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/eventbus -q`

## Completion criteria
- REQ-001, REQ-002, REQ-003 holds and the validation passes.

## Out of Scope
- Other files.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change | Completed | 20261225-215327 | 20261225-215327 | implemented and validated |
| 2 | Run the validation | Completed | 20261225-215327 | 20261225-215327 | implemented and validated |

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
- **Requirement ID**: REQ-001, REQ-002, REQ-003
- **Source issue**: issues/20261225-211413_ssesub001_fix-subscribe-reconnect-bound.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-215212_ssesub001_fix-subscribe-reconnect-bound.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-215219
- **Related target files**: `scripts/eventbus/subscribe_route.py`, `tests/eventbus/test_eventbus_replay_floor.py`
