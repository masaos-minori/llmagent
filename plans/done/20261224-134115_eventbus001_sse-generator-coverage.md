## Goal
- Pin the five live-phase branches of `scripts/eventbus/subscribe_route.py::_sse_gen` that no test
  reaches today — the heartbeat frames, the client-disconnect fallback, the overflow break, the `None`
  sentinel break, and the `finally` unsubscribe — and settle which contract `sse_idle_timeout` has, so
  the code comment, the two `docs/24_eventbus/` statements, and the test suite state one contract
  instead of three. The generator's behavior is not changed by this Plan; only its unasserted branches
  gain pins, and one never-read assignment plus the comment that describes it get corrected to the
  recorded contract.

## Priority
High

## Scope
- **In-Scope**: the maintainer decision on the heartbeat-versus-idle-deadline contract (recommended
  option recorded below and carried into the pins); pins for heartbeat-frame emission in both branches,
  the client-disconnect fallback, the overflow break, the `None` sentinel break, the live-phase
  duplicate-discard branch, and the `finally` teardown release; rewriting
  `test_subscribe_heartbeat_resets_idle_timeout` so its name, docstring, and assertion state the chosen
  contract; correcting the comment at `scripts/eventbus/subscribe_route.py:261-262` and removing the
  never-read assignment at `:263`; aligning the two `docs/24_eventbus/` sentences to the recorded
  contract.
- **Out-of-Scope**: changing the heartbeat-versus-idle-deadline behavior itself (reading
  `_last_activity_time` at `:264` would be a behavior fix needing its own Issue); changing the replay
  batching policy, the configured idle-timeout values, or the live-subscription protocol; adding a
  clock seam to `_sse_gen`; a cross-process integration test with a real consumer; reworking the replay
  and offset-precedence pins.
- **Dependencies**: N/A: none. The overlap with the ebdrain001 plan (Answer 503 while draining)
  was compatible; ebdrain001 landed first and its citation shift is corrected throughout this
  Plan (see Assumptions).

