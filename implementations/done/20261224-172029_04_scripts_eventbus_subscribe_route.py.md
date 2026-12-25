## Goal

- Satisfy REQ-002/REQ-003/REQ-007/REQ-008 (pin the unasserted branches of the SSE
  generator: the active-delivery heartbeat, the overflow disc break, the disconnect
  fallback, the `None` sentinel break, the duplicate-discard release, the teardown
  release, and the malformed-`Last-Event-ID` degradation) and REQ-011 (one contract for
  the deadline semantics in code comment, tests, and docs). The contract-comment
  correction and the dead-assignment removal (`sub._last_activity_time = time.time()`,
  old `:263`) landed upstream in the `526bf505d`/`513014bfe` refactor: the comment now
  lives at `scripts/eventbus/subscribe_route.py:234` and
  `rg -n "_last_activity_time" scripts/` reports no match. The remaining work is the
  companion pins and the validation sequence (Verification section). The generator's
  behavior does not change; only its unasserted branches gain pins.

## Verification (adversarial, HEAD `a39a7fd9e`)

- Procedure steps 1-2 already landed upstream: the refactor split `_sse_gen` into
  `_replay_events` + `_live_events` + `_sse_gen`; the contract comment now sits at
  `scripts/eventbus/subscribe_route.py:234` ("Only events count as activity: a
  heartbeat does not extend the idle timeout" — the recorded literal contract), and the
  dead assignment is gone (`rg -n "_last_activity_time" scripts/` → no match). No
  production edit remains for this row.
- The design-decision rewrite of the heartbeat test also landed upstream, in corrected
  form: `test_subscribe_heartbeat_does_not_extend_idle_timeout`
  (`tests/eventbus/test_eventbus_subscribe.py:230-267`) observes `": heartbeat"` frames
  on the wire (`:266`) and asserts the stream still closes on the idle deadline — the
  literal contract. AC-2's negative condition (no test claims heartbeats extend the
  window while asserting a bare elapsed bound) is satisfied. This document's original
  first Design-decision bullet ("stays open past the idle deadline") stated the
  keep-alive reading the Plan rejected and is superseded (see Design decisions).
- Citation drift recorded (old `3ed3f89d0` → current `a39a7fd9e`): contract comment
  `:261-262` → `:234`; dead assignment `:263` → gone; idle-phase heartbeat yield →
  `:229-232` (covered) + active-delivery heartbeat `:255-257` (missing); disconnect
  fallback `:285-286` → `:222-223` (missing 223); overflow disc break → `:219-220`
  (missing 220); sentinel break `:296-297` → `:244-245` (missing 245); duplicate
  discard `:300-303` → `:246-247` (missing 247); `finally` `:302-303` → `:292-293`
  (covered); `config.py:357` → `:231` (idle < 1.0) and `:237` (idle <= heartbeat
  cross-field); `broker.py:119-125` → `:118-123` (`shutdown`), `:125-127`
  (`subscriber_count`), `:152-154` (`overflow_disconnect_count`); conftest
  `_fast_sse_poll` `:139-148` → `:135-145`; eventbus baseline grew 759 → 762 passed.
- Baseline: `uv run pytest tests/eventbus -q` = 762 passed at HEAD `a39a7fd9e`.
- AC-11 coverage state (measured 20261225 at HEAD `a39a7fd9e`): missing lines for
  `scripts/eventbus/subscribe_route.py` are `75-77`, `158`, `220`, `223`, `245`,
  `247`, `256-257`, `322` (11 missing of 144 stmts, 92%; `term` reports each
  multi-line statement by its first line, so the no-topics fallback `return` is one
  missing line). The five live-branch
  pins remove `220`, `223`, `245`, `247`, `256-257`; the malformed-header pin removes
  `75-77`; the remainder is the defensive pair `158` (no-topics replay fallback) and
  `322` (403 no topics granted) — both unreachable through the public route (past the
  auth dependencies the handler's topic list is always the non-empty granted
  intersection: `scripts/eventbus/auth.py:367` rejects a principal without grants or a
  consumer without topics, and `:437` `effective_topics` returns the requested or
  granted list, never empty) — which stay in the missing set with this reason recorded,
  meeting AC-11's <= 3 target.
