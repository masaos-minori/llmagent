# Give eventbus token fields, grant pairs and denials one definition each

## Priority
Medium

## Summary
Remove duplicated authorization definitions in `eventbus` and the unreachable code around them.

## Background
N/A: covered by Summary

## Problem
- The token field names are listed in `config._TOKEN_CONFIG_KEYS` and again in `auth._reject_duplicate_tokens`; a new field added to only one is not checked for duplicates.
- `(consumer_id, topic)` expansion exists in `auth._authorized_pairs`, `config.authorization_baseline_hash` and `authz_ttl.sweep_expired_authorizations`; hash and grants must agree.
- `require_role` and `authorize_consumer_access` repeat four log, audit and raise blocks.
- `resolve_principal` rebuilds a Principal equal to the stored one.
- `attach_request_id_middleware` re-imports `Request` under a misleading noqa and uses `__import__("uuid")`.
- `app.lifespan` warns about a public bind that `EventBusConfig._check_network` already rejects; two `noqa: PLC0415` comments sit on top-level imports.

## Reason for Change
These are security rules; two copies can drift silently.

## Implementation Intent
Own the token field list and the pair expansion in `config.py`, add one denial helper in `auth.py`, and delete the dead code.

## Target Files or Areas
- `scripts/eventbus/auth.py`
- `scripts/eventbus/config.py`
- `scripts/eventbus/authz_ttl.py`
- `scripts/eventbus/app.py`
- `tests/eventbus`

## Required Changes
- One token-field tuple and one pair-expansion function.
- One helper for audit plus 401/403.
- Return the stored Principal.
- Plain `uuid` import, no local `Request` import.
- Remove the unreachable warning branch and the stale noqa comments.

## Constraints
Status codes, detail strings, audit event fields, baseline hash value and ADR-013 invariants are unchanged. `_is_public_host` stays (used by the config check).

## Acceptance Criteria
- Each rule is defined once.
- The baseline hash of a given mapping is unchanged.
- `uv run pytest tests/eventbus` passes without weakening assertions.

## Testing Expectations
`uv run pytest tests/eventbus`, ruff, mypy, lint-imports.

## Documentation Impact
`uv run python tools/generate_reference_table.py --check`; no prose change expected.

## Out of Scope
- Role model and grant semantics.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Behaviour-preserving only.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-211414
- **Related target files**: `scripts/eventbus/auth.py`, `scripts/eventbus/config.py`, `scripts/eventbus/authz_ttl.py`, `scripts/eventbus/app.py`, `tests/eventbus`

## Verification (2026-12-25)
- Confirmed against source: duplicated field list and pair expansion (three sites), four 403 blocks, Principal rebuild, local Request import, unreachable warning (EventBusConfig._check_network raises first).
- Decisions pinned first by `tests/eventbus/test_authz_definitions.py`.
- The 401 paths carry a WWW-Authenticate header and stay outside the helper.
