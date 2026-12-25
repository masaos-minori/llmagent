# Refuse IPv6 site-local addresses as non-public

## Priority
Low

## Summary
`is_public_address()` accepts deprecated IPv6 site-local addresses (`fec0::/10`).

## Background
`shared.public_address` is the single public-address rule for `browser_fetch`, the MCP address policy, and the crawler.

## Problem
`Explicit in code`, reproduced on 2026-12-26 on Python 3.14: `is_public_address('fec0::1')` and `('feff::1')` return `True`, because `ipaddress` reports them as global and none of the excluded properties covers `is_site_local`.

## Reason for Change
Site-local space is private to a site (deprecated by RFC 3879); a DNS answer in it passes the SSRF guard on a network that still routes it.

## Implementation Intent
Exclude `is_site_local` for IPv6 addresses in the one shared function.

## Target Files or Areas
- `scripts/shared/public_address.py`
- `tests/shared/`

## Required Changes
- Add a failing test.
- Refuse an IPv6 address whose `is_site_local` is true.

## Constraints
No other address changes classification.

## Acceptance Criteria
- `fec0::/10` addresses are not public.

## Testing Expectations
Public-address, address-policy, web-search, and crawler tests; ruff; mypy.

## Documentation Impact
N/A: documents already say private addresses are refused.

## Out of Scope
Allowlist behavior and DNS pinning.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
One condition in the shared rule; no per-caller checks.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261226-010725
- **Related target files**: `scripts/shared/public_address.py`, `tests/shared/`
