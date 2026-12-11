## Goal
Pin the approved ADR-013 Decision Detail 19 end-to-end in the TTL test module (`REQ-003`): an expired grant stays effective through the authorization path after a failed sweep cycle, the next successful cycle revokes it with exactly one `target="ttl_expiry"` audit record, and no bearer token or secret appears in captured logs (`REQ-004` verifies the tests run against unchanged runtime code).

## Scope
**Release unit**: N/A: not part of a release unit

Test-only addition (Plan Phase 3). It lands after the ADR amendment of `implementations/20261211-091833_01_docs_10_adr_adr_02_04_013_eventbus-authentication-authorization.md.md` so the new test docstrings can cite Decision Detail 19 as an approved contract.

## Assumptions
- Evidence verified at the Plan's `Evidence revision` `e0993f03d6b0dd8488dc510afa5ba502f96147c3`; the cited anchors are current: `tests/eventbus/test_authz_generation_ttl.py:217-251` (`test_failed_rebuild_keeps_generation_unchanged` proves generation identity but never uses the expired grant through the authorization path), the `_build_principal_map` monkeypatch pattern at `:237-241`, and the fixtures `gen_client`, `injectable_clock`, and the `patch("eventbus.authz_ttl.log_authorization_change")` audit-capture pattern at `:134`, `:167`, `:205`.
- The consumer-request pattern to exercise the authorization path is the ACK route used by `tests/eventbus/test_eventbus_consumer_authorization.py::TestConsumerPrincipalBinding` (`:186-193`): publish with the publisher token, then `POST /events/{event_id}/ack` with `consumer_id` and the consumer token; authorization runs before existence checks (the `403` assertions there prove it).
- Race/abort behavior is already pinned (`TestAdminSweepRace`, `test_sweep_aborts_on_concurrent_generation_bump` at `:172-216`) and is not duplicated.

## Design decisions
- New class `TestExpiredGrantUnderSweepFailure` (new) exercises only the unproven path — grant usage through the authorization route across a failed then successful cycle — reusing the existing fixtures, so the suite keeps one owner per behavior.
- Tests reference ADR-013 Decision Detail 19 in their docstrings (Plan Design "test-first contracts"): a future policy change must amend the ADR and these pins together.
- Failure injection reuses the module's established `monkeypatch.setattr("eventbus.authz_ttl._build_principal_map", _boom)` pattern with `ValueError`, and the injectable clock (no wall-clock sleeps), so tests stay deterministic under `pytest -n logical`.

## Alternatives considered
- Assert only the generation identity (existing `test_failed_rebuild_keeps_generation_unchanged`): rejected — it never proves the expired grant stays usable through a consumer request, which is the approved rule's observable half.
- Request-time expiry assertions against a live clock: rejected (Plan Design alternative B, rejected for the ADR) — the tests pin snapshot-based behavior via the injectable clock instead.

## Implementation
### Target file
`tests/eventbus/test_authz_generation_ttl.py`

### Procedure
1. Add class `TestExpiredGrantUnderSweepFailure` (new) with the failure-window test (a): grant `{"c1": ["ttl-topic"]}` with `ttl_seconds=3600` via `post_topics_authorization` (existing helper, `ADMIN_AUTH` headers), publish an event on `ttl-topic`, advance the injectable clock past expiry, force the next cycle to fail by monkeypatching `eventbus.authz_ttl._build_principal_map` to raise (`ValueError`, the `:237-241` pattern), run `sweep_expired_authorizations(gen_client.app, clock)` inside `pytest.raises`, then issue the ACK request for `consumer_id="c1"` on the published event with the consumer token and assert HTTP 200 with the same in-force generation (`current_generation() is granted`, mirroring `:244-251`). Docstring cites Decision Detail 19.
2. In the same test (or a second test in the class), restore the writer, advance the clock, run a successful cycle with `patch("eventbus.authz_ttl.log_authorization_change")` as `mock_log`, and assert: the same ACK request for the pair is now 403, the pair is gone from the new generation's grants (the `:126-142` pattern), and exactly one audit call carries `target="ttl_expiry"` with both generation fields. Docstring cites Decision Detail 19 and INV-05.
3. Add the no-credential-leak assertion (b): from the audit-call capture and the test-captured log output, assert no bearer token value from `TEST_TOKENS` (module import at `:31`, `CONSUMER_TOKEN`) appears in any audit `detail` or captured text.

