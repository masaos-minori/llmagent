# The heartbeat and teardown branches of the eventbus subscribe stream are unpinned and one contradicts its own comment

## Priority
High

## Summary
Pin the branches of `scripts/eventbus/subscribe_route.py::_sse_gen` that no test reaches — the
heartbeat frames, the client-disconnect fallback, the overflow break, the `None` sentinel break, and
the `finally` unsubscribe — and record which contract `sse_idle_timeout` actually has.

## Background
`scripts/eventbus/subscribe_route.py` defines `async def _sse_gen()` at line 165 and returns it at
line 296 as `StreamingResponse(_sse_gen(), media_type="text/event-stream")`; `last_replayed =
after_seq` at line 169 seeds the replay boundary. At HEAD `1ccb5881b` the replay-then-live sequence
this issue was first filed about is already pinned. `tests/eventbus/test_eventbus_subscribe.py`
carries `test_multi_batch_replay_no_duplicates` (line 313),
`test_backlog_larger_than_batch_is_replayed_completely_once` (parametrized at lines 499-500),
`test_events_published_during_replay_are_delivered_exactly_once` (line 514), and
`test_zero_rows_replay_empty_stream` (line 562). `tests/eventbus/test_eventbus_subscribe_transition.py`
carries `test_event_published_during_replay_delivered_via_live_push` (line 41),
`test_no_duplicate_events_in_replay_range` (line 67), `test_replay_ceil_deduplication` (line 97),
`test_keyset_pagination_no_duplicate_at_boundary` (line 116),
`test_live_path_catches_events_after_replay` (line 155), and
`test_cancelled_before_replay_logs_start_seq` (line 198). Batch boundaries, the replay-to-live
hand-off, the duplicate-discard rule (`if event["seq"] <= last_replayed: continue` at line 274), and
the `asyncio.CancelledError` handler (lines 287-292) therefore already fail under a mutation. What is
left unpinned is the live phase's timing and teardown branches. `rg -c '_sse_gen' tests/` still
reports no file: every pin drives the route rather than the generator.

## Problem
Five branches of the generator have no test that reaches them, and the first one is a live behavior
question rather than a coverage gap.

