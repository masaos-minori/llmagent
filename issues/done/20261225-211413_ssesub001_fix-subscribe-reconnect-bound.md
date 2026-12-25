# Fix the /subscribe Last-Event-ID bound and cancel the live-wait tasks

## Priority
Medium

## Summary
`/subscribe` with `Last-Event-ID` returns 500 when `events` is empty, and a cancelled stream leaves two pending tasks.

## Background
Retention can purge every acknowledged Event. A normal SSE reconnect then sends `Last-Event-ID` against an empty table.

## Problem
- `_reject_stale_last_event_id` reads `SELECT MAX(seq)`, which always returns a row; on an empty table the value is NULL and `int(None)` raises `TypeError` (reproduced).
- Returning 0 instead would be wrong too: a client at `floor - 1` would get 412 although the seq was issued.
- `_parse_last_event_id` accepts negative numbers, which become a negative start position.
- `_live_events` cancels its two tasks only after `asyncio.wait` returns. Reproduced: cancelling the stream leaves `Queue.get` and `Event.wait` tasks pending.

## Reason for Change
A consumer that reconnects after a purge gets a server error.

## Implementation Intent
Judge staleness against the highest issued seq, read from `sqlite_sequence` (verification: `MAX(seq)` combined with `floor - 1` is not enough, because the newest Event can be purged while an older blocked one stays), and clean the tasks up in a `finally`.

## Target Files or Areas
- `scripts/eventbus/subscribe_route.py`
- `tests/eventbus`

## Required Changes
- Handle the empty table in the stale check.
- Treat a negative `Last-Event-ID` like the other invalid values.
- Cancel both tasks in `finally`.

## Constraints
412 for a never-issued seq and 410 below the replay floor (ADR-006 INV-20) stay.

## Acceptance Criteria
- Empty store: `Last-Event-ID` equal to `floor - 1` subscribes; a larger never-issued value returns 412; none returns 500.
- Cancelling the generator leaves no pending task.

## Testing Expectations
Add cases to `tests/eventbus/test_eventbus_replay_floor.py` or `test_eventbus_subscribe_transition.py`, then `uv run pytest tests/eventbus`, ruff, mypy.

## Documentation Impact
Update the 412 sentence in `docs/24_eventbus/eventbus_03_dlq_operations.md` and `docs/24_eventbus/eventbus_11_replay_endpoint.md`.

## Out of Scope
- Resume-position precedence.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Reproduce the 500 in a test first.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-211413
- **Related target files**: `scripts/eventbus/subscribe_route.py`, `tests/eventbus`