- All remaining doc 04 pins landed and pass: `test_malformed_last_event_id_header_degrades_to_zero`,
  `test_sse_generator_releases_registration_when_broker_sentinel_arrives`,
  `test_overflow_break_releases_registration`,
  `test_replayed_event_pushed_to_live_queue_is_discarded_once`,
  `test_teardown_releases_registration_on_idle_sentinel_and_drain_ends`,
  `test_disconnect_fallback_breaks_on_poll_tick` (all in
  `tests/eventbus/test_eventbus_subscribe.py`) plus `test_traffic_slides_the_idle_deadline`
  and `test_active_delivery_heartbeat_frame_precedes_the_last_event` (in
  `tests/eventbus/test_eventbus_sse_poll_interval.py`).
- Sentinel-pin mechanism refinement (supersedes the Assumptions bullet below): TestClient
  buffers the whole response body before `resp.status_code` is readable (probe-verified), so a
  mid-stream trigger from the reading thread is impossible. The pin uses a helper thread that
  polls `broker.subscriber_count() > 0` (3 s budget) and then calls `broker.shutdown()`; the
  handler registers the subscriber before `StreamingResponse` returns
  (`scripts/eventbus/subscribe_route.py:351`), so the shutdown always lands after registration.
  The test passes in ~1 s.
- UNK-02 resolved as recorded: the TestClient transport never surfaces an ASGI disconnect (the
  generator's own comment at `:202-205` documents this; the landed idle pin relies on the
  timeout fallback for the same reason). The pin patches `Request.is_disconnected` to True; the
  branch under test is still the generator's, and the release is asserted from broker state.
  The limitation is recorded in the pin's docstring.
- UNK-03 attribution design: both heartbeat yields emit the same `": heartbeat"` frame from the
  same clock, so a lone post-event frame cannot attribute the yield. The active-delivery pin
  bursts 10 events at 0.02 s spacing against the 0.05 s tick, keeping the broker queue
  non-empty for the whole burst so the idle-phase yield is unreachable mid-burst; every
  `": heartbeat"` frame between the first and last event frame can then only come from the
  active-delivery yield. A publish before `broker.subscribe` fans out to zero subscribers and
  is lost (measured: delivered count 0 for the first put), so both traffic pins wait for
  registration via `broker.subscriber_count()` before publishing.
- Measured results: the six new `test_eventbus_subscribe.py` pins pass in 2.56 s in isolation;
  the `test_eventbus_sse_poll_interval.py` file (4 tests incl. the two new pins) passes in
  3.06 s. The two new timing pins passed a 3-pass flaky screen (`-p no:randomly`, 3/3). Full
  suite: 770 passed under `-n logical` (762 baseline + 8 new pins; the doc 03 capacity pin
  extends an existing test, no count change).
  `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`: clean. ruff
  format/check clean after `--fix` + reformat of the two test files.
- Coverage at the Plan's baseline command (`uv run pytest tests/eventbus
  --cov=eventbus.subscribe_route --cov-report=term-missing -q`): 99%, missing lines `158, 322`
  only — the recorded defensive-unreachable pair (Details). `75-77` left the missing set via
  the malformed-header pin; `245` left via the sentinel pin. AC-11 target (<= 3) met exactly.
- Mutation screens all executed and reverted (`git diff scripts/eventbus/subscribe_route.py`
  empty afterwards): (a)-1 idle-phase heartbeat yield removed → the landed heartbeat pin
  `test_subscribe_heartbeat_does_not_extend_idle_timeout` fails; (a)-2 active-delivery heartbeat
  yield removed → `test_active_delivery_heartbeat_frame_precedes_the_last_event` fails (the
  attribution design holds); (c) overflow disc break removed → the overflow pin fails; (d)
  sentinel break removed → the sentinel pin fails. Screen (b) (`finally` removal → the seq 03
  health capacity pin fails) is recorded in the doc 03 Verification. Note: screen (c) fails via
  `asyncio.InvalidStateError` at `get_task.result()` rather than a clean stream overrun — the
  mutation's `pass` breaks the asyncio task bookkeeping — but the screen's purpose (the pin
  detects the removal) is satisfied.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The Plan's recorded contract decision (UNK-01, literal reading: only real events
  extend the idle window; heartbeat frames keep the connection alive through proxies
  but do not extend the deadline; the old `:263` reset was a bug) stands. The comment
  correction and the pins encode this contract; if the maintainer decision recorded in
  the Plan Phase 1 changes, this document's Details and the companion test bodies
  follow the decision, not this text.
- Companion rows 1 (`tests/eventbus/test_eventbus_sse_poll_interval.py`) and 2
  (`tests/eventbus/test_eventbus_subscribe.py`) are covered by this document's
  `### Companion test files` section and get no documents of their own (SKILL.md
  companion rule; `tools/check_plan_target_rows.py` classified them as companions).
