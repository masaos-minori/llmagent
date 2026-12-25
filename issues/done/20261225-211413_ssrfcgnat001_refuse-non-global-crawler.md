# Refuse shared-address-space destinations in the crawler address policy

## Priority
High

## Summary
The crawler accepts addresses in 100.64.0.0/10 as public. Require a globally reachable address.

## Background
`crawler_utils.resolve_and_classify` is the SSRF policy point for page and robots.txt requests. `mcp_servers/address_policy.is_public_address` already requires `is_global`.

## Problem
- `crawler_utils._ip_is_public` only excludes private, loopback, link-local, reserved, multicast and unspecified. Python reports `100.64.0.1.is_private == False` and `is_global == False`.
- Reproduced: `_ip_is_public` returns True for `100.64.0.1`, `100.100.100.200` (a cloud metadata address) and `::ffff:100.64.0.1`.

## Reason for Change
A crawled link or redirect can reach carrier-grade NAT, VPN or metadata addresses that the fail-closed policy is meant to refuse.

## Implementation Intent
Use one public-address predicate. `rag` cannot import `mcp_servers`, so move `is_public_address` to `shared` and use it from both.

## Target Files or Areas
- `scripts/rag/ingestion/crawler_utils.py`
- `scripts/mcp_servers/address_policy.py`
- a new or existing module under `scripts/shared/`
- `tests/rag/ingestion/test_crawler_network_policy.py`
- `tests/mcp_servers/test_address_policy.py`

## Required Changes
- Move the predicate (including the IPv4-mapped unwrap) to `shared`.
- Replace `_ip_is_public` with it.
- Add CGNAT cases for the literal, the mapped form and a resolver answer.

## Constraints
Fail closed: never accept an address that is refused today. The `allowed_private_hosts` allowlist behaviour is unchanged.

## Acceptance Criteria
- `resolve_and_classify` returns None for hosts resolving to `100.64.0.1`, `100.100.100.200`, `::ffff:100.64.0.1`.
- An allowlisted host is still accepted.
- One predicate definition serves both callers (`rg 'is_global|is_private' scripts`).

## Testing Expectations
`uv run pytest tests/rag tests/mcp_servers/test_address_policy.py tests/mcp_servers/test_bounded_fetch.py`, then lint-imports, ruff, mypy, deploy tests if a module is added (`rules/env.md` Architecture).

## Documentation Impact
`docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` already says public addresses only; no change unless the module list needs the new file.

## Out of Scope
- `web_search/search_provider._reject_prohibited_ip_literal`: it has the same gap for IP literals but sits behind a domain allowlist; file separately if wanted.

## Dependencies
N/A: none

## Unresolved Questions
Whether a deployment relies on crawling a 100.64/10 host without listing it in `allowed_private_hosts` (assumed no).

## Verification (20261225)
- Confirmed for the crawler. `web_search/search_provider._reject_prohibited_ip_literal` has the same gap; by the batch instruction it is now in scope.
- On Python 3.14 the existing conditions already delegate IPv4-mapped literals to the wrapped address, so the shared predicate can replace them without accepting anything refused before.

## AI Implementation Instruction
Do not relax any existing condition; add `is_global` to them.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-211413
- **Related target files**: `scripts/rag/ingestion/crawler_utils.py`, `scripts/mcp_servers/address_policy.py`, a new or existing module under `scripts/shared/`, `tests/rag/ingestion/test_crawler_network_policy.py`, `tests/mcp_servers/test_address_policy.py`
