## Goal

Apply the same replay-floor contract to `/subscribe` start-position resolution: reject a below-floor position with HTTP 410 `replay_position_expired` (new) before any delivery or offset write (REQ-003; AC-3).

## Scope
**Release unit**: retention-core

- Adds the floor gate to `scripts/eventbus/subscribe_route.py` (Plan row 7).

## Assumptions

- `/subscribe` resolves three possible start positions (`subscribe_route.py:86-112`): query `since_seq`, stored resume position, and the `Last-Event-ID` header, in that precedence; the existing out-of-range check only compares `last_event_id > max_seq` (`:104-107`).
- The floor value and error string come from the same source and contract as document 06.

## Design decisions

- Check every resolved start position against the floor at the single point where precedence is resolved (after `:112`, before the delivery loop and before any `consumer_offsets` write), so all three paths share one gate.
- Rejection must precede any offset write: AC-3 requires `consumer_offsets` unchanged after each rejection.

## Alternatives considered

- Checking only the `Last-Event-ID` path (mirroring the existing `max_seq` check location): rejected — the stored resume position can also fall below the floor after a purge, and it is the path a live subscriber actually hits (Plan Risk).

## Implementation
### Target file
`scripts/eventbus/subscribe_route.py`

### Procedure

- In the start-position resolution block (`subscribe_route.py:86-112`), after the resolved position is known and before delivery/offset writes, read the floor and return the same 410 JSON body as document 06 (`error="replay_position_expired"`, plus `requested_seq` (new) and `earliest_available_seq`) when the position is below it.

### Method

- Same floor reader as document 06 (`retention.get_earliest_available_seq`) so both routes read one persisted value; module size stays under the 24576 B gate (11273 B before the change).
- The read is a direct `get_earliest_available_seq(db)` call in the start-position block, not a new `run_with_db_lock` acquisition: the adjacent `get_resume_position(db, consumer_id)` read in the same block already reads the shared connection this way, and a locked floor read here would run before the SSE generator, changing which `run_with_db_lock` call a cancellation lands on — the invariant `tests/eventbus/test_eventbus_subscribe_transition.py::TestSubscribeCancelledBeforeReplay` locks in.

### Details

- Existing `max_seq` behavior is untouched: a position above `max_seq` keeps its current semantics; the new check only covers below-floor positions.

## Compatibility considerations

- Default floor 0 means no existing subscribe test can trip the gate; `test_eventbus_replay_subscribe.py`, `test_eventbus_subscribe.py`, and `test_eventbus_offsets.py` stay green (Plan Validation plan row).

## Security considerations

- N/A: no new surface; the 410 body discloses only sequence numbers.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `uv run pytest tests/eventbus/test_eventbus_replay_floor.py tests/eventbus/test_eventbus_replay_subscribe.py tests/eventbus/test_eventbus_subscribe.py tests/eventbus/test_eventbus_offsets.py -q` (document 10).

## Completion criteria

- AC-3: each of the three start-position paths returns 410 with `error="replay_position_expired"` below the floor, and `consumer_offsets` is unchanged after each rejection.

## Out of Scope

- The replay-side contract (document 06) and the floor writer (document 04).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261129-103411 | 20261129-103411 | Implemented and validated 2026-11-29: targeted eventbus pytest plus ruff/mypy/bandit/module-size/lint-imports and manifest parity checks. |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261129-103411 | 20261129-103411 | Implemented and validated 2026-11-29: targeted eventbus pytest plus ruff/mypy/bandit/module-size/lint-imports and manifest parity checks. |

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
- **Requirement ID**: `REQ-003` (state-aware replay semantics on `/subscribe`)
- **Source issue**: issues/20261125-103310_adrr004_eventbus-retention-replay.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-182251_adrr004_eventbus-retention-replay.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-075743
- **Related target files**: `scripts/eventbus/subscribe_route.py`