- The overflow pin uses a direct broker-level overflow (shrink the registered
  subscriber's queue `maxsize` after the route stream started), because the
  TestClient-driven interleaving for a route-level overflow is not proven in this repo;
  the Plan's Required Changes name the branch behavior, not the trigger path (UNK-02).
- The sentinel pin triggers `broker.shutdown()` (which puts `None` on every queue,
  `scripts/eventbus/broker.py:118-123`) inside the open-stream context so the assertion
  runs while the app is alive (the poll-interval test's existing
  `with make_eventbus_client(...)` pattern,
  `tests/eventbus/test_eventbus_sse_poll_interval.py:41-47`). Refined at implementation:
  the trigger runs on a helper thread (TestClient buffers the body before the reader can
  act); see the Verification refinement bullet.
- The health capacity pin (REQ-008's other half) is carried by the
  `tests/eventbus/test_eventbus_health.py` procedure document (seq 03); this document's
  companion pins assert the generator-side release without a manual `broker.unsubscribe`.

## Design decisions

- The recorded contract is the Plan's UNK-01 literal reading: only real events extend
  the idle window; heartbeat frames keep the connection alive through proxies but do
  not extend the deadline (`scripts/eventbus/subscribe_route.py:234` states it; the
  constructor guards at `scripts/eventbus/config.py:231` and `:237` keep the two values
  apart). The heartbeat positive pin this document originally planned — a quiet stream
  with heartbeat configured that "stays open past the idle deadline" — stated the
  keep-alive reading the Plan rejected and is superseded: upstream already landed
  `test_subscribe_heartbeat_does_not_extend_idle_timeout`
  (`tests/eventbus/test_eventbus_subscribe.py:230-267`), which observes `": heartbeat"`
  frames on the wire and asserts the stream still closes on the idle deadline.
- The remaining companion pins assert the contract's other half and the unpinned
  branches: the active-delivery heartbeat plus the traffic-slides-the-deadline pin
  (Plan REQ-003/UNK-03), the overflow, sentinel, duplicate-discard, teardown-release,
  and disconnect-fallback branches, and the malformed-`Last-Event-ID` degradation that
  removes the last removable missing lines (AC-11 allowance in Details).
- Assert frames through the raw `client.stream("GET", "/subscribe", ...)` path used by
  the existing helpers; `make_eventbus_client` + `eventbus_auth_headers("consumer")`
  (`tests/eventbus/test_eventbus_sse_poll_interval.py:41-47` is the precedent) — no new
  fixture in this file, no helper change.
- Keep the heartbeat interval and idle timeout values short but mutually valid on the
  wire (e.g. heartbeat 0.1 s, idle 0.5 s as the landed test already uses), so the 0.1 s
  autouse poll tick (`tests/eventbus/conftest.py:135-145`) closes the stream promptly
  after the deadline passes; no sleeps beyond what the existing tests already use.
- The disconnect pin drives `sub.disconnect` from the broker object the route itself
  registered (looked up via `broker.subscriber_count()` state or the broker's
  `_subscribers` list — `scripts/eventbus/broker.py:57`, no public `subscribers()`
  accessor), never by constructing a `_Subscriber` in the test; the fallback branch is
  then provably the generator's, not a test artifact.

## Alternatives considered

- Pinning the branches by monkeypatching `_sse_gen` internals (queue, heartbeat flag):
  rejected — the branches must be pinned through the public stream so the wire contract
  and the teardown are what the tests observe; internal monkeypatching would pin the
  mock, not the generator.
- One mega-test for all five branches: rejected — the Plan's Required Changes and the
  existing file style pin one branch per test name; a mega-test would make a mutation in
  any branch ambiguous to localize.
- Direct-call unit pins for the two defensive branches (`_read_replay_batch` with an
  empty topic list; the handler's 403 no-topics path): rejected — a direct-call pin
  would cover code no live path executes, and the Plan's assumption drives the HTTP
  route; both branches stay in the missing set with the reason recorded (Details).

## Implementation
### Target file
`scripts/eventbus/subscribe_route.py`

### Procedure

1. Contract comment — landed upstream, no edit: the comment at
   `scripts/eventbus/subscribe_route.py:234` states the recorded contract ("Only events
   count as activity: a heartbeat does not extend the idle timeout"); the constructor
   guards at `scripts/eventbus/config.py:231` (`sse_idle_timeout >= 1.0`) and `:237`
   (`sse_idle_timeout > sse_heartbeat_interval`) are what keep the two apart.
2. Dead assignment — landed upstream, no edit: `rg -n "_last_activity_time" scripts/`
   reports no match (the old `:263` `sub._last_activity_time = time.time()` is gone;
   the name is never read anywhere).
3. Leave every generator control-flow statement unchanged: the disc break `:219-220`,
   the disconnect fallback `:222-223`, the idle-phase heartbeat yield `:229-232`, the
   literal-contract comment `:234`, the idle break `:235-241`, the sentinel break
   `:244-245`, the duplicate discard `:246-247`, the active-delivery yield `:250`, the
   `last_event_time` update `:252`, the active-delivery heartbeat `:255-257`, and the
   `finally` `:292-293`. This row is comment + dead-code removal only (both landed);
   behavior is frozen.
4. The companion pins (below) are the implementation of REQ-002/003/007/008's test half
   against this file's generator; no production edit accompanies them.

### Method

- The comment correction and the removal are text-level edits; the generator's AST and
  control flow stay identical. `test_production_poll_interval_defaults_to_one_second`
  (`tests/eventbus/test_eventbus_sse_poll_interval.py:13-28`) parses this module's AST,
  so it also guards that the removal changed nothing structural.
- The pins run the real generator through a route-opened stream: the autouse
  `_fast_sse_poll` fixture (`tests/eventbus/conftest.py:135-145`) holds the tick at
  0.1 s, so deadlines and sentinels resolve in a fraction of a second with no sleeps.

### Details

- Contract to encode (Plan Phase 1, UNK-01 literal reading): `sse_heartbeat_interval`
  keeps the connection alive through proxies; the idle deadline (`sse_idle_timeout`)
  extends only on real traffic; the constructor (`scripts/eventbus/config.py:231`,
  `:237`) validates the two apart so a misconfigured pair fails at startup, not
  mid-stream.
- Branch map at HEAD `a39a7fd9e` (post-refactor, verified by `rg -n` at memo3
  execution):
  - idle-phase heartbeat yield `:229-232` — covered upstream by
    `test_subscribe_heartbeat_does_not_extend_idle_timeout` (frame observed, deadline
    not extended);
  - literal-contract comment `:234` — landed;
  - idle break `:235-241` — covered upstream (same pin);
  - disc break `:219-220` — broker-detected overflow (companion pin: overflow);
  - disconnect fallback `:222-223` — UNK-02: prototype the drive; if the TestClient
    close does not reach `request.is_disconnected()`, monkeypatch the request's
    disconnect signal and record the mechanism in the pin's docstring as an ASGI-level
    limitation;
  - sentinel break `:244-245` — `broker.shutdown()` inside the open-stream context
    (companion pin: sentinel);
  - duplicate-discard release `:246-247` — an event both replayed and pushed through
    the live queue (companion pin: duplicate; the threading precedent is
    `test_events_published_during_replay_are_delivered_exactly_once`,
    `tests/eventbus/test_eventbus_subscribe.py:511`);
  - active-delivery yield `:250` and `last_event_time` update `:252` — covered upstream
    (replay-during-live pin, same precedent);
  - active-delivery heartbeat `:255-257` — UNK-03: sub-second intervals on the 0.1 s
    tick, frames-not-elapsed assertions, three-pass flaky screen; scoped exclusion with
    this reason if the pin proves flaky (companion pin: active heartbeat + traffic
    slide);
  - `finally` teardown `:292-293` — covered by every stream end; asserted from broker
    state by the companion teardown pin and the seq 03 health capacity pin;
  - `_parse_last_event_id` ValueError branch `:75-77` — malformed-`Last-Event-ID`
    route pin (degrades to offset-resume; companion pin);
  - no-topics replay fallback `:158` and 403 no-topics-granted `:321-322` — defensive
    branches unreachable through the public route: past the auth dependencies
    (`scripts/eventbus/auth.py:367` rejects a principal without grants or a consumer
    without topics; `:437` `effective_topics` returns the requested or granted list,
    never empty) the handler's topic list is always non-empty, so neither branch
    executes; both stay in the missing set with this reason recorded (AC-11 allowance).
- The `time` import stays: the generator still calls `time.time()` for the heartbeat and
  idle bookkeeping (`:199`, `:207`, `:225`, `:252`, `:254`); only the old `:263`
  assignment (landed removal) went.

### Companion test files

- `tests/eventbus/test_eventbus_sse_poll_interval.py`
  - Procedure: add the traffic-slides-the-deadline pin (publish event one, let the
    heartbeat interval elapse inside the idle window, publish event two from a
    background thread, assert the close reflects the slid deadline with wide margins)
    and the active-delivery heartbeat pin (the second frame is followed by a
    `: heartbeat` comment in the same stream; UNK-03 frames-not-elapsed assertions
    where possible). The file's existing characterization — the 1 s-default AST pin
    (`:13-28`) and the idle-disconnect pin (`:31-51`) — stays untouched. No new
    fixture; reuse `make_eventbus_client` + `eventbus_auth_headers` and the file's
    existing `client.stream` pattern.
  - Validation: `uv run pytest tests/eventbus/test_eventbus_sse_poll_interval.py -q`;
    then `uv run pytest tests/eventbus -q -n logical` (762 passed baseline at HEAD
    `a39a7fd9e`).
- `tests/eventbus/test_eventbus_subscribe.py`
  - Procedure: add pins for the overflow break (direct broker overflow via a shrunken
    queue after the stream starts; assert `overflow_disconnect_count()` moved and
    `subscriber_count()` returned to baseline), the sentinel break (`broker.shutdown()`
    inside the open-stream context; the stream ends with no later event frame), the
    duplicate-discard release (an event both replayed and pushed; exactly one frame for
    its seq), the `finally` teardown release (`subscriber_count()` returns to its
    pre-stream value after streams that ended on the idle deadline, on the sentinel, and
    on an exception; no `broker.unsubscribe` in the new segments), the disconnect
    fallback (UNK-02 mechanism, asserted from broker state), and the malformed
    `Last-Event-ID` pin (a non-numeric header degrades to offset-resume: stream 200, no
    412; next to the T-8/T-9/T-10 boundary pins at `:352-406`). The landed heartbeat
    pin (`:230-267`) and `test_sse_idle_timeout_loaded_from_config` (`:270`) stay as
    the constructor-guard characterization.
  - Validation: `uv run pytest tests/eventbus/test_eventbus_subscribe.py -q`; then
    `uv run pytest tests/eventbus -q -n logical`; then the Plan's mutation screens
    (a)-(d) in Plan Phase 4 and the coverage check for `scripts/eventbus/subscribe_route.py`
    (target: <= 3 missing lines; allowance after the pins: `158` and `322` may remain —
    the defensive unreachable pair in Details; `75-77` leaves the missing set via the
    malformed-header pin).

## Compatibility considerations

- The dead-assignment removal and comment correction change no runtime behavior: the
  generator's control flow, the wire contract (`: heartbeat` frames, JSON lines), and the
  config validation are unchanged. The contract the comment now states is the contract
  the constructor already enforces (`scripts/eventbus/config.py:231`, `:237`).

## Security considerations

N/A: no trust-boundary change; the pins use the existing consumer-identity helper and the
existing auth header pattern.

## Rollback considerations

- The landed comment/assignment correction is a single revert of its upstream commit;
  the companion pins are additive tests, so a revert of the test half alone leaves the
  production file consistent. No persistence, protocol, or config migration is involved.

## Validation plan

- `uv run pytest tests/eventbus/test_eventbus_sse_poll_interval.py tests/eventbus/test_eventbus_subscribe.py tests/eventbus/test_eventbus_health.py -q` — all pass.
- `uv run pytest tests/eventbus -q -n logical` — 762 passed baseline, no new failure.
- `uv run pytest tests/eventbus --cov=eventbus.subscribe_route --cov-report=term-missing -q` — missing lines for `scripts/eventbus/subscribe_route.py` <= 3; after the pins the missing set is `158` and `322` only (the defensive unreachable pair, Details). MEASURED_AT_IMPLEMENTATION
- Mutation screens (Plan Phase 4): (a) remove a heartbeat `yield` frame -> the landed heartbeat pin or the active-heartbeat companion pin fails (one screen per yield); (b) remove the `finally` -> the seq 03 release pin fails; (c) remove the overflow break -> the overflow pin fails; (d) remove the sentinel break -> the sentinel pin fails. Each screen is reverted after the run.
- Contract consistency: the corrected comment at `:234`, the two doc sentences (seq 05/06 documents), and the pin names state one contract; the doc checker validates the two doc files.

## Completion criteria

- The comment at `scripts/eventbus/subscribe_route.py:234` states the recorded contract;
  the dead assignment is gone; `rg "_last_activity_time" scripts/` returns nothing
  (verified landed at memo3 execution).
- Companion pins for the active-delivery heartbeat, overflow break, sentinel break,
  duplicate-discard release, `finally` teardown release, disconnect fallback, and
  malformed `Last-Event-ID` pass in isolation and under `-n logical`; the idle-phase
  heartbeat pin is landed upstream.
- Coverage of `scripts/eventbus/subscribe_route.py` shows <= 3 missing lines at the
  Plan's baseline command (allowance: `158`, `322`).

## Out of Scope

- Any generator behavior change: the branches keep their current semantics (Goal bullet).
- The two `docs/24_eventbus/` sentences — carried by the seq 05 and seq 06 documents.
- The health capacity pin — carried by the seq 03 document.
- Config validation changes (`scripts/eventbus/config.py` is not a target row).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Correct the contract comment at `:261-262` and remove the dead assignment at `:263` | Completed | — | 20261225 | Landed upstream (`526bf505d`/`513014bfe` refactor): comment at `:234`, `rg "_last_activity_time" scripts/` empty; verified at memo3 execution |
| 2 | Add the companion pins per `### Companion test files` (both test files) | Completed | 20261225 | 20261225 | Heartbeat positive pin landed upstream; 8 pins landed (6 in test_eventbus_subscribe.py, 2 in test_eventbus_sse_poll_interval.py); Verification records mechanisms and measured results |
| 3 | Run the validation sequence (`rules/toolchain.md`) incl. coverage and mutation screens | Completed | 20261225 | 20261225 | 770 passed `-n logical`; coverage 99% (missing `158, 322`); mutation screens (a)-1/(a)-2/(c)/(d) failed the pins as designed and were reverted; mypy/ruff clean |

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
- **Requirement ID**: REQ-002
- **Source issue**: issues/20261224-111438_eventbus001_sse-generator-coverage.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-134115_eventbus001_sse-generator-coverage.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-172029
- **Related target files**: `scripts/eventbus/subscribe_route.py`, `tests/eventbus/test_eventbus_sse_poll_interval.py`, `tests/eventbus/test_eventbus_subscribe.py`