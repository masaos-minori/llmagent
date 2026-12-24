# Count publish and ACK events and expose EventBus metrics

## Priority
Low

## Summary
Publish, ACK, NACK, and DLQ promotion are not counted, and no `/metrics` endpoint exposes the counters.

## Background
- ADR-006 records this as a known gap.

Adversarial verification (2026-12-24):
- Confirmed: the failure, outbox, contention, and slow-consumer metrics exist in the default `prometheus_client` registry, and no route exposes them.
- Confirmed: publish, ACK, NACK, and DLQ promotion have no counter.
- No scraper configuration exists in this repository; the endpoint is useful only to a deployment that adds one. The priority stays Low.
- A new protected route must appear in the ADR-013 role table and in the authorization tests.

## Problem
The counters that exist cannot be scraped.

## Reason for Change
The documentation audit of 2026-12-24 found this gap; it needs an owner decision or a new feature, so it was not fixed with the other findings.

## Implementation Intent
Add the missing counters and an authenticated `/metrics` route.

## Target Files or Areas
- `scripts/eventbus/health_route.py`
- `scripts/eventbus/publish_route.py`
- `scripts/eventbus/ack_route.py`
- `tests/eventbus/test_eventbus_auth.py`
- `tests/eventbus/test_eventbus_health.py`
- `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`
- `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md`
- `docs/24_eventbus/eventbus_07_configuration-and-operations.md`

## Required Changes
- Count publish, ACK, NACK, and DLQ promotion.
- Add `GET /metrics` returning the Prometheus text format to the Monitoring role only.

## Constraints
- Keep observable behavior other than what Required Changes names.

## Acceptance Criteria
- The route returns the counters to an authorized caller only.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
Update ADR-006 and the eventbus docs.

## Out of Scope
- Behavior changes not named in Required Changes.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none. Decision: add the four counters and `GET /metrics` with the Monitoring role, the same policy as `/health`.

## AI Implementation Instruction
Re-verify every unused claim with a repository-wide search, including mock patch strings, before removing anything. Make the smallest change.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-095524
- **Related target files**: `scripts/eventbus/app.py`, `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`