## Background
`scripts/eventbus/subscribe_route.py` defines `async def _sse_gen()` at line 166 and returns it at
line 305 as `StreamingResponse(_sse_gen(), media_type="text/event-stream")`; `last_replayed =
after_seq` at line 170 seeds the replay boundary. At HEAD `0024251c8` the replay-then-live sequence
this issue was first filed about is already pinned. `tests/eventbus/test_eventbus_subscribe.py`
carries `test_multi_batch_replay_no_duplicates` (line 323),
`test_backlog_larger_than_batch_is_replayed_completely_once` (parametrized at lines 508-510),
`test_events_published_during_replay_are_delivered_exactly_once` (line 524), and
`test_zero_rows_replay_empty_stream` (line 572). `tests/eventbus/test_eventbus_subscribe_transition.py`
carries `test_event_published_during_replay_delivered_via_live_push` (line 41),
`test_no_duplicate_events_in_replay_range` (line 67), `test_replay_ceil_deduplication` (line 97),
`test_keyset_pagination_no_duplicate_at_boundary` (line 116),
`test_live_path_catches_events_after_replay` (line 155), and
`test_cancelled_before_replay_logs_start_seq` (line 198). Batch boundaries, the replay-to-live
hand-off, and the `asyncio.CancelledError` handler (lines 296-301) therefore already fail under a
mutation. What is left unpinned is the live phase's timing and teardown branches. `rg -c '_sse_gen'
tests/` still reports no file: every pin drives the route rather than the generator.

Correction recorded during verification (Step 2, supersedes the Issue's Background claim about one
item): the Issue lists the live-phase duplicate-discard rule (`if event["seq"] <= last_replayed:
continue`, line 275) among the branches that "already fail under a mutation". The coverage
measurement at HEAD `0024251c8` shows `:276`, that `continue` statement, in the missing set for
`subscribe_route.py`, so no test executes the live-phase discard path; the transition pins named
above pin dedup through the replay query, not through that branch. This Plan pins it (`REQ-007`).

## Problem
Five branches of the generator have no test that reaches them, and the first one is a live behavior
question rather than a coverage gap.

- Heartbeat frames and the idle deadline. `yield ": heartbeat\n\n"` appears in the timeout branch at
  line 258 and in the active-delivery branch at line 285; `rg -n -F ': heartbeat' tests/` reports no
  match, so no test asserts that a heartbeat frame is ever emitted. `_last_activity_time =
  max(last_event_time, last_heartbeat_time)` (line 263) is never read: the break at line 264 tests
  `elapsed_since_event`, computed from `last_event_time` at line 254. The comment at lines 261-262 —
  "Heartbeat activity resets idle timeout / Use the later of last_event_time and last_heartbeat_time
  as the effective last activity time" — therefore describes behavior the code does not implement.
  Under the shipped configuration (`config/eventbus.toml:47` heartbeat 30.0 and `:49` idle 60.0;
  defaults `scripts/eventbus/config.py:122` and lines 123-124, fallback
  `scripts/eventbus/subscribe_route.py:38`) and the cross-field rule at `scripts/eventbus/config.py:230-234`,
  which requires idle greater than heartbeat, a quiet consumer always closes on the deadline while it
  keeps receiving keep-alive comments. The two documents describe different contracts:
  `docs/24_eventbus/eventbus_03_dlq_operations.md:67` says the comments keep idle connections "alive
  through proxies and load balancers", while
  `docs/24_eventbus/eventbus_07_configuration-and-operations.md:61` says `sse_idle_timeout` "closes a
  `/subscribe` connection that receives no events within the period". The code implements the second
  and its comment states the first. No gate sees the dead assignment: `pyproject.toml` sets no
  `dummy-variable-rgx` (its `ignore` list at line 116 is `["E501", "E402"]`), so ruff's default rule
  treats a leading-underscore name as intentional and `uv run ruff check --select F841
  scripts/eventbus/subscribe_route.py` reports "All checks passed!" at HEAD `0024251c8`. The pin that
  names the intended behavior asserts the opposite:
  `tests/eventbus/test_eventbus_subscribe.py::test_subscribe_heartbeat_resets_idle_timeout`
  (line 236, docstring "Heartbeat activity resets idle timeout. When no events arrive, the heartbeat
  emitted in the timeout branch must prevent the idle timeout from disconnecting the subscriber") sets
  heartbeat 0.1 and idle 0.5 (lines 262-263) and asserts only `elapsed < 2.0` with the message
  "Connection should not hang indefinitely" (line 278). The stream closes a few hundred milliseconds
  in, on the event-idle deadline, so the assertion passes *because* heartbeats do not extend the
  window; under the reading the docstring states, the stream would stay open past 2.0 s and the same
  assertion would fail. The literal reading is pinned twice elsewhere —
  `tests/eventbus/test_eventbus_sse_poll_interval.py::test_idle_disconnect_follows_the_poll_interval`
  (line 31) and `tests/eventbus/test_eventbus_subscribe.py::test_sse_idle_timeout_loaded_from_config`
  (line 281) — so the suite currently proves the behavior the heartbeat test's name denies.
- Client-disconnect fallback. `if await request.is_disconnected(): break` at line 249 sits in the
  `if not done:` branch (line 248), and `rg -n "is_disconnected" tests/` reports no match. The comment
  at lines 219-224 states this poll is what stops the generator and its subscriber registration
  leaking "when a client goes away without ever overflowing its queue", and the registration count is
  what `docs/24_eventbus/eventbus_07_configuration-and-operations.md:61` says the 503-at-capacity
  answer and `subscribers_at_capacity` depend on.
- Overflow break. `if disc_task in done: break` at line 246 is reached only from a broker-detected
  overflow, and overflow is pinned at the broker level, not through the generator:
  `tests/eventbus/test_eventbus_slow_consumer.py::test_overflow_disconnects_subscriber` (line 150)
  opens its own subscription (`eb_app.app.state.broker.subscribe([], consumer_id="overflow-test")`,
  line 157) and asserts `sub.disconnect.is_set()` and the overflow counter;
  `test_reconnect_after_overflow_disconnect_resumes_from_offset` (line 174) does the same. Nothing
  asserts that the route's generator exits on that signal.
- Sentinel break. `if event is None: break` at line 273 ends the stream when the broker publishes the
  `None` sentinel; no test publishes it.
- Teardown. `finally: broker.unsubscribe(sub)` at lines 302-303 is the only place the route's own
  subscription is released. Every unsubscribe call in `tests/eventbus` acts on a subscription the test
  opened itself — `tests/eventbus/test_eventbus_health.py:312` and `:391`,
  `tests/eventbus/test_eventbus_subscribe.py:196` and `:210`,
  `tests/eventbus/test_eventbus_restart_resume.py:173` and `:205`,
  `tests/eventbus/test_eventbus_offsets.py:188`, `tests/eventbus/test_eventbus_slow_consumer.py:70`,
  `:88`, `:120`, `:148`, `:172` — and `tests/eventbus/test_eventbus_broker.py:54`,
  `:63`, `:103` pin the broker method directly. No test asserts that a stream that ended, broke on a
  timeout, or raised released its registration.

Coverage evidence at HEAD `0024251c8` (`uv run pytest tests/eventbus -q -n logical --cov=scripts
--cov-report=term`, exit 0): `scripts/eventbus/subscribe_route.py` — 127 statements, 10 missing, 92%,
missing lines `89, 97-98, 193, 246, 249, 273, 275, 284-285`. The missing set is the Problem list read
as line numbers at HEAD `3ed3f89d0`: `:247` (overflow break body), `:250` (disconnect break body),
`:274` (sentinel break body), `:276` (duplicate-discard `continue`), `:285-286` (heartbeat frame in the
active-delivery branch). Line `258` — the heartbeat frame in the timeout branch — is covered, which is
why the heartbeat test can pass while asserting nothing about the frame. Re-measured at HEAD
`3ed3f89d0` (after ebdrain001 landed): 129 statements, 10 missing, 92%, missing lines `90, 98-99,
194, 247, 250, 274, 276, 285-286` — the same semantic set, shifted by the import line and the drain
handler; the drain handler's own statements are covered.

## Reason for Change
The first version of this issue was rated on the replay hand-off being untested; the pins named in
Background close that, and that basis no longer holds. The rating stays High for what is left: the
unpinned timing branch ships a behavior its own code comment and one of the two eventbus documents
contradict, the test named after the intended behavior asserts the opposite, and the unpinned teardown
is exactly the registration the subscriber-capacity rule is written to bound. A branch no test reaches
and one comment in three disagrees about is where a regression lands silently.

## Implementation Intent
Settle the contract first, then pin against the code as it stands, then correct the artifacts that
disagree with it. The recommended contract is the literal one already implemented and already pinned
twice: the idle deadline is measured from the last *event*, and heartbeat comments are keep-alive
frames that do not extend it. Pins are written first, against unchanged production code, so they
describe today's behavior and would catch a later change to it; the source change is then limited to
the comment at `:261-262` and the never-read assignment at `:263`, which alters no executable
statement. The four mechanical branches are pinned the way the replay branches already are: drive the
route through the shared helper, read a bounded number of frames, and assert the frames or the released
subscriber registration, using the broker's public accessors (`subscriber_count`,
`overflow_disconnect_count`) instead of the test unsubscribing itself.

## Requirements
- `REQ-001`: Record the maintainer's decision on the heartbeat-versus-idle-deadline contract, naming
  the two document lines it resolves and the code lines it leaves as-is, and make
  `scripts/eventbus/subscribe_route.py:261-262` state that contract while removing the never-read
  `_last_activity_time` assignment at `:263`. No executable statement changes.
- `REQ-002`: Pin that a `: heartbeat` frame is emitted when the heartbeat interval is shorter than the
  idle timeout and no events arrive, asserting the frame in the response body rather than elapsed time,
  and rewrite `test_subscribe_heartbeat_resets_idle_timeout` so its name, docstring, and assertion state
  the recorded contract.
- `REQ-003`: Pin the heartbeat frame in the active-delivery branch (`:285-286`) — an event delivered
  after the heartbeat interval has elapsed is followed by a heartbeat comment in the same stream.
- `REQ-004`: Pin the client-disconnect fallback (`:249-250`): a client that goes away without
  overflowing its queue ends the generator and releases its registration.
- `REQ-005`: Pin that the generator ends on the broker's overflow signal *through the route*, and that
  the overflow counter and subscriber count move accordingly.
- `REQ-006`: Pin the `None` sentinel break (`:273-274`) by publishing the sentinel the broker's own
  shutdown path publishes, and asserting the stream ends with no further event frame.
- `REQ-007`: Pin the live-phase duplicate-discard branch (`:275-276`): an event pushed through the live
  queue whose `seq` is at or below `last_replayed` is discarded rather than delivered twice.
- `REQ-008`: Pin that a route-opened subscription is gone after the stream ends, read from the
  subscriber count or the health report's `subscribers_at_capacity`, without the test calling
  `broker.unsubscribe` itself.
- `REQ-009`: Align `docs/24_eventbus/eventbus_03_dlq_operations.md:67` and
  `docs/24_eventbus/eventbus_07_configuration-and-operations.md:61` to the single recorded contract.
- `REQ-010`: Keep the existing exactly-once, 409, capacity, restricted-topic, and offset-precedence
  pins unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/eventbus/test_eventbus_sse_poll_interval.py` | Modify: add the stream-end pins — client-disconnect fallback, overflow signal, `None` sentinel. | It already owns the idle-disconnect mechanics (`test_idle_disconnect_follows_the_poll_interval`, line 31) and is the file whose pattern the Issue's AI Implementation Instruction says to reuse. | REQ-004, REQ-005, REQ-006; AC-4, AC-5, AC-6 | Unpinned branch bodies at HEAD `3ed3f89d0`: `:247`, `:250`, `:274`; `rg -n "is_disconnected" tests/` → 0 matches at `3ed3f89d0` | itself | Verified |
