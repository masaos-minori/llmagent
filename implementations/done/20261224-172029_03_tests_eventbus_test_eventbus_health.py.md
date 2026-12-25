## Goal

- Satisfy REQ-008 (the route-opened subscription is released by the generator's own
  teardown, read from broker state, with no test-side `broker.unsubscribe`) for the
  health capacity pin: extend `test_gate_predicate_is_true_for_healthy_and_capacity_only_payloads`
  (`tests/eventbus/test_eventbus_health.py:293`) so a route-opened `/subscribe`
  subscription is asserted released after the stream ends — by the `finally` at
  `scripts/eventbus/subscribe_route.py:292-293`, not by the test's `finally` at
  `tests/eventbus/test_eventbus_health.py:312` (AC-8).

## Verification (adversarial, HEAD `a39a7fd9e`)

- Not implemented upstream: the capacity test still unsubscribes manually at `:312` and
  holds no route-opened release segment. The work below stands.
- Citation drift recorded (upstream refactored `_sse_gen` into `_replay_events` +
  `_live_events` + `_sse_gen`, commits `526bf505d`/`513014bfe`): the generator `finally`
  is now at `scripts/eventbus/subscribe_route.py:292-293`; the per-stream config read
  (`request.app.state.config`) is now at `:272`; the `_fast_sse_poll` autouse fixture is
  now at `tests/eventbus/conftest.py:136-145`; the duplicate-counter pin's manual
  unsubscribe is now at `tests/eventbus/test_eventbus_health.py:391`; the capacity
  assertions span `:308-316`. The file's own citations (`:293`, `:312`, `:16-19` imports)
  still hold.
- Baseline drift: `uv run pytest tests/eventbus -q` now reports 762 passed (was 759 at
  HEAD `3ed3f89d0`); use the re-measured count, not the Plan's.
- Consumer-credential gap found during detailed review (resolved by proceeding with the
  recommended option): the `client` fixture's `EventBusConfig` carries no
  `consumer_tokens`/`consumer_authorization`, and the principal map is built from config
  at startup (`scripts/eventbus/app.py:78`), so the route-opened segment against this
  fixture must inject the credential post-construction and republish the generation with
  `auth.build_and_publish_generation` (an established pattern; the autouse
  `_reset_auth_state` fixture at `tests/eventbus/conftest.py:113-132` restores the
  generation afterwards). A nested `make_eventbus_client` client was rejected: entering
  a second `TestClient(eb_app.app)` reruns the lifespan on the singleton app, replacing
  `app.state`, leaking the outer lifecycle tasks, and double-shutting down — against
  the Design decision to assert inside the existing client context.
- Mutation screen (b) executed 20261225: with the generator `finally` removed from
  `scripts/eventbus/subscribe_route.py:292-293`, this pin failed (the count stayed at
  1); the file was restored byte-identical to HEAD (`git diff` empty).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The owner accepts the Plan's recorded contract decision (literal reading; UNK-01
  recommended option) in Plan Phase 1; the release assertion itself does not depend on
  the decision, but the Plan sequences the decision first.
- The autouse `_fast_sse_poll` fixture (`tests/eventbus/conftest.py:139-148`) holds the
  generator's poll tick at 0.1 s for every test in this package, so a route stream with
  a lowered `sse_idle_timeout` closes in a fraction of a second; the pin adds no sleeps.
- A short `sse_idle_timeout` cannot go through the config constructor's validation
  path; the established pattern is post-construction `object.__setattr__` on the config
  (`tests/eventbus/eventbus_helpers.py:175` and
  `tests/eventbus/test_eventbus_health.py:307`).
- The subscribe route requires a consumer identity with a granted topic; the
  `make_eventbus_client` + `eventbus_auth_headers("consumer")` pattern
  (`tests/eventbus/test_eventbus_sse_poll_interval.py:41-47`) is the precedent, and both
  helpers are already imported in this file
  (`tests/eventbus/test_eventbus_health.py:16-19`). No helper change is needed or
  allowed (`tests/eventbus/eventbus_helpers.py` is not a target row of this Plan).

## Design decisions

- Extend the existing capacity test additively: keep its broker-opened 503 payload
  assertions byte-identical (REQ-010's characterization guard covers the capacity pins)
  and append a route-opened segment that opens a `/subscribe` stream, lets it close on
  the idle deadline, and asserts the registration is gone. The release then
  demonstrably comes from the generator's `finally`, not from the test or the app
  shutdown.
- Assert the release inside the client context while the app is still alive: if the
  registration were only released at app shutdown, the subscriber count read after the
  stream ended would still be 1, so the in-context read is what proves the `finally`
  did the release.
- Credential injection over a nested client (detailed-review decision, see Verification):
  give the running fixture app the `test-consumer` credential via post-construction
  `object.__setattr__` on `consumer_tokens`/`consumer_authorization` plus
  `auth.build_and_publish_generation`, rather than opening the stream on a second
  `make_eventbus_client` client; the generation republish is restored by the package's
  autouse `_reset_auth_state` fixture, and the single-lifespan context keeps the
  in-context release assertion meaningful.

## Alternatives considered

- Replacing the broker-opened subscription with the route-opened stream entirely:
  rejected — asserting 503 while the stream is open needs a concurrent `/health` read
  during an open stream (unproven TestClient interleaving in this repo), and it would
  rewrite a characterization pin; AC-8 requires only the released-after-end assertion,
  which the existing broker-opened segment already covers on the payload side.

## Implementation
### Target file
`tests/eventbus/test_eventbus_health.py`

### Procedure

1. Lower `sse_idle_timeout` on the running app's config (post-construction
   `object.__setattr__`, e.g. 0.2 s) and read the pre-stream
   `eb_app.app.state.broker.subscriber_count()`.
