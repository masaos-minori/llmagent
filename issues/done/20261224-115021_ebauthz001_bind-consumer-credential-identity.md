# Bind the consumer credential to one consumer identity

## Priority
High

## Summary
One `consumer_token` receives the grants of every `consumer_id` in `consumer_authorization`, so its holder can act as any of them. ADR-013 INV-02 forbids that.

## Background
- `scripts/eventbus/auth.py` expands the whole `consumer_authorization` map into one set of `(consumer_id, topic)` pairs and grants it to the single CONSUMER principal.
- `EventBusConfig` has one `consumer_token`.
- ADR-013 INV-02 says a caller must not act as another `consumer_id`; eventbus_07 says a consumer process needs its own `consumer_token`.
- `config/eventbus.toml` ships `consumer_token = ""`, so nothing is exposed until a real credential and map are configured.
- `tests/eventbus/test_eventbus_subscribe.py` accepts `200` or `403` in `test_subscribe_principal_ownership_validation` and `200` or `409` in `test_subscribe_delivery_verification`, so neither fails on an ownership violation.
- Verified against the working tree on 2026-12-24.

Adversarial verification (2026-12-24):
- Confirmed: `_build_principal_map` grants every configured pair to the one CONSUMER principal; the code comment claiming otherwise is wrong.
- Missed by the Issue: the runtime admin update (`admin_route.py`) builds the same map, so it can add a second consumer while a shared token exists, and `deploy/load_env.sh` enumerates token fields.
- `config/eventbus.toml` ships no token, so no shipped configuration is exposed.

## Problem
With two consumers in the map, either one can subscribe, ACK, or NACK as the other.

## Reason for Change
An invariant of an accepted ADR does not hold, and the tests that name it cannot fail.

## Implementation Intent
Choose between a credential per consumer and a restated invariant, then make code, ADR, documents, and tests agree.

## Target Files or Areas
- `scripts/eventbus/auth.py`
- `scripts/eventbus/config.py`
- `tests/eventbus/test_eventbus_subscribe.py`
- `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md`
- `docs/24_eventbus/eventbus_07_configuration-and-operations.md`

## Required Changes
- Record the owner's choice.
- Implement it, or restate INV-02 and the operator guidance.
- Replace the two permissive assertions with one expected status each.

## Constraints
- Keep observable behavior other than what Required Changes names.

## Acceptance Criteria
- The documented binding rule matches the behavior for two consumers in one map.
- An ownership violation makes a test fail.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
Update the documents that state the changed behavior.

## Out of Scope
- Behavior changes not named in Required Changes.

## Dependencies
N/A: none

## Unresolved Questions
Per-consumer credentials (recommended: it keeps INV-02) or a shared credential with a restated invariant. Needs the owner; an ADR change needs approval.

Decision (2026-12-24): Recommended and adopted for the Plan: per-consumer credentials (`consumer_tokens`), with `consumer_token` allowed only for a single consumer. The ADR-013 text change still needs the owner's explicit approval at implementation time.

## AI Implementation Instruction
Re-verify each cited fact before changing anything. Make the smallest change. Where a decision is listed under Unresolved Questions, record the choice made and why.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-115021
- **Related target files**: `scripts/eventbus/auth.py`, `scripts/eventbus/config.py`, `tests/eventbus/test_eventbus_subscribe.py`, `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md`, `docs/24_eventbus/eventbus_07_configuration-and-operations.md`