### Method
Additive test class only; existing tests, fixtures, and helpers unchanged. All assertions deterministic: injected clock, monkeypatched failure, `mock_log.call_args_list` inspection, no sleeps or timing assumptions.

### Details
- The 403 after revocation proves the authorization path, not just the snapshot map: it complements the existing grant-map assertions.
- The failed cycle in test (a) raises through `sweep_expired_authorizations` (the module's call surface at `:242-243`); do not route the failure through the lifespan task — the health-tier half lives in `tests/eventbus/test_eventbus_health.py` (seq 04 document).
- REQ-004 is verified by execution context, not this file: `git diff` must show no change under `scripts/` (Plan Phase 5).

## Compatibility considerations
- No overlap with `tests/eventbus/test_admin_topics_authorization.py` (TTL validation/publish-order coverage, Plan Reference Files) and no duplication of `TestAdminSweepRace` / `test_sweep_aborts_on_concurrent_generation_bump`.
- Test-only change: no exported symbols, so the generated reference and manifests are unaffected.

## Security considerations
- The tests actively assert INV-05 (no bearer token or secret in audit records or captured output), so a future leak in the TTL audit path fails this file.
- Pinning the bounded fail-open makes the approved window explicit and test-guarded; any widening of the window (e.g., never revoking) fails test (b)'s 403 assertion.

## Rollback considerations
- Revert the commit removes the new class entirely; no existing test is modified, so no partial-state risk.

## Validation plan
| Command | Expected outcome |
|---|---|
| `uv run pytest tests/eventbus/test_authz_generation_ttl.py -q` | Failure-window grant stays effective (200); next cycle revokes (403) with one `ttl_expiry` audit record; no token value in captured logs |
| `uv run pytest tests/eventbus -q` | Green; no existing TTL test changes behavior |
| `uv run ruff format --check tests/eventbus/test_authz_generation_ttl.py` and `uv run ruff check` (same file) | Exit 0 |
| `git diff scripts/` (after implementation) | Empty (REQ-004) |
| `uv run python tools/run_validation_gates.py` (after `git add -N` for new files) | Applicable gates Pass |

## Completion criteria
- `AC-3`: a failed cycle after expiry keeps the expired grant effective (request 200, generation unchanged); the next successful cycle revokes it (request denied) with exactly one `target="ttl_expiry"` audit record; no bearer token or secret appears in audit records or captured output.
- New test docstrings cite Decision Detail 19; `scripts/` stays byte-identical (`AC-2`).

## Out of Scope
- The health-tier `readiness` and no-secret-in-body assertions (seq 04 document).
- The ADR and health page wording (seq 01 and seq 02 documents).
- Any change to `scripts/eventbus/auth.py`, `scripts/eventbus/authz_ttl.py`, or `scripts/eventbus/health_route.py` (read-only).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `TestExpiredGrantUnderSweepFailure` (new) per Procedure 1-3 | Completed | 20261211-110244 | 20261211-110343 | Docstrings cite Decision Detail 19 class + 2 tests added; ADR matrix row restored to exact node citation after class landed |
| 2 | Run the Validation plan batteries | Completed | 20261211-110343 | 20261211-110349 | target battery 128 passed; ruff format/check+mypy exit 0; no scripts/ change from this procedure (dlq.py diff is evbc001's); gates Pass; full suite at plan-batch end |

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
- **Requirement ID**: `REQ-003` (end-to-end sweep-failure pins) and `REQ-004` (no runtime change, verified against these tests)
- **Source issue**: `issues/20261209-110029_evbc002_authz-ttl-readiness-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-080147_evbc002_authz-ttl-readiness-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-091833
- **Related target files**: `tests/eventbus/test_authz_generation_ttl.py`
