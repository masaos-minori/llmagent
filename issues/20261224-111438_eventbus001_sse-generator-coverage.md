# The SSE generator behind the eventbus subscribe stream has no test that exercises it

## Priority
High

## Summary
Pin the replay-then-live behavior of `scripts/eventbus/subscribe_route.py::_sse_gen`, the generator
the subscribe endpoint returns as a `StreamingResponse`.

## Background
`scripts/eventbus/subscribe_route.py` defines `async def _sse_gen()` at line 155 and returns it at
line 286 as `StreamingResponse(_sse_gen(), media_type="text/event-stream")`. Inside, it replays
events from SQLite in bounded batches using `request.app.state.config`'s
`replay_batch_size`, tracks `last_replayed` so the live phase discards anything at or below the
highest replayed `seq`, and then streams live broker events from the subscription opened earlier in
the handler.

## Problem
`rg -c '_sse_gen' tests/` reports no file, and the existing subscribe tests stop at the HTTP layer
or deliberately avoid the stream: `tests/eventbus/test_eventbus_subscribe.py::test_subscribe_duplicate_consumer_id_returns_409`
states it asserts through the broker "not via HTTP — that would open its own infinite SSE stream",
and its replay-through-`/subscribe` helper comments that the "SSE stream may close before events
are delivered due to idle timeout". So the sequence the generator owns — batch boundaries, the
replayed/live hand-off, and the discard rule that prevents a duplicate delivery — has no pin. A
regression that replays a batch twice, or that starts the live phase below the last replayed `seq`,
would deliver duplicate or skipped events to a live consumer and no test would fail.

## Reason for Change
Duplicate or skipped event delivery is the failure mode the replay design exists to prevent, and the
only code implementing it is untested.

## Implementation Intent
Exercise the generator directly rather than through a long-lived HTTP stream: build the generator (or
the route with a bounded, client-driven read) and assert the emitted `id:` sequence across a
multi-batch replay and the live phase. `tests/eventbus/test_eventbus_subscribe.py` already contains
a helper that reads ids until the stream idles, and `tests/eventbus/test_eventbus_sse_poll_interval.py`
already drives the stream at a configured poll interval, so the missing part is the assertion set,
not new scaffolding.

## Target Files or Areas
- `scripts/eventbus/subscribe_route.py` (read only)
- `tests/eventbus/test_eventbus_subscribe.py`, `tests/eventbus/test_eventbus_sse_poll_interval.py`,
  `tests/eventbus/test_eventbus_replay_subscribe.py`, `tests/eventbus/conftest.py` (fixture capacity)

## Required Changes
- Add a pin for the multi-batch replay boundary: with `replay_batch_size` below the stored event
  count, the emitted ids are contiguous, ordered, and contain no duplicate.
- Add a pin for the replay-to-live hand-off: an event published after the replay phase is delivered
  exactly once, and an event whose `seq` is at or below `last_replayed` is not re-emitted.
- Keep each pin bounded by a timeout or an explicit stop so no test waits on an idle stream.

## Constraints
- No test may depend on real wall-clock idle timeouts longer than the configured value; the existing
  suite already documents that the stream can close early.
- Pins must not weaken the existing 409, restricted-topic, and offset-precedence pins.
- The generator reads `request.app.state.config` and asserts it is not `None`; a pin that builds the
  generator must supply the same typed configuration the production route installs.

## Acceptance Criteria
- `rg -c '_sse_gen' tests/` reports a non-zero count, or the pins are shown to exercise the generator
  through the route with a named helper.
- The replay-boundary pin and the hand-off pin each fail under a local mutation that re-emits an
  already-replayed `seq` (verified locally, not committed).
- `uv run pytest tests/eventbus -q` passes, and the full filtered run passes with no new flaky
  classification against the known-failure baseline.

## Testing Expectations
- Unit pins in `tests/eventbus/`, run serially first (`uv run pytest tests/eventbus/test_eventbus_subscribe.py
  -q`) and then under `-n logical` to confirm the new pins are not order-sensitive.
- Flaky screen: run the new pins 3 times in isolation and once inside the full suite.
- Full: the `rules/toolchain.md` section 6 filtered run.

## Documentation Impact
Record in the eventbus test module docstrings what the stream pins cover and how they stop the
stream, so the next contributor does not reopen the "infinite stream" problem. No `docs/*.md` change
is required unless the pins reveal behavior the eventbus documentation describes differently.

## Out of Scope
- Changing the replay batching policy, the idle-timeout value, or the live-subscription protocol.
- Adding a cross-process integration test with a real consumer.
- Reworking the existing 409 and offset-precedence pins.

## Dependencies
None. Note that `plans/20261224-100523_adrrev005_eventbus-zero-participants.md` changes ADR-006
retention wording, not this route.

## Unresolved Questions
- Should the pins call `_sse_gen` directly (it is a closure inside the handler and would need to be
  extracted), or drive the route and read the stream with a bounded reader? Extraction is a
  production refactor and may be declined.

## AI Implementation Instruction
Bound every stream read. Prefer a pin that reads a fixed number of frames over one that waits for
the stream to end. Do not add sleeps to make the live phase observable; drive the broker
deterministically through the existing fixtures.

## Traceability
- **Workflow phase**: test-audit
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-111438
- **Related target files**: `scripts/eventbus/subscribe_route.py`, `tests/eventbus/test_eventbus_subscribe.py`, `tests/eventbus/test_eventbus_sse_poll_interval.py`, `tests/eventbus/test_eventbus_replay_subscribe.py`, `tests/eventbus/conftest.py`