2. Open the route stream the way `tests/eventbus/test_eventbus_sse_poll_interval.py:41-47`
  does — blocking `GET /subscribe?consumer_id=...&topic=test` with
   `eventbus_auth_headers("consumer")` — and let it close on the idle deadline (a few
   tenths of a second on the 0.1 s poll tick).
3. Assert after the stream ends, still inside the client context: the subscriber count
   is back to its pre-stream value, and/or `GET /health` returns 200 with
   `degraded_reasons` not containing `subscribers_at_capacity`.
4. Contain no `broker.unsubscribe` call anywhere in the new segment; leave the existing
   capacity assertions at `tests/eventbus/test_eventbus_health.py:310-316`
   byte-identical.

### Method

- The generator reads its config per stream from `request.app.state.config`
  (`scripts/eventbus/subscribe_route.py:173-174`), so the post-startup
  `object.__setattr__` is seen by the stream; precedent at
  `tests/eventbus/eventbus_helpers.py:175` and
  `tests/eventbus/test_eventbus_health.py:307`.
- Release observables: `subscriber_count()` (`scripts/eventbus/broker.py:128`) and the
  health report's `subscribers_at_capacity` reason (the existing assertion at
  `tests/eventbus/test_eventbus_health.py:315`).
- The release under test is the generator's `finally: broker.unsubscribe(sub)`
  (`scripts/eventbus/subscribe_route.py:302-303`); the Plan's Phase 4 mutation screen
  (b) — remove the `finally`, show this pin fails, revert — proves the assertion is
  sensitive to it.

### Details

- The manual release at `tests/eventbus/test_eventbus_health.py:312` (and the
  duplicate-counter pin's at `:390-391`) is the pattern REQ-008 excludes for route-opened
  subscriptions: the registration the capacity rule bounds must be released by the
  stream itself.
- The new segment reuses the file's existing imports (`eventbus_auth_headers`,
  `make_eventbus_client` at `tests/eventbus/test_eventbus_health.py:16-19`); no new
  fixture and no conftest change.

## Compatibility considerations

N/A: test-only change; no production contract, persistence, or protocol change.

## Security considerations

N/A: no trust-boundary change; the pin uses the existing consumer-identity helper.

## Rollback considerations

N/A: revert the commit — test-only, single commit.

## Validation plan

- `uv run pytest tests/eventbus/test_eventbus_health.py -q` — all pass, including the
  extended capacity test (Plan validation row for this file).
- `uv run pytest tests/eventbus -q -n logical` — no new failure (759 passed baseline at
  HEAD `3ed3f89d0`).
- Characterization guard: the existing capacity payload assertions are byte-identical in
  the Plan's diff (REQ-010); the new segment contains no `broker.unsubscribe` call
  (AC-8).
- Post-change coverage: the release assertion reads state after the `finally` at
  `scripts/eventbus/subscribe_route.py:302-303` has run; the Plan's AC-8 coverage
  evidence records it.

## Completion criteria

- A named pin asserts, from `broker.subscriber_count` or the health report's
  `subscribers_at_capacity`, that a route-opened subscription is gone after the stream
  ends, contains no `broker.unsubscribe` call (AC-8), and the file's tests pass in
  isolation and under `-n logical`.

## Out of Scope

- The duplicate-counter pin's manual unsubscribe at
  `tests/eventbus/test_eventbus_health.py:390-391` — a broker-opened subscription, not a
  route one; REQ-008 does not target it.
- Any change to `tests/eventbus/eventbus_helpers.py` or `tests/eventbus/conftest.py`
  (not target rows of this Plan).
- The overflow and sentinel pins — they belong to the companion rows carried by the
  `scripts/eventbus/subscribe_route.py` procedure document (seq 04).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the route-release segment to the capacity test per Implementation > Procedure/Method/Details | Completed | 20261225 | 20261225 | Credential injection + generation republish added per Verification; mutation screen (b) passed |
| 2 | Confirm the existing capacity payload assertions are byte-identical in the diff (REQ-010) | Completed | 20261225 | 20261225 | git diff shows only the import line, docstring sentence, and the appended segment |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225 | 20261225 | 48 passed in file; 762 passed under `-n logical` (re-measured baseline) |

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
- **Requirement ID**: REQ-008
- **Source issue**: issues/20261224-111438_eventbus001_sse-generator-coverage.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-134115_eventbus001_sse-generator-coverage.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-172029
- **Related target files**: `tests/eventbus/test_eventbus_health.py`