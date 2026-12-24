# Decide the meaning of publish_rate and subscriber_count

## Priority
Medium

## Summary
`publish_rate` is validated but unused, and `subscriber_count` only affects the health report.

## Background
- The eventbus configuration documentation records both as known gaps.

Adversarial verification (2026-12-24):
- Confirmed: `publish_rate` is read and validated in `config.py` and used nowhere; no shipped configuration file sets it.
- Confirmed: `subscriber_count` is used only for the `subscribers_at_capacity` health reason; `/subscribe` accepts further subscribers.
- Unknown configuration keys fail startup, so removing `publish_rate` stops a host whose file still sets it.
- No requirement in ADR-006 asks for a publish rate limit.

## Problem
The keys look like capacity limits and limit nothing.

## Reason for Change
The documentation audit of 2026-12-24 found this gap; it needs an owner decision or a new feature, so it was not fixed with the other findings.

## Implementation Intent
Either enforce a publish rate limit and a subscriber cap, or remove `publish_rate` and rename the health threshold.

## Target Files or Areas
- `scripts/eventbus/config.py`
- `scripts/eventbus/subscribe_route.py`
- `tests/eventbus/test_eventbus_config.py`
- `tests/eventbus/test_eventbus_subscribe.py`
- `docs/24_eventbus/eventbus_07_configuration-and-operations.md`
- `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`

## Required Changes
- Remove `publish_rate`.
- Reject a new subscription with 503 when the active subscriber count has reached `subscriber_count`; a duplicate consumer keeps 409.

## Constraints
- Keep observable behavior other than what Required Changes names.

## Acceptance Criteria
- Each key either limits what its name says or no longer exists.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
Update eventbus_07.

## Out of Scope
- Behavior changes not named in Required Changes.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none. Decision: remove `publish_rate` (no limiter is added), and enforce `subscriber_count` in `/subscribe` with 503 before any offset write, because the health report already treats it as capacity.

## AI Implementation Instruction
Re-verify every unused claim with a repository-wide search, including mock patch strings, before removing anything. Make the smallest change.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-095523
- **Related target files**: `scripts/eventbus/config.py`, `scripts/eventbus/health_route.py`, `docs/24_eventbus/eventbus_07_configuration-and-operations.md`