| `tests/eventbus/test_eventbus_subscribe.py` | Modify: add the heartbeat-frame pin, the active-delivery heartbeat pin, and the duplicate-discard pin; rewrite `test_subscribe_heartbeat_resets_idle_timeout` (line 236); add the teardown release pin; leave the named existing pins byte-identical. | It owns the heartbeat and idle-timeout tests, and its `_extract_first_n_event_ids` helper (line 160) is the bounded-frame reader the new pins reuse. | REQ-002, REQ-003, REQ-007, REQ-008, REQ-010; AC-2, AC-3, AC-7, AC-8, AC-10 | Unpinned branch bodies at HEAD `3ed3f89d0`: `:276`, `:285-286`; `rg -n -F ': heartbeat' tests/` → 0 matches (source files) at `3ed3f89d0` | itself | Verified |
| `tests/eventbus/test_eventbus_health.py` | Modify: extend the capacity test so the route-opened subscription is asserted released by the stream's own `finally`, not by the test's `finally`. | Its capacity pin reads `subscribers_at_capacity` at line 315 and unsubscribes manually at line 312, which is the registration the Issue says the capacity rule bounds. | REQ-008; AC-8 | `tests/eventbus/test_eventbus_health.py:310-316` and `:390-391` | itself | Verified |
| `scripts/eventbus/subscribe_route.py` | Modify: state the recorded contract in the comment at lines 261-262 and delete the never-read `_last_activity_time` assignment at line 263. | The comment documents behavior the code does not implement, and the assignment is unreachable output that invites the wrong fix. | REQ-001; AC-1 | blame: `0c98b0d73` (2026-09-15) added `:262-264`, `f36c64236` (2026-11-14) added the `:261` comment; `uv run ruff check --select F841` reports "All checks passed!" | `tests/eventbus/test_eventbus_subscribe.py`, `tests/eventbus/test_eventbus_sse_poll_interval.py` | Verified |
| `docs/24_eventbus/eventbus_03_dlq_operations.md` | Modify: align the heartbeat sentence at line 67 with the recorded contract. | It states the keep-alive reading the code does not implement. | REQ-009; AC-9 | `docs/24_eventbus/eventbus_03_dlq_operations.md:67` | N/A: no test covers it | Verified |
| `docs/24_eventbus/eventbus_07_configuration-and-operations.md` | Modify: state the recorded contract at line 61 in the same words the pins assert. | It states the contract the code implements; the two documents must not state two contracts. | REQ-009; AC-9 | `docs/24_eventbus/eventbus_07_configuration-and-operations.md:61` | N/A: no test covers it | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tests/eventbus/conftest.py` | The autouse `_fast_sse_poll` fixture (line 139) sets `SSE_POLL_INTERVAL_SEC` to 0.1 at line 148; every timing pin depends on that tick and must not add sleeps. | REQ-002, REQ-003, REQ-004 |
| `tests/eventbus/eventbus_helpers.py` | `make_eventbus_client` (line 179) and `eventbus_test_config` (line 149) install the typed config and authorization mapping the generator reads through `request.app.state.config` (`scripts/eventbus/subscribe_route.py:173-174`). `injectable_clock` (line 302) shows the seam `_sse_gen` does not have. | REQ-002, REQ-004, REQ-005, REQ-006, REQ-008 |
| `scripts/eventbus/broker.py` | The public accessors the teardown and overflow pins assert through: `subscribe` capacity check (lines 71-78), `unsubscribe` (83-91), the overflow branch that sets `disconnect` and unsubscribes (98-113), `shutdown` publishing the `None` sentinel (119-123), `subscriber_count` (128), `overflow_disconnect_count` (155-157). | REQ-005, REQ-006, REQ-008 |
| `scripts/eventbus/config.py` | The config fields and cross-field rules a pin must satisfy when it lowers an interval or a queue bound: `sse_heartbeat_interval`/`sse_idle_timeout` (122-124), `subscriber_queue_maxsize` (127), `slow_consumer_threshold` and `backlog_health_threshold` bounds (186-192), `subscriber_count` (104, 211-213), the idle-greater-than-heartbeat rule (230-234). | REQ-002, REQ-005 |
| `tests/eventbus/test_eventbus_slow_consumer.py` | The existing overflow pins (lines 150-174) show how a queue overflow is produced; the new pin must produce it through a route-opened subscription instead of a test-opened one. | REQ-005 |
| `tests/eventbus/test_eventbus_subscribe_transition.py` | The replay-to-live pins (lines 41-198) that the duplicate-discard pin must not restate. | REQ-007, REQ-010 |
| `docs/24_eventbus/eventbus_07_configuration-and-operations.md` | Read alongside the DLQ operations document before either wording changes, so the two sentences end up stating one contract. | REQ-009 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): this Plan's Design section records the contract decision, naming
  `docs/24_eventbus/eventbus_03_dlq_operations.md:67`,
  `docs/24_eventbus/eventbus_07_configuration-and-operations.md:61`, and the code lines the decision
  leaves as-is (`:264` keeps reading `elapsed_since_event`). After the change,
  `rg -n "_last_activity_time" scripts/` reports no match, the comment at `:261-262` no longer claims
  heartbeats reset the deadline, and no executable statement in `_sse_gen` differs from HEAD: the
  mutation screen (a) recorded in the Validation plan is run against HEAD before the removal and its
  result recorded here.
- `AC-2` (`REQ-002`): `rg -n -F ': heartbeat' tests/` reports at least one assertion on a heartbeat
  frame, and `tests/eventbus/test_eventbus_subscribe.py` no longer contains a test whose name or
  docstring claims heartbeats extend the idle window while its assertion is a bare elapsed bound.
- `AC-3` (`REQ-003`): `uv run pytest tests/eventbus -q -n logical --cov=scripts --cov-report=term`
  no longer lists `285` or `286` among `scripts/eventbus/subscribe_route.py`'s missing lines.
- `AC-4` (`REQ-004`): `rg -n "is_disconnected" tests/` reports a pin that drives the disconnect path,
  and that pin's coverage reaches `:250`.
- `AC-5` (`REQ-005`): a named pin shows the route's stream ending on the broker's overflow signal, with
  `overflow_disconnect_count` incremented and the subscription no longer registered; `:247` leaves the
  missing set.
- `AC-6` (`REQ-006`): a named pin publishes the `None` sentinel through the broker's own shutdown path,
  shows the stream ends with no later event frame, and `:274` leaves the missing set.
- `AC-7` (`REQ-007`): a named pin delivers the live-phase duplicate exactly once, and `:276` leaves the
  missing set.
- `AC-8` (`REQ-008`): a named pin asserts, from `broker.subscriber_count` or the health report's
  `subscribers_at_capacity`, that a route-opened subscription is gone after the stream ends, and that
  pin contains no `broker.unsubscribe` call.
- `AC-9` (`REQ-009`): the two `docs/24_eventbus/` sentences state the same contract, quote no
  keep-alive wording that implies the deadline is extended, and each `docs/` gate in the Validation plan
  reports no finding.
- `AC-10` (`REQ-010`, all Requirements): `uv run pytest tests/eventbus -q` passes (759 passed at HEAD
  `3ed3f89d0`), and the full filtered run from `rules/toolchain.md` section 6 adds no failure (the two
  failures recorded in UNK-04 were fixed upstream by `dcfc14f86`; both files pass at `3ed3f89d0`).
- `AC-11` (`REQ-001`): `scripts/eventbus/subscribe_route.py` holds at least 90% statement coverage and
  its missing-statement count drops from 10 to no more than 3 (`90`, `98-99`, `194` may remain), with
  `uv run python tools/run_validation_gates.py --full --only pytest,diff-cover` reaching
  `--fail-under=90` for the Plan's diff.

## Tests
- `REQ-002`: a heartbeat-frame pin in `tests/eventbus/test_eventbus_subscribe.py` — heartbeat interval
  below the idle timeout, no events published, the bounded reader asserting a `: heartbeat` frame
  appears in the body before the stream closes; the rewritten `test_subscribe_heartbeat_resets_idle_timeout`
  asserting the frame and the release rather than `elapsed < 2.0`.
- `REQ-003`: an active-delivery heartbeat pin — publish one event, let the heartbeat interval elapse
  while staying inside the idle window, publish a second event, and assert the second frame is followed
  by a heartbeat comment in the same stream.
- `REQ-004`: a disconnect-fallback pin in `tests/eventbus/test_eventbus_sse_poll_interval.py` driving
  the route with the poll tick, forcing the disconnect signal the ASGI poll reads, and asserting the
  stream ends and the subscription is gone.
- `REQ-005`: an overflow-through-the-route pin — lower `subscriber_queue_maxsize` (respecting the
  `scripts/eventbus/config.py:186-192` bounds), publish past the queue bound while a route-opened
  stream is open, and assert the stream ends, `overflow_disconnect_count` moved, and the subscription is
  released.
- `REQ-006`: a sentinel pin — open a route stream, call the broker's own shutdown path that puts `None`
  on every subscriber queue, and assert the stream ends with no further event frame.
- `REQ-007`: a live-phase duplicate pin — arrange an event that is both replayed and pushed through the
  live queue, and assert one frame for it.
- `REQ-008`: a teardown pin asserting the subscriber count returns to its pre-stream value after a
  stream that ended on the idle deadline, on the sentinel, and on an exception, with no
  `broker.unsubscribe` in the test.
- `REQ-010`: characterization guard — the named replay, 409, capacity, restricted-topic, and
  offset-precedence pins are byte-identical in the Plan's diff.
- Flaky screen (the Issue's Testing Expectations): each new timing pin three times in isolation and once
  inside the full suite, then `uv run pytest tests/eventbus -q -n logical`.

## Documentation Impact
`docs/24_eventbus/eventbus_03_dlq_operations.md` and
`docs/24_eventbus/eventbus_07_configuration-and-operations.md` are the only `docs/*.md` files this Plan
changes, driven by `REQ-009`; both are already target rows, and no other eventbus document changes. The
test-module docstrings of the changed pins record how each pin stops the stream and what it asserts, per
the Issue's Documentation Impact. The `docs/00_index.md` "Document References by Task" mapping for
`docs/24_eventbus/` already lists both documents; no new document is needed.

## Assumptions
- The pins drive the HTTP route rather than `_sse_gen` directly, because `_sse_gen` is a closure inside
  the handler and every existing pin drives the route. This is the recommended answer to the Issue's
  second Unresolved Question: no production refactor is performed.
- The `None` sentinel is reachable from a `/subscribe` consumer through `scripts/eventbus/broker.py:119-123`
  (`shutdown()` puts `None` on every subscriber queue), so the sentinel branch needs a pin, not a
  deletion. This resolves the Issue's third Unresolved Question with repository evidence.
- New pins keep their state under the fixtures' temporary homes, so no `repo_scan` taxonomy marker is
  required for them (`tools/check_test_taxonomy.py` marks tests that reach repo-root-derived trees).
- The ebdrain001 plan (Answer 503 while draining) was a compatible overlap on
  `scripts/eventbus/subscribe_route.py` and `docs/24_eventbus/eventbus_07_configuration-and-operations.md`:
  it changed the drain-error path and the 503 sentence; this Plan changes the heartbeat comment and the
  idle-timeout sentence. Neither contradicted the other. It landed first (handler at
  `scripts/eventbus/subscribe_route.py:288-295`), shifting citations after line 29 by +1 and after the
  handler by +9; every citation in this Plan was re-verified at HEAD `3ed3f89d0` (2026-12-24).
- The ebauthz001 plan (bind consumer credential identity) is a compatible overlap on
  `tests/eventbus/test_eventbus_subscribe.py` and
  `docs/24_eventbus/eventbus_07_configuration-and-operations.md`: it replaces the permissive assertions
  in `test_subscribe_principal_ownership_validation` and `test_subscribe_delivery_verification` and adds
  a credential section, this Plan adds pins and rewrites the heartbeat test. `REQ-010`'s characterization
  guard is therefore scoped to the pins named in Background — `test_multi_batch_replay_no_duplicates`,
  the parametrized backlog test, `test_events_published_during_replay_are_delivered_exactly_once`,
  `test_zero_rows_replay_empty_stream`, and the capacity and restricted-topic pins — and not to those two
  credential tests, whose tightening ebauthz001 owns. No ordering is needed for correctness, but if
  ebauthz001 lands first its changes to `tests/eventbus/eventbus_helpers.py` (credential setup) and its
  line shifts must be re-read before the new pins are written.
- The comment-and-dead-line correction in `scripts/eventbus/subscribe_route.py` is behavior-preserving:
  the name is never read anywhere (`rg -n "_last_activity_time" scripts/` reports only `:263`).
- The Step 8b overlap report named three Frozen Plans on
  `docs/24_eventbus/eventbus_07_configuration-and-operations.md` (ebauthz001, ebdrain001, this Plan) and
  two each on `scripts/eventbus/subscribe_route.py` and `tests/eventbus/test_eventbus_subscribe.py`. All
  three findings were judged compatible against the other Plans' designs: they edit different sentences and
  different test functions. Each Plan keeps its own citations, and every citation in this Plan is
  re-verified at the then-current HEAD in Phase 1.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Needs confirmation: which contract the owner intends for the SSE idle deadline when heartbeats are firing. `docs/24_eventbus/eventbus_03_dlq_operations.md:67` and the comment at `scripts/eventbus/subscribe_route.py:261-262` state a keep-alive reading; `docs/24_eventbus/eventbus_07_configuration-and-operations.md:61`, the code at `:264`, `tests/eventbus/test_eventbus_sse_poll_interval.py:31`, and `tests/eventbus/test_eventbus_subscribe.py:281` state the literal reading. No decision record exists in the repository. | No ADR, governance record, or issue names a decision for this pair. | Proceed with the recommended option and record it in Design: adopt the literal reading (only events extend the idle window). It is what the code does, what two pins already assert, and what the operations document states; the keep-alive reading would make the deadline unable to ever close a quiet subscriber, contradicting the leak guard the comment at `scripts/eventbus/subscribe_route.py:219-224` and the capacity rule exist to provide. Under it the artifacts to correct are the comment at `:261-262`, the dead assignment at `:263`, the heartbeat test's name and docstring, and the keep-alive sentence at `docs/24_eventbus/eventbus_03_dlq_operations.md:67`. If the owner instead chooses the keep-alive reading, this Plan's pins stay valid as a baseline, the source row shrinks to a comment-only fix, and the behavior change needs its own Issue and Plan. | False |
| UNK-02 | Whether a TestClient-level disconnect can reach `scripts/eventbus/subscribe_route.py:249` without forcing the disconnect signal, or whether closing a streamed response only produces the asyncio.CancelledError cancellation path at `scripts/eventbus/subscribe_route.py:296-301`. | No existing test drives `request.is_disconnected` (`rg -n "is_disconnected" tests/` → 0 matches), so no precedent exists. | Prototype both during implementation in `tests/eventbus/test_eventbus_sse_poll_interval.py`; if only the forced path reaches `:250`, monkeypatch the request's disconnect signal and record the mechanism in the pin's docstring as an ASGI-level limitation. `AC-4` is written against `:250` being reached, whichever mechanism works. | False |
| UNK-03 | Whether the active-delivery heartbeat branch (`:285-286`) can be pinned deterministically. `_sse_gen` calls `time.time()` directly (`:226, :234, :252, :281, :283` — five call sites; the frozen draft's `:258` entry was inaccurate); the `injectable_clock` helper (`tests/eventbus/eventbus_helpers.py:302`) has no seam here, so the pin reads wall-clock time. | No clock seam exists in the route, and adding one is out of scope. | Use sub-second configured intervals on the conftest's 0.1 s poll tick, assert frames rather than elapsed bounds, and run the three-pass flaky screen; if the pin proves flaky, record it as a scoped exclusion in the implementation procedure and keep `:285-286` in the missing set with the reason stated. | False |
| UNK-04 | Two tests failed at HEAD `0024251c8` and neither is named in `tools/known_test_failures_baseline.txt`: `tests/test_run_cited_adr_tests.py::TestRealMatrixRegression::test_matrix_has_expected_unique_citation_count` (`assert 143 == 137`) and `tests/tools/test_check_adr_structure.py::TestLedgerIds::test_ledger_document_exists_and_lists_entries` (`assert frozenset()`). They come from `docs/` commits `8ee905ac6` (ADR index matrix gained citations) and `43ff64c16` (the approval ledger's Active Items section emptied). | No issue in `issues/` names either failure; the baseline file holds no entries. | Resolved upstream: `dcfc14f86` ("test(adr): follow the citation matrix and the emptied approval ledger") updated both files; `uv run pytest tests/test_run_cited_adr_tests.py tests/tools/test_check_adr_structure.py -q` → 81 passed at HEAD `3ed3f89d0`. No follow-up needed; `AC-10` rephrased accordingly. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/eventbus/subscribe_route.py` | Modify | Low: 1 production module, comment plus one deleted never-read statement; imported by `scripts/eventbus/app.py` and 5 `tests/eventbus/` files, none of which this Plan changes; the `/subscribe` route behavior is unchanged | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/eventbus/test_eventbus_sse_poll_interval.py` | Modify | Low: 1 test module, 0 production files; no production behavior change | 0 | High (100% single author) | not applicable (rsynced) |
| `tests/eventbus/test_eventbus_subscribe.py` | Modify | Low: 1 test module, 0 production files; no production behavior change | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/eventbus/test_eventbus_health.py` | Modify | Low: 1 test module, 0 production files; no production behavior change | 6 | High (100% single author) | not applicable (rsynced) |
| `docs/24_eventbus/eventbus_03_dlq_operations.md` | Modify | Low: 1 operations document, one sentence | 8 | High (100% single author) | not applicable (rsynced) |
| `docs/24_eventbus/eventbus_07_configuration-and-operations.md` | Modify | Low: 1 operations document, one sentence | 10 | High (100% single author) | not applicable (rsynced) |

## Design
Path B analyses (all measured at HEAD `0024251c8`).

- Architecture analysis. `rg "^from|^import" scripts/eventbus/subscribe_route.py | sort -u`:
  `collections.abc.AsyncGenerator`, `eventbus.auth`, `eventbus.broker`, `eventbus.json_utils`,
  `eventbus.retention`, `eventbus.route_helpers`, `fastapi` (`APIRouter`, `Depends`, `HTTPException`,
  `Query`, `Request`), `fastapi.responses` (`JSONResponse`, `StreamingResponse`), `typing.Any`,
  `asyncio`, `logging`, `time`. Importers: `scripts/eventbus/app.py` plus
  `tests/eventbus/conftest.py`, `test_eventbus_auth.py`, `test_eventbus_replay_subscribe.py`,
  `test_eventbus_sse_poll_interval.py`, `test_eventbus_subscribe.py`. `uv run lint-imports` →
  "Contracts: 10 kept, 0 broken"; the relevant contract is `eventbus-is-isolated`
  (`.importlinter:61-65`, "eventbus must not import from agent, mcp_servers, rag, db"). Decision: this
  Plan adds no import and no new module, so the contract stays untouched; the pins must not import from
  another layer.
- Dependency graphing. `rg -ln "from eventbus.subscribe_route import|import eventbus.subscribe_route"
  scripts/ tests/` → 6 files. `rg -n "SSE_POLL_INTERVAL_SEC|DEFAULT_SSE_IDLE_TIMEOUT" scripts/ tests/`
  gives the concrete reads: `scripts/eventbus/subscribe_route.py:42`,
  `scripts/eventbus/subscribe_route.py:38`, `scripts/eventbus/subscribe_route.py:241`,
  `scripts/eventbus/subscribe_route.py:233`, `tests/eventbus/conftest.py:148`,
  `scripts/eventbus/config.py:123-124`. Concrete change set: 3 test files, 1
  production module (comment plus one deleted statement), 2 documents. No file outside
  `scripts/eventbus/`, `tests/eventbus/`, and `docs/24_eventbus/` needs an edit.
- Historical analysis. `git log --name-only --pretty=format: --since=30.days -- scripts/` ranks
  `scripts/agent/context.py` (21) at the top; the target module is not in the high-churn set
  (`scripts/eventbus/subscribe_route.py`: 4 commits in 30 days, 11 in 90). `git log -S
  '_last_activity_time' -- scripts/eventbus/subscribe_route.py` → `0c98b0d73` ("feat: add
  sse_idle_timeout config loading and cross-field validation tests", 2026-09-15), which introduced
  `:262-264`; `git blame -L 261,264` shows the "Heartbeat activity resets idle timeout" comment at
  `:261` comes from `f36c64236` (2026-11-14) — the claim of heartbeat-reset behavior was written two
  months after the code that does not implement it. `git log -S 'sse_heartbeat_interval'` locates the
  merge of the heartbeat into this route at `9dd46790f`. `Churn (30d)` and `Bus Factor` in Affected areas
  come from `uv run python tools/fill_affected_areas.py plans/20261224-134115_eventbus001_sse-generator-coverage.md`.
- Operational dependency inspection. `ss -ltnpH 'sport = :8015'` → `LISTEN 127.0.0.1:8015
  users:(("python",pid=31138,fd=9))`: the eventbus service is live on its configured port
  (`rules/env.md:93`, `config/eventbus.toml:4` `db_path = "/opt/llm/db/eventbus.sqlite"`). The pins use
  `TestClient` against test-local apps with temporary databases, so no port and no production DB file is
  touched; `fuser` is not installed on this host, so the lock check on `/opt/llm/db/eventbus.sqlite` is
  recorded as not run rather than as clean. `pip-audit`: N/A — this Plan adds no dependency and upgrades
  none.
- Persisted schema check: N/A — no DDL, schema version, or migration is touched.
- Contract decision (the Issue's first Unresolved Question; the owner-confirmation item, with the
  recommended option adopted per `memo1.md`). Alternatives: (a) keep-alive reading — a heartbeat extends
  the idle window, making `_last_activity_time` at `:263` an unfinished change whose use at `:264` is a
  behavior fix; (b) literal reading — only events extend the window, so the deadline is measured from
  `last_event_time` and heartbeat frames are transport keep-alive only. Chosen: (b). Reasons: it is the
  implemented behavior; it is what `tests/eventbus/test_eventbus_sse_poll_interval.py:31` and
  `tests/eventbus/test_eventbus_subscribe.py:281` already pin; it is what
  `docs/24_eventbus/eventbus_07_configuration-and-operations.md:61` states; and (a) would make
  `sse_idle_timeout` unable to ever close a quiet subscriber, defeating the leak guard the comment at
  `scripts/eventbus/subscribe_route.py:219-224`, which names this generator's subscriber
  registration, and the subscriber-count capacity rule exist to provide. Consequence: the artifacts corrected are the comment at `:261-262`, the dead assignment at
  `:263`, the heartbeat test's name and docstring, and the keep-alive sentence at
  `docs/24_eventbus/eventbus_03_dlq_operations.md:67`; `:264` stays as-is, and the behavior change
  under (a) would need its own Issue and Plan.
- Pin placement. Timing and dedup pins go in `tests/eventbus/test_eventbus_subscribe.py` (it owns the
  heartbeat and idle-timeout tests and the bounded-frame reader at `:160`); stream-end mechanics pins go
  in `tests/eventbus/test_eventbus_sse_poll_interval.py` (it owns the idle-disconnect mechanics at `:31`
  and the poll-tick pattern the Issue tells the implementer to reuse); the capacity-release assertion
  goes in `tests/eventbus/test_eventbus_health.py` where `subscribers_at_capacity` is already read at
  `:315`. No new test module is created, so no fixture or conftest change is needed.
- Sequencing rule for the source row. Pins are written and green against unchanged production code
  before `scripts/eventbus/subscribe_route.py` is touched, and mutation screen (a) is captured at HEAD
  first. That ordering is what makes `AC-11`'s coverage floor and the behavior-preserving claim checkable.

## Implementation steps
1. **Phase 1: Baseline and decision capture**
   - [ ] Re-verify every line citation in this Plan at the then-current HEAD (`git rev-parse --short HEAD`);
     citations were re-verified at HEAD `3ed3f89d0` after ebdrain001 landed, but a later HEAD may
     have shifted them again (REQ-001; all target rows).
   - [ ] Run mutation screen (a) against HEAD without committing: make `:264` read `_last_activity_time`
     and record which of `test_subscribe_heartbeat_resets_idle_timeout`,
     `test_sse_idle_timeout_loaded_from_config`, and `test_idle_disconnect_follows_the_poll_interval`
     change outcome; revert with `git checkout -- scripts/eventbus/subscribe_route.py` (REQ-001;
     `scripts/eventbus/subscribe_route.py`).
   - [ ] Confirm the recorded contract decision (UNK-01 recommended option) is still the one the owner
     accepts before writing the pins (REQ-001).
2. **Phase 2: Stream-end pins (production code untouched)**
   - [ ] Add the client-disconnect fallback pin (REQ-004;
     `tests/eventbus/test_eventbus_sse_poll_interval.py`).
   - [ ] Add the overflow-signal-through-the-route pin (REQ-005;
     `tests/eventbus/test_eventbus_sse_poll_interval.py`).
   - [ ] Add the `None` sentinel pin driven by the broker's shutdown path (REQ-006;
     `tests/eventbus/test_eventbus_sse_poll_interval.py`).
   - [ ] Run `uv run pytest tests/eventbus/test_eventbus_sse_poll_interval.py -q` three times in
     isolation, then once under `-n logical` (REQ-004, REQ-005, REQ-006).
3. **Phase 3: Heartbeat, dedup, and teardown pins**
   - [ ] Add the heartbeat-frame pin asserting a `: heartbeat` frame in the body (REQ-002;
     `tests/eventbus/test_eventbus_subscribe.py`).
   - [ ] Rewrite `test_subscribe_heartbeat_resets_idle_timeout` so name, docstring, and assertion state
     the recorded contract (REQ-002; `tests/eventbus/test_eventbus_subscribe.py`).
   - [ ] Add the active-delivery heartbeat pin reaching `:285-286` (REQ-003;
     `tests/eventbus/test_eventbus_subscribe.py`).
   - [ ] Add the live-phase duplicate-discard pin (REQ-007; `tests/eventbus/test_eventbus_subscribe.py`).
   - [ ] Add the teardown release pins reading subscriber count or `subscribers_at_capacity`, with no
     `broker.unsubscribe` call in the test (REQ-008; `tests/eventbus/test_eventbus_subscribe.py`).
   - [ ] Extend the capacity test so the route's own `finally` is what releases the registration
     (REQ-008; `tests/eventbus/test_eventbus_health.py`).
   - [ ] Confirm the named replay, 409, capacity, restricted-topic, and offset-precedence pins are
     byte-identical in the Plan's diff (REQ-010; `tests/eventbus/test_eventbus_subscribe.py`).
   - [ ] Run the three-pass flaky screen on every new timing pin, then `uv run pytest tests/eventbus -q`
     (REQ-002, REQ-003, REQ-007, REQ-008).
4. **Phase 4: Contract artifacts**
   - [ ] Correct the comment at `scripts/eventbus/subscribe_route.py:261-262` to the recorded contract
     and delete the never-read assignment at `:263`, with no other statement changed (REQ-001;
     `scripts/eventbus/subscribe_route.py`).
   - [ ] Run mutation screen (b): remove the `finally: broker.unsubscribe(sub)` at `:302-303` locally, show
     the new teardown pin fails, and revert (REQ-008; `scripts/eventbus/subscribe_route.py`).
   - [ ] Align `docs/24_eventbus/eventbus_03_dlq_operations.md` (line 67) and
     `docs/24_eventbus/eventbus_07_configuration-and-operations.md` (line 61) to the recorded contract
     (REQ-009; both document rows).
5. **Phase 5: Verification**
   - [ ] Run `uv run python tools/run_validation_gates.py --full`: ruff, mypy, `lint-imports`,
     `check_test_taxonomy.py`, `check_mock_patch_targets.py`, pytest with the section 6 marker filter,
     the `diff-cover` gate (the diff contains a `scripts/` Python file, so `--cov` is not skipped), and
     the `docs/` gates for the two document rows (all Requirements).
   - [ ] Confirm `AC-3`, `AC-4`, `AC-5`, `AC-6`, `AC-7` against the post-change coverage report and
     record the new missing-line set for `scripts/eventbus/subscribe_route.py` (REQ-003, REQ-004,
     REQ-005, REQ-006, REQ-007).
   - [ ] Check deployment impact: `deploy.sh` needs no change (no script, config, schema, or service unit
     is touched); confirm the live eventbus service on 127.0.0.1:8015 was not restarted or read by the
     suite (`ss -ltnpH 'sport = :8015'` shows the same pid as at plan time) (all Requirements).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/eventbus/subscribe_route.py` | Route-driven integration pins plus a coverage gate on the changed file | `uv run pytest tests/eventbus -q -n logical --cov=scripts --cov-report=term` then `uv run coverage xml` and `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` (`rules/toolchain.md` section 7, `--fail-under` added at implementation time) | ≥ 90% coverage on changed lines; missing-statement count ≤ 3; `247, 250, 274, 276, 285-286` gone from the missing set | exit 0; 129 statements, 10 missing, 92%; missing lines `90, 98-99, 194, 247, 250, 274, 276, 285-286` (HEAD `3ed3f89d0`; freeze-time baseline at `0024251c8`: 127 statements, same 10-branch set) |
| `tests/eventbus/test_eventbus_sse_poll_interval.py` | Timing pins at sub-second configured intervals on the 0.1 s poll tick | `uv run pytest tests/eventbus/test_eventbus_sse_poll_interval.py -q` (3 runs), then `uv run pytest tests/eventbus -q -n logical` | all pass in isolation and under `-n logical`; no new failure | file exists with `test_idle_disconnect_follows_the_poll_interval` at line 31; whole `tests/eventbus` package passed at exit 0 |
| `tests/eventbus/test_eventbus_subscribe.py` | Frame-asserting pins; characterization guard on the existing pins | `uv run pytest tests/eventbus/test_eventbus_subscribe.py -q`, then `uv run python tools/check_test_taxonomy.py`, `uv run python tools/check_mock_patch_targets.py` | no failure and no finding; the named existing pins unchanged in the diff | 25 test defs (26 collected incl. parametrization) at HEAD `3ed3f89d0`; `rg -n -F ': heartbeat' tests/` → 0 matches (source files); `rg -n "is_disconnected" tests/` → 0 matches |
| `tests/eventbus/test_eventbus_health.py` | Capacity and release assertion read from broker state or the health report | `uv run pytest tests/eventbus/test_eventbus_health.py -q` | the capacity test asserts the route-released registration and passes | `subscribers_at_capacity` read at `:315`; manual `broker.unsubscribe` at `:312` and `:391` |
| `docs/24_eventbus/eventbus_03_dlq_operations.md`, `docs/24_eventbus/eventbus_07_configuration-and-operations.md` | Documentation gates | `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py`, `uv run python tools/check_docs_content_policy.py --strict` | no finding; both sentences state one contract | both documents pass the gates at HEAD `0024251c8` (gate run in `run_validation_gates.py`) |
| whole suite | Full filtered run once at the end of the Plan's diff | `uv run python tools/run_validation_gates.py --full` | no failure (UNK-04 fixed upstream by `dcfc14f86`) | freeze-time filtered run: 2 failed, 20568 passed in 316.24s (`/tmp/opencode/head_timing_c.log`); at HEAD `3ed3f89d0` both UNK-04 files pass (81 passed) and `tests/eventbus` passes (759 passed); `uv run lint-imports` → "Contracts: 10 kept, 0 broken" |

## Risks
- **Risk**: the new pins read wall-clock deadlines (`_sse_gen` calls `time.time()` with no injectable
  seam), so they can flake under `-n logical` load. → **Mitigation**: sub-second configured intervals on
  the conftest's 0.1 s poll tick, assertions on frames and released state instead of elapsed bounds, and
  the three-pass flaky screen the Issue requires before the pins are considered done.
- **Risk**: the active-delivery heartbeat pin (`:285-286`) needs an event to arrive after the heartbeat
  interval has elapsed while staying inside the idle window — the narrowest timing window in the file. →
  **Mitigation**: heartbeat 0.2 s and idle 1.0 s with two published events; if it proves flaky, keep
  `:285-286` in the missing set with the reason recorded in the implementation procedure rather than
  ship a flaky pin (UNK-03).
- **Risk**: lowering `subscriber_queue_maxsize` for the overflow pin collides with the cross-field rules
  at `scripts/eventbus/config.py:186-192` (`slow_consumer_threshold` must stay below it,
  `backlog_health_threshold` at or below it). → **Mitigation**: set the three fields together in the
  test config through `eventbus_test_config`, and assert the config loads rather than patching fields
  after construction.
- **Risk**: the ebdrain001 plan (Answer 503 while draining) edited the same production module and the same
  operations document, shifting line citations under this Plan. It landed first; the shift materialized
  (+1 after the import, +9 after the drain handler) and every citation was re-verified at HEAD
  `3ed3f89d0`. → **Mitigation**: Phase 1 re-verifies every citation at the then-current HEAD; if a
  later Plan collides on the same paragraph the implementation stops and reports before either
  sentence is rewritten.
- **Risk**: forcing `request.is_disconnected` (UNK-02) pins a mechanism production does not use, so the
  pin could survive a real leak in the ASGI-level poll. → **Mitigation**: the pin asserts the released
  registration through `broker.subscriber_count`, which is the observable consequence of the branch, and
  the pin's docstring states the monkeypatch mechanism.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: Baseline and decision capture | Completed | — | 20261225 | UNK-01 literal contract recorded; baseline 762 passed at HEAD `a39a7fd9e` |
| 2 | Phase 2: Stream-end pins (production code untouched) | Completed | — | 20261225 | All stream-end pins landed and pass |
| 3 | Phase 3: Heartbeat, dedup, and teardown pins | Completed | — | 20261225 | Heartbeat/dedup/teardown pins landed; 3-pass flaky screen 3/3 |
| 4 | Phase 4: Contract artifacts | Completed | — | 20261225 | Code comment landed upstream; doc 05 sentence corrected; doc 06 verified as-is |
| 5 | Phase 5: Verification | Completed | — | 20261225 | 770 passed `-n logical`; coverage 99% (missing `158, 322`); mutation screens (a)/(b)/(c)/(d) all executed and reverted; mypy/ruff clean |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/done/20261224-172029_03_tests_eventbus_test_eventbus_health.py.md | 3 | Procedure | Completed | — | — |
| implementations/done/20261224-172029_04_scripts_eventbus_subscribe_route.py.md | 1,4,5 | Procedure | Completed | — | — |
| implementations/done/20261224-172029_05_docs_24_eventbus_eventbus_03_dlq_operations.md.md | 4 | Procedure | Completed | — | — |
| implementations/done/20261224-172029_06_docs_24_eventbus_eventbus_07_configuration-and-operations.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-111438_eventbus001_sse-generator-coverage.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-134115
- **Evidence revision**: 3ed3f89d0aee41b82a7b53eb352a4586a6543635
- **Related target files**: `tests/eventbus/test_eventbus_sse_poll_interval.py`, `tests/eventbus/test_eventbus_subscribe.py`, `tests/eventbus/test_eventbus_health.py`, `scripts/eventbus/subscribe_route.py`, `docs/24_eventbus/eventbus_03_dlq_operations.md`, `docs/24_eventbus/eventbus_07_configuration-and-operations.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-004 | Required Changes (fourth bullet); Problem (second item); Acceptance Criteria (second bullet) | `tests/eventbus/test_eventbus_sse_poll_interval.py` | 2 | AC-4, AC-5, AC-6 | `tests/eventbus/test_eventbus_sse_poll_interval.py` | Explicit in issue |
| REQ-005 | Required Changes (fifth bullet); Problem (third item) | `tests/eventbus/test_eventbus_sse_poll_interval.py` | 2 | AC-4, AC-5, AC-6 | `tests/eventbus/test_eventbus_sse_poll_interval.py` | Explicit in issue |
| REQ-006 | Required Changes (sixth bullet); Problem (fourth item); `scripts/eventbus/broker.py:119-123` | `tests/eventbus/test_eventbus_sse_poll_interval.py` | 2 | AC-4, AC-5, AC-6 | `tests/eventbus/test_eventbus_sse_poll_interval.py` | Explicit in issue |
| REQ-002 | Required Changes (second, third bullets); Problem (first item); Acceptance Criteria (first bullet) | `tests/eventbus/test_eventbus_subscribe.py` | 3 | AC-2, AC-3, AC-7, AC-8, AC-10 | `tests/eventbus/test_eventbus_subscribe.py` | Explicit in issue |
| REQ-003 | Problem (first item, line 285); coverage baseline missing lines `285-286` at HEAD `3ed3f89d0` | `tests/eventbus/test_eventbus_subscribe.py` | 3 | AC-2, AC-3, AC-7, AC-8, AC-10 | `tests/eventbus/test_eventbus_subscribe.py` | Derived from confirmed evidence |
| REQ-007 | Background correction: coverage baseline lists `:276` as missing, contradicting the Issue's Background claim about line 275 | `tests/eventbus/test_eventbus_subscribe.py` | 3 | AC-2, AC-3, AC-7, AC-8, AC-10 | `tests/eventbus/test_eventbus_subscribe.py` | Derived from confirmed evidence |
| REQ-008 | Required Changes (seventh bullet); Problem (fifth item); Acceptance Criteria (third bullet) | `tests/eventbus/test_eventbus_subscribe.py` | 3 | AC-2, AC-3, AC-7, AC-8, AC-10 | `tests/eventbus/test_eventbus_subscribe.py` | Explicit in issue |
| REQ-010 | Required Changes (eighth bullet); Constraints (third bullet) | `tests/eventbus/test_eventbus_subscribe.py` | 3 | AC-2, AC-3, AC-7, AC-8, AC-10 | `tests/eventbus/test_eventbus_subscribe.py` | Explicit in issue |
| REQ-008 | Required Changes (seventh bullet); Problem (fifth item); Acceptance Criteria (third bullet) | `tests/eventbus/test_eventbus_health.py` | 3 | AC-8 | `tests/eventbus/test_eventbus_health.py` | Explicit in issue |
| REQ-001 | Required Changes (first bullet); Problem (first item); `scripts/eventbus/subscribe_route.py:261-264`; UNK-01 | `scripts/eventbus/subscribe_route.py` | 1, 4, 5 | AC-1 | `tests/eventbus/test_eventbus_subscribe.py`, `tests/eventbus/test_eventbus_sse_poll_interval.py` | Needs confirmation |
| REQ-009 | Documentation Impact; Acceptance Criteria (fourth bullet); Problem (first item, the two document lines) | `docs/24_eventbus/eventbus_03_dlq_operations.md` | 4 | AC-9 | Validation plan row `docs/24_eventbus/...` pair | Explicit in issue |
| REQ-009 | Documentation Impact; Acceptance Criteria (fourth bullet); Problem (first item, the two document lines) | `docs/24_eventbus/eventbus_07_configuration-and-operations.md` | 1, 4 | AC-9 | Validation plan row `docs/24_eventbus/...` pair | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-172029 -->