- Heartbeat frames and the idle deadline. `yield ": heartbeat\n\n"` appears in the timeout branch at
  line 257 and in the active-delivery branch at line 284; `rg -n -F ': heartbeat' tests/` reports no
  match, so no test asserts that a heartbeat frame is ever emitted. `_last_activity_time =
  max(last_event_time, last_heartbeat_time)` (line 262) is never read: the break at line 263 tests
  `elapsed_since_event`, computed from `last_event_time` at line 253. The comment at lines 260-261 —
  "Heartbeat activity resets idle timeout / Use the later of last_event_time and last_heartbeat_time
  as the effective last activity time" — therefore describes behavior the code does not implement.
  Under the shipped configuration (`config/eventbus.toml:47` heartbeat 30.0 and `:49` idle 60.0;
  defaults `scripts/eventbus/config.py:120` and lines 121-122, fallback
  `scripts/eventbus/subscribe_route.py:37`) and the cross-field rule at `scripts/eventbus/config.py:228-232`,
  which requires idle greater than heartbeat, a quiet consumer always closes on the deadline while it
  keeps receiving keep-alive comments. The two documents describe different contracts:
  `docs/24_eventbus/eventbus_03_dlq_operations.md:67` says the comments keep idle connections "alive
  through proxies and load balancers", while
  `docs/24_eventbus/eventbus_07_configuration-and-operations.md:60` says `sse_idle_timeout` "closes a
  `/subscribe` connection that receives no events within the period". The code implements the second
  and its comment states the first. No gate sees the dead assignment: `pyproject.toml` sets no
  `dummy-variable-rgx` (its `ignore` list at line 116 is `["E501", "E402"]`), so ruff's default rule
  treats a leading-underscore name as intentional and `uv run ruff check --select F841
  scripts/eventbus/subscribe_route.py` reports "All checks passed!". The pin that names the intended
  behavior asserts the opposite: `tests/eventbus/test_eventbus_subscribe.py::test_subscribe_heartbeat_resets_idle_timeout`
  (line 228, docstring "Heartbeat activity resets idle timeout. When no events arrive, the heartbeat
  emitted in the timeout branch must prevent the idle timeout from disconnecting the subscriber") sets
  heartbeat 0.1 and idle 0.5 (lines 254-255) and asserts only `elapsed < 2.0` with the message
  "Connection should not hang indefinitely" (line 269). The stream closes a few hundred milliseconds
  in, on the event-idle deadline, so the assertion passes *because* heartbeats do not extend the
  window; under the reading the docstring states, the stream would stay open past 2.0 s and the same
  assertion would fail. The literal reading is pinned twice elsewhere —
  `tests/eventbus/test_eventbus_sse_poll_interval.py::test_idle_disconnect_follows_the_poll_interval`
  (line 31) and `tests/eventbus/test_eventbus_subscribe.py::test_sse_idle_timeout_loaded_from_config`
  (line 272) — so the suite currently proves the behavior the heartbeat test's name denies.
- Client-disconnect fallback. `if await request.is_disconnected(): break` at line 248 sits in the
  `if not done:` branch (line 247), and `rg -n "is_disconnected" tests/` reports no match. The comment
  at lines 218-223 states this poll is what stops the generator and its subscriber registration
  leaking "when a client goes away without ever overflowing its queue", and the registration count is
  what `docs/24_eventbus/eventbus_07_configuration-and-operations.md:60` says the 503-at-capacity
  answer and `subscribers_at_capacity` depend on.
- Overflow break. `if disc_task in done: break` at line 245 is reached only from a broker-detected
  overflow, and overflow is pinned at the broker level, not through the generator:
  `tests/eventbus/test_eventbus_slow_consumer.py::test_overflow_disconnects_subscriber` (line 150)
  opens its own subscription (`eb_app.app.state.broker.subscribe([], consumer_id="overflow-test")`,
  line 157) and asserts `sub.disconnect.is_set()` and the overflow counter;
  `test_reconnect_after_overflow_disconnect_resumes_from_offset` (line 174) does the same. Nothing
  asserts that the route's generator exits on that signal.
- Sentinel break. `if event is None: break` at line 272 ends the stream when the broker publishes the
  `None` sentinel; no test publishes it.
- Teardown. `finally: broker.unsubscribe(sub)` at line 294 is the only place the route's own
  subscription is released. Every unsubscribe call in `tests/eventbus` acts on a subscription the test
  opened itself — `test_eventbus_health.py:312` and `:391`, `test_eventbus_subscribe.py:188` and
  `:202`, `test_eventbus_restart_resume.py:173` and `:205`, `test_eventbus_offsets.py:188`,
  `test_eventbus_slow_consumer.py:70`, `:88`, `:120`, `:148`, `:172` — and `test_eventbus_broker.py:54`,
  `:63`, `:103` pin the broker method directly. No test asserts that a stream that ended, broke on a
  timeout, or raised released its registration.

## Reason for Change
The first version of this issue was rated on the replay hand-off being untested; the pins named in
Background close that, and that basis no longer holds. The rating stays High for what is left: the
unpinned timing branch ships a behavior its own code comment and one of the two eventbus documents
contradict, the test named after the intended behavior asserts the opposite, and the unpinned teardown
is exactly the registration the subscriber-capacity rule is written to bound. A branch no test reaches
and one comment in three disagrees about is where a regression lands silently.

## Implementation Intent
Decision first, pins second. The maintainer states which contract `sse_idle_timeout` has: the
keep-alive reading in `docs/24_eventbus/eventbus_03_dlq_operations.md:67`, under which a heartbeat
extends the window, or the literal reading in
`docs/24_eventbus/eventbus_07_configuration-and-operations.md:60`, under which only events do. Under
the first, `_last_activity_time` (line 262) is an unfinished change and reading it at line 263 is a
behavior fix — which this coverage issue does not make, and which needs its own behavior issue. Under
the second, the comment at lines 260-261, the heartbeat test's name and docstring, and the keep-alive
sentence in the DLQ operations document are the things to correct. Either way the pins are written to
state the chosen contract, and the four remaining branches are pinned the way the replay branches
already are: drive the route, read a bounded number of frames, and assert the frames or the release.

## Target Files or Areas
- `scripts/eventbus/subscribe_route.py` (read only; a behavior fix for the heartbeat deadline is out of
  scope here)
- `tests/eventbus/test_eventbus_subscribe.py` (owns the heartbeat test and the idle-timeout test),
  `tests/eventbus/test_eventbus_sse_poll_interval.py`,
  `tests/eventbus/test_eventbus_subscribe_transition.py`, `tests/eventbus/test_eventbus_health.py`
  (the `subscribers_at_capacity` read at line 315), `tests/eventbus/conftest.py` (the autouse
  `_fast_sse_poll` fixture at line 139 sets `SSE_POLL_INTERVAL_SEC` to 0.1 at line 148),
  `tests/eventbus/eventbus_helpers.py`
- `docs/24_eventbus/eventbus_03_dlq_operations.md` and
  `docs/24_eventbus/eventbus_07_configuration-and-operations.md` (only to record the chosen contract)

## Required Changes
- Record the maintainer's decision on the heartbeat-versus-idle-deadline contract, naming the two
  document lines it resolves and the code line the decision leaves as-is (line 262 or line 263).
- Add a pin that a `: heartbeat` frame is emitted when the heartbeat interval is shorter than the idle
  timeout and no events arrive, asserting the frame in the response body rather than the elapsed time.
- Rewrite `test_subscribe_heartbeat_resets_idle_timeout` so its name, docstring, and assertion state
  the chosen contract instead of "does not hang indefinitely".
- Add a pin for the client-disconnect fallback (line 248): a client that goes away without overflowing
  its queue ends the generator and releases its registration.
- Add a pin that the generator ends on the overflow signal through the route, not only at the broker.
- Add a pin for the `None` sentinel break (line 272).
- Add a pin that a route-opened subscription is gone after the stream ends, by reading the subscriber
  count or the health report's `subscribers_at_capacity` rather than calling `broker.unsubscribe` from
  the test.
- Keep the existing exactly-once, 409, capacity, restricted-topic, and offset-precedence pins unchanged.

## Constraints
- No test may wait on a real wall-clock idle timeout longer than the configured value; use the
  conftest's 0.1 s poll tick and sub-second configured values, as the existing idle tests do.
- Pins drive the route: the generator reads `request.app.state.config` and asserts it is not `None`
  (lines 172-173), so the fixture must install the same typed configuration the production route does.
- Timing pins must assert on frames or on released state, not on a bare elapsed-time bound, which is
  what let the current heartbeat test pass for the wrong reason.
- The behavior fix for the heartbeat deadline, if the maintainer chooses it, is a separate change with
  its own pins; this issue's pins must hold under whichever contract is recorded.

## Acceptance Criteria
- `rg -n -F ': heartbeat' tests/` reports at least one assertion on a heartbeat frame.
- `rg -n "is_disconnected" tests/` reports a pin that drives the disconnect path.
- A named pin shows a route-opened subscription released after the stream ends, without the test
  calling `broker.unsubscribe` itself.
- The recorded decision names the contract, the document line that states it, and the code line that
  implements or contradicts it.
- `uv run pytest tests/eventbus -q` passes, and the `docs/24_eventbus/` pair no longer states two
  different `sse_idle_timeout` contracts.

## Testing Expectations
- Serial first (`uv run pytest tests/eventbus/test_eventbus_subscribe.py -q`), then under `-n logical`,
  then the full filtered run from `rules/toolchain.md` section 6.
- Flaky screen: each new timing pin three times in isolation and once inside the full suite, because
  they read wall-clock deadlines.
- Mutation screen, verified locally and not committed: (a) make the break at line 263 read
  `_last_activity_time` and show which pins change, (b) remove the `finally` unsubscribe at line 294
  and show the teardown pin fails.

## Documentation Impact
Record in the eventbus test module docstrings how the stream pins stop the stream and what each timing
pin asserts. The two `docs/24_eventbus/` lines quoted in Problem are aligned to the recorded contract —
this is the `docs/*.md` change the decision authorizes; no other eventbus document changes.

## Out of Scope
- Changing the heartbeat-versus-idle-deadline behavior itself, which needs its own behavior issue.
- Changing the replay batching policy, the idle-timeout value, or the live-subscription protocol.
- A cross-process integration test with a real consumer.
- Reworking the replay and offset-precedence pins upstream added.

## Dependencies
None. Note that `plans/done/20261224-100523_adrrev005_eventbus-zero-participants.md` changes ADR-006
retention wording, not this route.

## Unresolved Questions
- Which contract the maintainer intends for `sse_idle_timeout` when heartbeats are firing; the two
  `docs/24_eventbus/` lines and the code comment at lines 260-261 disagree and no decision record
  exists in the repository for this pair.
- Whether the disconnect, overflow, and sentinel pins need `_sse_gen` extracted from the handler (it is
  a closure, so a direct pin is impossible without a production refactor) or whether driving the route
  with a bounded reader is enough, which is what every existing pin does.
- Whether the broker's `None` sentinel is reachable from a `/subscribe` consumer at all in the current
  broker design, which decides whether the sentinel branch needs a pin or a deletion.

## AI Implementation Instruction
Read `test_eventbus_sse_poll_interval.py` and the conftest's `_fast_sse_poll` fixture before writing
any timing pin, and reuse that pattern instead of adding sleeps. Drive the route through
`make_eventbus_client` (`tests/eventbus/eventbus_helpers.py`) so the typed config and authorization
mapping match production. Assert on frames and on released subscriber state. Do not change
`scripts/eventbus/subscribe_route.py` while writing these pins: the heartbeat-deadline question is a
decision, not a fix to guess at. Re-check line numbers at HEAD before citing them anywhere.

## Traceability
- **Workflow phase**: test-audit
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-111438
- **Related target files**: `scripts/eventbus/subscribe_route.py`, `tests/eventbus/test_eventbus_subscribe.py`, `tests/eventbus/test_eventbus_sse_poll_interval.py`, `tests/eventbus/test_eventbus_subscribe_transition.py`, `tests/eventbus/test_eventbus_health.py`, `tests/eventbus/conftest.py`, `docs/24_eventbus/eventbus_03_dlq_operations.md`, `docs/24_eventbus/eventbus_07_configuration-and-operations.md`
