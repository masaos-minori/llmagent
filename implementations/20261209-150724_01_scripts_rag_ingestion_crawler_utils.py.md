## Goal

Give `scripts/rag/ingestion/crawler_utils.py` the single address-policy point for the crawler: the explicit private-host allowlist check and one resolve-classify-pin helper that returns the validated address (REQ-002, block loopback/RFC1918/link-local/IPv6 ULA/metadata destinations unless explicitly allowlisted and pin the validated address).

## Scope
**Release unit**: network policy core and its application

- Owns the policy decision and the helper only; applying it at the request boundary is the fetcher row.
- Documentation row and test rows are covered elsewhere in this Plan.

## Assumptions

- `pyproject.toml` sets `requires-python = ">=3.13"`, so `ipaddress` treats `fc00::/7` (IPv6 ULA) as private; no classification code is added for ULA (Plan Background correction).
- Metadata destinations are already covered by `is_link_local` in `_ip_is_public`, pinned in `tests/rag/ingestion/test_crawler_redirects.py`.
- The allowlist values are operator decisions outside this Plan; the mechanism default is empty.

## Design decisions

- D1: this module's helper is the only place an address is judged; consumers call it instead of re-checking.
- The allowlist check runs before classification and matches only an exactly configured host, so an unset or empty allowlist keeps the fail-closed behavior (D3).
- The helper returns the validated address so the caller can pin the connection; the boolean `host_is_public` stays as the existing public contract.

## Alternatives considered

- Duplicating the checks in `scripts/rag/ingestion/http_fetcher.py` and `scripts/rag/ingestion/robots.py` — rejected by D1, duplication is what produced the robots bypass gap.
- An in-code constant allowlist — rejected by the issue's Constraints, which require explicit configuration.

## Implementation
### Target file
`scripts/rag/ingestion/crawler_utils.py`

### Procedure
- Add `resolve_and_classify()` (new): resolve the host once, apply `_ip_is_public` to every answer, and return the first validated address; return `None` when the lookup fails or the answer set is empty (fail closed).
- Add `host_is_allowlisted()` (new): exact membership test against the configured `allowed_private_hosts` (new) value.
- Keep `host_is_public()` as a thin boolean wrapper over the helper so its existing pins stay green.

### Method
- Reuse the running event loop's asynchronous resolver already used by `host_is_public`; keep the scope-id (`%`) strip on IPv6 answers.
- When the host is allowlisted, return the resolved address without classifying it; otherwise classify every answer and refuse on any non-public one.

### Details
- Preserve the current fail-closed outcomes: lookup failure, and an empty answer set both refuse.
- Keep `logger.debug` on a failed lookup; the refusal log line is the caller's responsibility (the fetcher row logs per URL).
- This module does not build requests, headers, or TLS settings — the pinned URL and the `Host`/TLS server name are the fetcher row's concern.

## Compatibility considerations

- `host_is_public` consumers are the fetcher row and `tests/rag/ingestion/test_crawler_redirects.py`; the wrapper keeps their call shape unchanged.
- Existing pins for public, loopback, link-local, and private ranges must stay green; the new helper is additive.
- Radon: new checks live in the helper functions so `_hop_policy` stays at or below grade C.

## Security considerations

- Fail closed by default: unparseable address, failed lookup, empty answer, and an empty allowlist all refuse.
- The allowlist is the only escape hatch and is explicit configuration, not an inferred exception.

## Rollback considerations

- Revert the commit; the helper is additive, so no data or configuration migration is involved.

## Validation plan

- `uv run pytest tests/rag/ingestion/test_crawler_network_policy.py tests/rag/ingestion/test_crawler_redirects.py`
- Changed-path gates per `rules/tool-gates.md`, including bandit on this file.
- Expected outcome: pass; the new helper's branch set (allowlisted, public, refused, failed lookup, empty answer) is covered by the new test row.

## Completion criteria

- The helper returns the validated address for a public host and `None` for a refused one, and the allowlist check is honored only for an exactly configured host.
- Existing `host_is_public` pins still pass and the changed lines reach the `rules/toolchain.md` coverage threshold.

## Out of Scope

- Applying the policy at the request boundary, the pinned connection, content types, and body size (fetcher row).
- The configuration key definitions (config row) and the test bodies (test rows).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | |
| 2 | Add or update tests per Validation plan | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | N/A: documentation is a separate Plan row |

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
- **Requirement ID**: REQ-002 (address classification and pinning), AC-1
- **Source issue**: `issues/20261125-093153_ragrem008_rag-crawler-security-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-023442_ragrem008_rag-crawler-security-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-150724
- **Related target files**: `scripts/rag/ingestion/crawler_utils.py`
