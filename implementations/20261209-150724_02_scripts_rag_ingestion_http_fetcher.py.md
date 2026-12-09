## Goal

Apply the crawler address policy at the request boundary in `scripts/rag/ingestion/http_fetcher.py`: validate the initial URL and every hop including same-host hops, connect through the pinned validated address, accept HTML-only content types, and enforce the body-size limit before parsing (REQ-001, REQ-002, REQ-003, AC-1, AC-3).

## Scope
**Release unit**: network policy core and its application

- Owns the fetch path only; the policy decision itself lives in the classification row's helper.
- The new configuration keys are read here but defined by the config row.

## Assumptions

- The classification helper returns the validated address for a host that passes the policy or is explicitly allowlisted; this row consumes it, it does not re-implement classification.
- Environment proxies are not used on the pinned path (Plan Assumptions), so no proxy handling is added here.

## Design decisions

- D1: the fetcher calls the single policy point rather than judging addresses itself.
- D2: pin by requesting the URL with the netloc replaced by the validated literal address, keeping the original host as the `Host` header and the TLS server name — the pattern the repository documents for the web-search server (`docs/22_mcp/mcp_04_01_web-search-file-read-github.md`); it is implemented in this layer, not imported from `scripts/mcp_servers/`, per the import layer contract.
- D4: accepted content types are `text/html` and `application/xhtml+xml`; the body is read under the configured bound before any parse call, so `response.text` is reached only for content that passed both checks.

## Alternatives considered

- Documenting an egress control instead of pinning — not available, no egress firewall or proxy exists in the deployment (Plan operational inspection).
- Trusting `response.text` after parsing — rejected by AC-3, which requires rejection before parsing.

## Implementation
### Target file
`scripts/rag/ingestion/http_fetcher.py`

### Procedure
- Read `allowed_private_hosts` (new) and `max_body_bytes` (new) in `HttpFetcher.__init__` alongside the existing config keys, with the documented defaults (empty allowlist, `2097152`).
- Validate the initial URL before the first request through the classification helper; a refused host returns the existing refusal outcome.
- Run the policy on every hop, same-host hops included: the scheme rule stays, and the address check is no longer skipped when the hop host equals the origin host.
- Request through the pinned address: build the request URL from the validated address, set the `Host` header to the original host, and pass the original host as the TLS server name on the request.
- Gate the response by content type before parsing and read the body under `max_body_bytes` (new); `_build_fetched` receives content that already passed both checks.

### Method
- Keep the retry and status handling of `_request_with_retry` unchanged; the policy check happens before the request, and the content-type and size checks happen after the response status is accepted.
- Log each refusal per URL with the reason, matching the existing `logger.error` refusal log for hops.

### Details
- Refusal outcomes must stay within the existing result vocabulary (`FetchFailed`), so callers in `scripts/rag/ingestion/crawler.py` and `scripts/rag/ingestion/orchestrator.py` need no change.
- Keep `_hop_policy` at or below radon grade C by putting the new checks in helper functions (content-type check, bounded read, pinned-request builder).
- IPv6 literal addresses in the pinned URL are bracketed in the netloc, as the existing pattern does.

## Compatibility considerations

- Existing response-body pins in `tests/rag/ingestion/test_crawler_integration.py` must stay green for content that passes both checks.
- Pages served as `text/plain` or without a content type are now refused; this is an intentional behavior change recorded in the Plan's Risks and documented by the documentation row.
- The pinned path does not use environment proxies, so a proxy-based deployment would change behavior; the Plan records that no proxy exists in this deployment.

## Security considerations

- Fail closed: a content type outside the two accepted HTML types and an oversized body are refused before any parser runs.
- Pinning closes the DNS-rebinding gap that the classification helper's docstring records, by connecting to the address that was judged.
- Preserving the `Host` header and TLS server name keeps virtual-host routing and certificate checks correct while the connection targets the validated address.

## Rollback considerations

- Revert the commit. Reading the new config keys with defaults means an old config file without them still runs; the required-key pins are the config row's concern.

## Validation plan

- `uv run pytest tests/rag/ingestion/test_crawler_network_policy.py tests/rag/ingestion/test_crawler_integration.py`
- `uv run radon cc -s scripts/rag/ingestion/http_fetcher.py` — `_hop_policy` stays at or below grade C.
- Bandit on the changed path per `rules/tool-gates.md`.
- Expected outcome: pass; content-type refusal, size refusal, and the pinned request shape are covered by the new test row.

## Completion criteria

- The initial URL and every hop, same-host included, pass through the policy point before a request is made.
- A refused address, a non-HTML content type, and an oversized body each produce a refusal without reaching the HTML parser.
- The `Host` header and TLS server name still carry the original host when the connection is pinned.

## Out of Scope

- Address classification and the allowlist decision (classification row); robots.txt routing (robots row); the configuration key definitions (config row); test bodies (test rows); documentation updates (documentation row).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | |
| 2 | Add or update tests per Validation plan | Pending | — | — | test bodies are separate Plan rows |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | documentation is a separate Plan row |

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
- **Requirement ID**: REQ-001 (validate the initial URL and every hop), REQ-002 (pin the validated address), REQ-003 (content types and body size); AC-1, AC-3
- **Source issue**: `issues/20261125-093153_ragrem008_rag-crawler-security-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-023442_ragrem008_rag-crawler-security-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-150724
- **Related target files**: `scripts/rag/ingestion/http_fetcher.py`
