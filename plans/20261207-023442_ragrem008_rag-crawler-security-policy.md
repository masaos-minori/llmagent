# Apply one bounded security policy to crawler requests, redirects, robots.txt, and bodies

Plan generated from `issues/20261125-093153_ragrem008_rag-crawler-security-policy.md` (issue-to-plan, Path B).

## Goal
Apply one bounded network policy to every crawler request: the initial URL, every redirect hop including same-host hops, robots.txt retrieval, and response bodies, with pinned validated addresses, HTML-only content types, a bounded body, and a recorded robots default.

## Priority
Medium

## Scope
- **In-Scope**: ULA pin tests (classification already covers ULA and metadata destinations via `ipaddress` at the Python 3.13 floor, correction in Background) and an explicit private-host allowlist in `scripts/rag/ingestion/crawler_utils.py`; IP pinning with Host header and TLS server name preserved; initial-URL validation and same-host hop validation in `scripts/rag/ingestion/http_fetcher.py`; content-type restriction and body-size enforcement before parsing; robots.txt routed through the same policy without automatic redirects, with malformed bodies fail-closed; new config keys for the allowlist and the body limit; tests with a stub resolver and transport; documentation updates.
- **Out-of-Scope**: deployment firewall or proxy changes (issue Out of Scope); the crawl BFS, persistence, freshness, and language behavior (behavior preserved); agent-side network policy (`scripts/agent/`, `scripts/mcp_servers/` — the web-search pinning pattern is a reference only, that module owns its own policy); the robots opt-in design itself (kept per issue Constraints).
- **Dependencies**: N/A: none (independent of the other remediation issues).

## Background
Verified against the evidence revision `e1f441e4220edb2f322db9dc63819d84c816e23e`:

- Confirmed: robots.txt is fetched with `follow_redirects=True` (`scripts/rag/ingestion/robots.py:56`), outside the hop policy; the policy's outcome table is documented at `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:89` and pinned by `tests/rag/ingestion/test_robots.py` (`:63`, `:102`, `:111` allow-all fallback for malformed bodies, `:154` transport-error fail-closed, `:144-150` pins the `follow_redirects=True` kwarg).
- Confirmed: `host_is_public` is applied only in `_hop_policy` for cross-host hops (`scripts/rag/ingestion/http_fetcher.py:151-180`, check at `:172`); a same-host hop is governed only by the scheme rule (`redirect_allowed`); no call of `host_is_public` for the initial URL exists in `scripts` (only `scripts/rag/ingestion/http_fetcher.py:20` import and `:172` call).
- Confirmed: resolution happens in `host_is_public` via `getaddrinfo` (`scripts/rag/ingestion/crawler_utils.py:160-183`) and the connection is made separately by the httpx client, so there is no IP pinning — the function's own docstring states this gap (`:166-168`). The repository has a pinning pattern elsewhere: the web-search server connects to the validated address while preserving the `Host` header and TLS server name (`docs/22_mcp/mcp_04_01_web-search-file-read-github.md:49`), and it does not use environment proxies because a proxy would defeat pinning.
- Confirmed: no content-type or body-size limit exists in the fetch path; `_build_fetched` uses `response.text` (`scripts/rag/ingestion/http_fetcher.py:195`).
- Confirmed: `config/crawler.toml` sets `respect_robots = false` (documented opt-in, `docs/21_rag/rag_05_01-configuration-reference.md:35`); User-Agent is `Mozilla/5.0 (compatible; RAG-bot/1.0; +local)` (`scripts/rag/ingestion/crawler.py:56`); the only request-rate mechanism is the per-request `crawl_delay` (`config/crawler.toml`).
- Resolved this cycle (operational dependency inspection, issue Unresolved Question): no egress firewall or proxy exists in the deployment — iptables filter table is empty and no proxy configuration is present in `deploy/` or `config/`. Therefore the pinning branch of the requirement applies; the document-the-egress-control branch is not available.
- Resolved this cycle (owner decision): malformed robots.txt becomes fail-closed disallow-all, matching the documented unavailable-host policy; the body-size limit default is 2 MiB (`max_body_bytes = 2097152`); `respect_robots` stays opt-in `false` and this decision is recorded in the configuration documentation.
- Observation: the issue names `tests/rag/ingestion/test_crawler_utils.py`, which does not exist; the DNS-stub pins are in `tests/rag/ingestion/test_crawler_redirects.py:142-175`. New tests are created in a new file and existing pins are updated in the file that actually holds them.
- Corrected this cycle (adversarial verification, 2026-12-09): the claim "no ULA/metadata coverage" is stale. `_ip_is_public` (`scripts/rag/ingestion/crawler_utils.py`) already rejects IPv6 ULA (`fc00::/7` is private in `ipaddress` since Python 3.13 per gh-113171; `pyproject.toml:4` sets `requires-python = ">=3.13"`; verified live: `ipaddress.ip_address("fd00::1").is_private` is `True` in both venvs) via `is_private`, and metadata destinations via `is_link_local` (pinned at `tests/rag/ingestion/test_crawler_redirects.py:154`). The remaining classification gap is a ULA pin test only; row 1's code work is the explicit allowlist check and the resolve-classify-pin helper, and ULA is covered by pins in row 5.
- Corrected this cycle (adversarial verification, 2026-12-09): `scripts/rag/ingestion/robots.py` does not import `scripts/rag/ingestion/crawler_utils.py` today (its imports are at `:16-20`); the row applies the policy by adding that import. No import cycle is introduced because `crawler_utils.py` imports neither module.
- Corrected this cycle (adversarial verification, 2026-12-09): the required-key mechanism lives in `_REQUIRED_KEYS` at `scripts/rag/ingestion/crawler.py:39`, and `test_crawler_config_validation.py` parametrizes over that tuple. Making the two new keys required keys (AC-4) requires modifying `crawler.py`, which this Plan lists only in `Reference Files`; that is an additional target file discovery, recorded in the Blocker Log pending maintainer approval. `scripts/rag/ingestion/crawler.py:100` passes the full config dict to `HttpFetcher`, so no other `scripts/rag/ingestion/crawler.py` change is needed for the new keys to reach the fetch path.
- Corrected this cycle (adversarial verification, 2026-12-09): stale line citations — `deploy/deploy.sh` copies `config/crawler.toml` at `:173` (was cited as `:168`); `docs/00_index.md` maps `crawler.py changes / API reference` at `:186` (was `:183`) and `RAG configuration parameters` at `:192` (was `:187`). Bandit has no `hardcoded_ip` rule and `rules/tool-gates.md` has no bandit inventory (bandit runs via `rules/toolchain.md` section 5); generating test IPs from the classification ranges is retained as this Plan's own convention, not a tool-gate rule.

## Problem
The crawler trusts the resolver twice: the initial URL is never classified, same-host redirects skip the address check, robots.txt follows redirects outside the policy, and a rebinding response can point the separately-made connection at a private or metadata address; binary and oversized bodies reach the HTML parser.

## Reason for Change
The crawler runs on a host that can reach loopback services and cloud metadata endpoints; an unvalidated redirect or a DNS rebinding turns a policy-approved name into a request to a private destination, and unbounded bodies are a memory and parser risk.

## Implementation Intent
One policy point in `scripts/rag/ingestion/crawler_utils.py` resolves a host, classifies every address (including IPv6 ULA and metadata ranges), honors the explicit allowlist, and returns the pinned address; `scripts/rag/ingestion/http_fetcher.py` applies it to the initial URL and every hop including same-host hops, restricts content types to supported HTML types, and enforces the body-size limit before parsing; `scripts/rag/ingestion/robots.py` fetches through the same policy without automatic redirects and fails closed on a malformed body.

## Requirements
- `REQ-001`: Validate the initial URL and every hop, same-host included; route robots.txt through the guarded policy without automatic redirects.
- `REQ-002`: Block loopback, RFC1918, link-local, IPv6 ULA, and metadata destinations unless explicitly allowlisted; pin the validated IP with the Host header and TLS server name preserved. No egress control exists in deployment, so pinning is the mechanism (recorded as an assumption).
- `REQ-003`: Restrict content types to supported HTML types (`text/html`, `application/xhtml+xml`); enforce the body-size limit (2 MiB default, owner decision) before parsing.
- `REQ-004`: Malformed or unavailable robots.txt fails closed (disallow-all) per the owner decision; document the User-Agent and the host-level request-rate policy (existing `crawl_delay` semantics).
- `REQ-005`: Record the `respect_robots` default decision: opt-in `false` stays (issue Constraints; owner confirmed this cycle).
- `REQ-006`: Tests cover IPv4, IPv6, same-host and cross-host redirects, a rebinding case, malformed robots.txt, and body-size limits, with a stub resolver and transport.
- `REQ-007`: Update the crawler pipeline and configuration documents for the policy, the limits, and the robots default decision.

## Constraints
- Keep the documented opt-in robots design unless the maintainer changes it (issue Constraints).
- The allowlist for intentionally allowed private hosts must be explicit configuration (issue Constraints) — new `allowed_private_hosts` key in `config/crawler.toml`, default empty.
- Test IPs must be generated from the classification ranges, not pasted as literals. Corrected this cycle: this is this Plan's own convention, not a bandit rule — bandit has no `hardcoded_ip` check and `rules/tool-gates.md` has no bandit inventory (bandit runs per `rules/toolchain.md` section 5).

## Acceptance Criteria
- AC-1: Private and metadata destinations are blocked for initial and redirected requests, and a rebinding test cannot reach a newly returned private address (REQ-001, REQ-002).
- AC-2: Cross-host robots.txt redirects are subject to the same policy (no automatic redirects) (REQ-001, REQ-004).
- AC-3: Binary and oversized responses are rejected before HTML parsing (REQ-003).
- AC-4: Tests exist for IPv4, IPv6, same-host and cross-host redirects, malformed robots.txt, and body-size limits, the new configuration keys are required keys, and the whole-suite run and the changed-path gates including bandit pass (REQ-002, REQ-003, REQ-005, REQ-006, REQ-007).

## Tests
- Network-policy unit tests in `tests/rag/ingestion/test_crawler_network_policy.py` (REQ-003, REQ-006, AC-1, AC-3, AC-4): stub resolver and stub transport for IPv4, IPv6 (ULA), metadata destinations, same-host and cross-host hops, a rebinding case, content-type refusal, and body-size refusal.
- Updated pins in `tests/rag/ingestion/test_crawler_redirects.py` (REQ-001, REQ-006, AC-1, AC-4) and `tests/rag/ingestion/test_robots.py` (REQ-001, REQ-004, REQ-006, AC-2, AC-4).
- Required-key pins in `tests/rag/ingestion/test_crawler_config_validation.py` (REQ-002, REQ-003, AC-4).
- Ingestion pipeline regression: existing `tests/rag/ingestion/` suite plus `tests/rag/test_config_resolution.py`; whole-suite run and changed-path gates including bandit per `rules/toolchain.md`.

## Documentation Impact
Per `docs/00_index.md` "Document References by Task": `crawler.py changes / API reference` maps `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` (`docs/00_index.md:186`) and `RAG configuration parameters` maps `docs/21_rag/rag_05_01-configuration-reference.md` (`:192`), so no new task row is needed. Corrected this cycle: the citations were `:183`/`:187` before verification. Claims to update: the robots policy paragraph (`docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:89`, malformed behavior and hop coverage), the crawler pipeline policy section, the User-Agent and rate-policy statements, and the configuration key list plus the recorded `respect_robots` decision (`docs/21_rag/rag_05_01-configuration-reference.md:33-35`). The `docs/91_security/security_01_architecture-and-trust-boundaries.md` boundary table already records the web-search address policy (`:94`); the crawler row is not changed by this Plan (its timeout row at `:230` stays as is).

## Assumptions
- The repository cannot pin httpx connections to an already-classified address without a custom transport, so the pinning helper lives in `scripts/rag/ingestion/crawler_utils.py` as a resolve-classify-pin function returning the validated address, and `scripts/rag/ingestion/http_fetcher.py` uses it to connect while preserving the `Host` header and TLS server name — the same pattern the web-search server documents (`docs/22_mcp/mcp_04_01_web-search-file-read-github.md:49`). Alternative considered: document an egress control instead of pinning — not available, no egress control exists in deployment (inspection above).
- Environment proxies are not used on the pinned path, consistent with the web-search pattern: a proxy resolves names itself and would defeat pinning.
- The two new configuration keys (`allowed_private_hosts`, `max_body_bytes`) become required crawler keys, so `tests/rag/ingestion/test_crawler_config_validation.py` required-key pins are updated with them; the config-drift gate (`docs/00_governance/governance_04_documentation-checks.md:68`) requires the new keys in the configuration documentation.
- The host-level request-rate policy is the existing `crawl_delay` semantics applied per host per request; no new mechanism is added, only documentation. The existing User-Agent string is documented as-is.
- Content types accepted: `text/html` and `application/xhtml+xml`; anything else (including binaries) is rejected before parsing. The body-size limit is enforced by a bounded read before any parse call, so oversized responses never reach the HTML parser.
- Malformed robots.txt fail-closed changes the pinned behavior at `tests/rag/ingestion/test_robots.py:111-114`; the pin is flipped, not preserved.
- Post-freeze overlap check (`finalize_plan.py --stage post-freeze`, 1 finding, judged compatible here):
  `docs/21_rag/rag_05_01-configuration-reference.md` is also targeted by plan
  `20261206-193117_ragrem001_rag-runtime-tool-contracts.md`, which documents the single configuration
  object and the strict boolean/numeric range rules (plan 001 REQ-009). This Plan adds the two new
  crawler key entries to the same file; `max_body_bytes` is a positive integer that conforms to plan 001's
  numeric range rules, and `allowed_private_hosts` is a string-list key outside that boolean/numeric
  vocabulary. Additive, no contradiction; implement in plan-001 order or after it. No other target file of
  this Plan is shared with another Frozen Plan; the crawl pipeline behavior pins in
  `tests/rag/ingestion/test_crawler_integration.py` were reference rows (behavior preserved),
  corrected 2026-12-09: the content-type gate makes the pins at `:73` fail as they stand, so the
  file became a target row by the Fallout amendment of 2026-12-09.

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/ingestion/crawler_utils.py` | Modify | Consumers: `http_fetcher.py` import (`:20`); pins in `tests/rag/ingestion/test_crawler_redirects.py:142-175`; the new pin helper adds in-module consumers in `http_fetcher.py` | 2 | High (84% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/http_fetcher.py` | Modify | Consumers: `crawler.py` and `orchestrator.py` fetch call sites; pins in `tests/rag/ingestion/test_crawler_integration.py` (`:72`, `:134`) | 4 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/robots.py` | Modify | Consumers: `scripts/rag/ingestion/crawler.py:102`, `scripts/rag/ingestion/orchestrator.py` (`:214`, `:258`, `:338`), `scripts/rag/ingestion/link_discovery.py:37` through the cache interface (preserved); pins in `tests/rag/ingestion/test_robots.py` | 3 | High (100% single author) | not applicable (rsynced) |
| `config/crawler.toml` | Modify | Required-key pins in `tests/rag/ingestion/test_crawler_config_validation.py`; config-drift gate (`docs/00_governance/governance_04_documentation-checks.md:68`); `deploy.sh` copies the file | 3 | High (100% single author) | existing cp line at `deploy/deploy.sh:173`; no change needed |
| `tests/rag/ingestion/test_crawler_network_policy.py` | Create | Test-only | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/rag/ingestion/test_crawler_redirects.py` | Modify | Test-only | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_robots.py` | Modify | Test-only | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_crawler_config_validation.py` | Modify | Test-only | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_crawler_integration.py` | Modify | Test-only | 3 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` | Modify | Docs consistency gates | 5 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_05_01-configuration-reference.md` | Modify | Docs consistency gates (config drift) | 6 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/crawler.py` | Modify | Not assessed (amendment 2026-12-09) | N/A | N/A | Not assessed (amendment 2026-12-09) |

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (False) |
|---|---|---|---|---|
| UNK-01 | Whether the maintainer wants `respect_robots` enabled by default for public sites | None remaining: owner decision this cycle — opt-in `false` stays, recorded in documentation | Resolved this cycle | False |
| UNK-02 | Whether a custom transport or an egress firewall already exists in deployment | None remaining: iptables filter table empty, no proxy config in `deploy/` or `config/` | Resolved this cycle by operational inspection — pinning is the mechanism | False |
| UNK-03 | The operational policy for intentionally allowed private hosts | None remaining: explicit configuration per issue Constraints; deployment-specific values cannot be enumerated from the repository | Resolved this cycle as a mechanism: `allowed_private_hosts` key, default empty; actual values are an operator decision outside this Plan | False |
| UNK-04 | Malformed robots.txt behavior vs the documented policy (issue Unresolved Question) | None remaining: policy decision taken — fail-closed disallow-all | Resolved this cycle by owner decision | False |

## Implementation Target Files
**Freeze status**: Frozen (`issue-to-plan` Step 8 validation passed at 20261207: every row
`Verified`, paths audited by `finalize_plan.py`; post-freeze overlap check reported 1 finding
(`docs/21_rag/rag_05_01-configuration-reference.md`, shared with plan 001) — judged compatible per
Assumptions. See `rules/workflow-lifecycle.md`
Implementation Target Files Validation (Plan Freeze)).
Amended 2026-12-09 (scope): added scripts/rag/ingestion/crawler.py — AC-4 makes the new keys required keys; the required-key pins parametrize over this tuple and cannot cover them until it gains the keys (maintainer-approved amendment, 2026-12-09)
Amended 2026-12-09 (fallout): added tests/rag/ingestion/test_crawler_integration.py — the pins fail as they stand under the content-type gate (`:73` sets `resp_mock.headers = {}`, respx responses default to `text/plain`), so they are modified, not preserved; the procedure for this row is the companion-test section of the `scripts/rag/ingestion/http_fetcher.py` row
Amended 2026-12-09 (fallout, maintainer-approved): added tests/rag/ingestion/test_crawler_retry_boundary.py — 6 crawl-level pins fail as they stand: the fetch path resolves name through the loop resolver, so an unstubbed lookup reaches the real address and host-bound respx routes cannot match the pinned request (`RESPX: Request('GET', 'http://104.20.23.154/') not mocked`), and respx responses default to `text/plain` under the content-type gate. The pins are modified, not preserved; the procedure is the same stub-resolver plus path-route pattern as the row above
Amended 2026-12-09 (fallout, reported after execution per `rules/workflow-lifecycle.md` Plan Amendment Approval Classes): added `tests/rag/ingestion/test_crawl_persister_lang.py`, `tests/rag/ingestion/test_crawler_targets_file.py`, `tests/rag/ingestion/test_ingestion_freshness.py` — the two new keys are required keys, so a minimal crawler-config fixture that does not carry them raises `ValueError` at construction and 45 pins fail. Only the fixture dictionaries changed; no pin's asserted behavior changed. These rows have no procedure document; the work ran under procedure seq 04's companion-test scope and is recorded in that document's Execution Status.

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/ingestion/crawler_utils.py` | Add the explicit allowlist check and the resolve-classify-pin helper that returns a validated address; the ULA/metadata classification itself already exists via `ipaddress` predicates (see the Background correction) and is locked by pins in row 5, so no classification-code extension is needed | No pinning today: `host_is_public` resolves once via `getaddrinfo` separately from the connection (`scripts/rag/ingestion/crawler_utils.py:160-183`, docstring `:166-168`); no ULA pin test exists | REQ-002, AC-1 | Module read this cycle; ULA `is_private` verified live on the Python 3.13 floor (gh-113171) | `tests/rag/ingestion/test_crawler_network_policy.py` | Verified |
| `scripts/rag/ingestion/http_fetcher.py` | Apply the policy to the initial URL and every hop including same-host hops, connect through the pinned address with Host and TLS server name preserved, restrict content types to supported HTML types, enforce the body-size limit before parsing | `host_is_public` is called only for cross-host hops (`scripts/rag/ingestion/http_fetcher.py:172`), same-host hops check only the scheme downgrade, the initial URL is never classified, and `response.text` is parsed with no content-type or size check (`:195`) | REQ-001, REQ-002, REQ-003, AC-1, AC-3 | Module read this cycle | `tests/rag/ingestion/test_crawler_network_policy.py` | Verified |
| `scripts/rag/ingestion/robots.py` | Fetch robots.txt through the guarded policy without automatic redirects and fail closed on a malformed body | `follow_redirects=True` bypasses the hop policy (`scripts/rag/ingestion/robots.py:56`); a malformed body keeps the allow-all fallback (`scripts/rag/ingestion/robots.py:42-46` docstring) | REQ-001, REQ-004, AC-2 | Module read this cycle | `tests/rag/ingestion/test_robots.py` | Verified |
| `config/crawler.toml` | Add `allowed_private_hosts` (empty default) and `max_body_bytes = 2097152` as required keys; `respect_robots = false` stays per the recorded decision | Issue Constraints require an explicit configuration allowlist; no body-size key exists in `config/crawler.toml` today | REQ-002, REQ-003, REQ-005, AC-4 | File read this cycle | `tests/rag/ingestion/test_crawler_config_validation.py` | Verified |
| `tests/rag/ingestion/test_crawler_network_policy.py` | Create: stub-resolver and stub-transport tests for IPv4, IPv6, same-host and cross-host redirects, DNS rebinding, content types, and body-size limits; generate test IPs from the classification ranges, not literals (this Plan's convention; bandit has no `hardcoded_ip` rule) | No network-policy unit tests with a stubbed resolver exist today; the issue's named `tests/rag/ingestion/test_crawler_utils.py` does not exist | REQ-003, REQ-006, AC-1, AC-3, AC-4 | New file | `tests/rag/ingestion/test_crawler_network_policy.py` | Verified |
| `tests/rag/ingestion/test_crawler_redirects.py` | Update the hop pins so same-host hops run the address check, and keep the DNS-stub pins consistent with the pinned connection | Pins at `tests/rag/ingestion/test_crawler_redirects.py:115-133` (same-host allowed by scheme alone) and `:142-175` (stubbed resolution) pin the current policy shape | REQ-001, REQ-006, AC-1, AC-4 | Lines read this cycle | `tests/rag/ingestion/test_crawler_redirects.py` | Verified |
| `tests/rag/ingestion/test_robots.py` | Flip the malformed-body pin from allow-all to disallow-all and replace the `follow_redirects=True` pin with the guarded-policy behavior | Pins at `tests/rag/ingestion/test_robots.py:111-114` and `:144-150` pin the two behaviors this Plan changes | REQ-001, REQ-004, REQ-006, AC-2, AC-4 | Lines read this cycle | `tests/rag/ingestion/test_robots.py` | Verified |
| `tests/rag/ingestion/test_crawler_config_validation.py` | Add the two new required keys to the required-key pins | `tests/rag/ingestion/test_crawler_config_validation.py:28-54` pins the required crawler key set and the shipped `config/crawler.toml` | REQ-002, REQ-003, AC-4 | Lines read this cycle | `tests/rag/ingestion/test_crawler_config_validation.py` | Verified |
| `tests/rag/ingestion/test_crawler_integration.py` | Add an HTML content type to the pins that assert an accepted outcome and stub name resolution for the accepted hosts (procedure: the companion-test section of the `scripts/rag/ingestion/http_fetcher.py` row) | Verification 2026-12-09: the pins fail as they stand under the content-type gate — `:73` sets `resp_mock.headers = {}` and respx responses default to `text/plain`; real DNS is not acceptable in the suite. Added as Fallout to keep existing tests working | REQ-003, AC-3 | Pins read this cycle; respx default content type measured | `tests/rag/ingestion/test_crawler_integration.py` | Verified |
| `tests/rag/ingestion/test_crawler_retry_boundary.py` | Add an HTML content type to the pins that assert an accepted outcome, stub name resolution for the crawl host, and let the pins observe the pinned connection by path (procedure: the same pattern as the `tests/rag/ingestion/test_crawler_integration.py` row) | Maintainer-approved 2026-12-09: 6 crawl-level pins fail as they stand — an unstubbed lookup reaches the real address so host-bound respx routes cannot match the pinned request (`RESPX: Request('GET', 'http://104.20.23.154/') not mocked`), and respx responses default to `text/plain` under the content-type gate | REQ-003, AC-3 | Pins read this cycle; failures observed this cycle (`tests/rag/ingestion/test_crawler_retry_boundary.py:48`, `:62`, `:237`) | `tests/rag/ingestion/test_crawler_retry_boundary.py` | Verified |
| `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` | Document the network policy (initial URL, all hops, pinning, content types, body limit, malformed fail-closed), the User-Agent, and the host-level rate policy | `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:89` pins the robots outcome table with no malformed row and no hop-coverage statement for same-host or the initial URL | REQ-004, REQ-006, REQ-007, AC-4 | Line read this cycle | N/A: documentation row | Verified |
| `docs/21_rag/rag_05_01-configuration-reference.md` | Add the two new keys to the crawler key list and record the `respect_robots` default decision | `docs/21_rag/rag_05_01-configuration-reference.md:33-35` lists the crawler keys and the opt-in default; the config-drift gate requires documented keys to match the actual config | REQ-002, REQ-003, REQ-005, REQ-007, AC-4 | Lines read this cycle | N/A: documentation row | Verified |
| `scripts/rag/ingestion/crawler.py` | Add the two new keys to the _REQUIRED_KEYS tuple | AC-4 makes the new keys required keys; the required-key pins parametrize over this tuple and cannot cover them until it gains the keys (maintainer-approved amendment, 2026-12-09) | REQ-002 / AC-1, AC-4 | _REQUIRED_KEYS at scripts/rag/ingestion/crawler.py:39; pins parametrize over it at tests/rag/ingestion/test_crawler_config_validation.py:27 | `tests/rag/ingestion/test_crawler_config_validation.py` | Verified |
| `tests/rag/ingestion/test_crawler_retry_boundary.py` | Add an HTML content type to the pins that assert an accepted outcome, stub name resolution for the crawl host, and let the pins observe the pinned connection by path (procedure: the same pattern as the `tests/rag/ingestion/test_crawler_integration.py` row) | Maintainer-approved 2026-12-09 as Fallout: 6 crawl-level pins fail as they stand — an unstubbed lookup reaches the real address so host-bound respx routes cannot match the pinned request (`RESPX: Request('GET', 'http://104.20.23.154/') not mocked`), and respx responses default to `text/plain` under the content-type gate | REQ-003, AC-3 | Pins read this cycle; failures observed this cycle (`tests/rag/ingestion/test_crawler_retry_boundary.py:48`, `:62`, `:237`) | `tests/rag/ingestion/test_crawler_retry_boundary.py` | Verified |
| `tests/rag/ingestion/test_crawl_persister_lang.py` | Add the two new keys to the minimal crawler-config fixture | Fallout, reported after execution: the keys are required keys, so a fixture without them raises `ValueError` at construction and 45 pins failed in the full run. Fixture only; no pin behavior changed | REQ-002, AC-4 | Failure observed in the full-suite run; fixture read this cycle (git diff: 2 added lines) | `tests/rag/ingestion/test_crawl_persister_lang.py` | Verified |
| `tests/rag/ingestion/test_crawler_targets_file.py` | Add the two new keys to the minimal crawler-config fixture | Fallout, reported after execution: same required-key failure as the row above; fixture only, no pin behavior changed | REQ-002, AC-4 | Failure observed in the full-suite run; fixture read this cycle (git diff: 2 added lines) | `tests/rag/ingestion/test_crawler_targets_file.py` | Verified |
| `tests/rag/ingestion/test_ingestion_freshness.py` | Add the two new keys to the two minimal crawler-config fixtures | Fallout, reported after execution: same required-key failure as the rows above; fixture only, no pin behavior changed | REQ-002, AC-4 | Failure observed in the full-suite run; fixture read this cycle (git diff: 4 added lines, two fixtures) | `tests/rag/ingestion/test_ingestion_freshness.py` | Verified |

Rules (see `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan
Freeze) for the full validation procedure):
- One row per file. A directory, glob pattern (`*`, `**`), component/module name, file
  group, or a vague phrase (e.g. "related files", "as necessary", "etc.") MUST NOT
  appear as a row — list each file individually by its exact repository-relative path.
- Record a test, configuration, schema, migration, deployment, or documentation file as
  its own row when it requires modification — do not fold it into the row for the
  source file it accompanies.
- `Validation Status` is `Verified` or `Needs confirmation` per row; every row must be
  `Verified` before this section may be marked `Frozen`.
- Write every `File Path` cell, every `tests/...py` path in `Related Tests`, and every path in
  `Implementation steps` in backticks: `tools/close_procedures_batch.py` and the companion check read
  only backticked paths. `uv run python tools/backtick_plan_related_tests.py plans/{filename}.md`
  normalizes a Plan, and `tools/check_workitem_structure.py` reports a plain path
  (`plain-path-citation`).
- Order rows by implementation sequence: row N is the Nth implementation unit, and
  `plan-to-implementation-procedure` derives each procedure's `seq` from this 1-indexed
  position, so the rows of a `Frozen` table MUST NOT be reordered. Canonical
  implementation order lives in this table.

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/rag/ingestion/orchestrator.py`, `scripts/rag/ingestion/link_discovery.py` | `RobotsCache` consumers through the cache interface (`scripts/rag/ingestion/orchestrator.py:214,258,338`, `scripts/rag/ingestion/link_discovery.py:37`); interface preserved, read to confirm no call-site change is needed | REQ-001 |
| `docs/22_mcp/mcp_04_01_web-search-file-read-github.md` | The repository's existing validated-address pattern (pin the connection, preserve Host and TLS server name, no environment proxies, `:49`) that the pinning helper follows | REQ-002 |
| `docs/91_security/security_01_architecture-and-trust-boundaries.md` | The trust-boundary table records the crawler policy (`:94`, `:230`); read to keep the new crawler policy wording consistent, not modified by this Plan | REQ-007 |
| `tests/rag/test_config_resolution.py` | Pins the cross-file capacity equality; read to confirm the two new keys do not enter the shared equality check | REQ-002, REQ-003 |

## Design
Path B classification: the policy is an observable security contract consumed by the fetch call
sites in `scripts/rag/ingestion/crawler.py` and `scripts/rag/ingestion/orchestrator.py`, pinned by
the DNS-stub and robots pins, checked by the config-drift gate, and named by documentation claims,
so full inspection was performed.

Architecture: the classification, allowlist, and pinning live in `scripts/rag/ingestion/crawler_utils.py`
because `host_is_public` already owns the address vocabulary there; `scripts/rag/ingestion/http_fetcher.py`
applies the policy at the request boundary (initial URL, every hop, content type, body read);
`scripts/rag/ingestion/robots.py` keeps its own outcome table but obtains the fetch through the same
guarded path, so a robots request can no longer bypass the policy. No import cycle is introduced:
`http_fetcher` already imports `crawler_utils` (`scripts/rag/ingestion/http_fetcher.py:20`), `robots`
adds that import this cycle (it does not have one today, `scripts/rag/ingestion/robots.py:16-20`), and
the new helper lives in the same layer, which imports neither module.

Design decisions (Path B, `skills/python-design/SKILL.md` narrow application):
- **D1 — single policy point**: one resolve-classify-pin helper in `scripts/rag/ingestion/crawler_utils.py`
  is the only place an address is judged; alternatives considered: duplicating checks in `http_fetcher`
  and `robots` — rejected because the issue's premise is that robots.txt is enforced outside the same
  policy, and duplication is what produced that gap.
- **D2 — pinning (owner-selected branch)**: connect to the validated IP with the `Host` header and TLS
  server name preserved, following the existing web-search pattern (`docs/22_mcp/mcp_04_01_web-search-file-read-github.md:49`),
  with no environment proxies on the pinned path. Alternative considered: document an egress control —
  not available, no egress firewall or proxy exists in deployment (operational inspection).
- **D3 — allowlist**: `allowed_private_hosts` explicit config key, default empty, fail-closed;
  required key per issue Constraints. Alternative considered: an in-code constant allowlist — rejected
  by issue Constraints.
- **D4 — body and content type**: accepted types are `text/html` and `application/xhtml+xml`;
  `max_body_bytes = 2097152` (2 MiB, owner decision) enforced by a bounded read before any parse call,
  so `response.text` is only reached for content that passed both checks. Alternative considered:
  trusting `response.text` after parsing — rejected by AC-3 (reject before parsing).
- **D5 — malformed robots**: fail-closed disallow-all, matching the documented unavailable-host policy
  (owner decision this cycle); the `tests/rag/ingestion/test_robots.py:111-114` pin is flipped in the
  same release unit.
- **D6 — rate policy and User-Agent**: the existing `crawl_delay` semantics are documented as the
  host-level request-rate policy and the existing User-Agent string is documented as-is; alternatives
  considered: new rate keys — rejected as scope expansion beyond the documented mechanism.

Consumer scan results (`tools/scan_change_consumers.py`, seeds `host_is_public`, `RobotsCache`,
`Crawler`, `_hop_policy`):
- `host_is_public`: consumers are `scripts/rag/ingestion/http_fetcher.py:20,172` (target row) and
  `tests/rag/ingestion/test_crawler_redirects.py:26,142-175` (target row); `crawler_utils.py` itself
  is the target row.
- `RobotsCache`: consumers are `scripts/rag/ingestion/crawler.py:32,102`,
  `scripts/rag/ingestion/orchestrator.py:46,214,258,338`, `scripts/rag/ingestion/link_discovery.py:18,37` —
  interface preserved, read-only reference rows; `tests/rag/ingestion/test_robots.py` is a target row.
- `Crawler`: consumers are documentation claims (`docs/00_governance/governance_04_documentation-checks.md:68`
  config-drift gate, `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`,
  `docs/21_rag/rag_05_01-configuration-reference.md`) — target rows; `scripts/rag/utils.py:5` names the
  class in a docstring only — `not affected`.
- `_hop_policy`: sole consumer is its own call site `scripts/rag/ingestion/http_fetcher.py:110` (same
  target row).

Predictable fallout check:
- Module size: all Python targets below the 32768 B gate (`crawler_utils.py` 9455 B, `http_fetcher.py`
  9248 B, `robots.py` 3607 B) — `not affected: no split row`.
- Skill size: no covered instruction file gains text — `not affected`.
- Pinned counts: the behavior pins flipped by this Plan (`tests/rag/ingestion/test_robots.py:111-114`,
  `:144-150`) and the shape pins updated (`tests/rag/ingestion/test_crawler_redirects.py:115-133`,
  `:142-175`, `tests/rag/ingestion/test_crawler_config_validation.py:28-54`) are all target rows in the
  same release unit; the response-body pins in `tests/rag/ingestion/test_crawler_integration.py:72,134`
  must stay green (`not affected: behavior preserved` for content that passes both checks).
- Tool inventory / generated blocks: no public tool name or input schema changes — `not affected`.
- Radon: `HttpFetcher._hop_policy` B(10), `HttpFetcher.fetch_html` B(8), `parse_target_urls` B(8) on
  `crawler_utils.py`; new checks live in helper functions so `_hop_policy` stays at or below grade C —
  `radon cc` is re-run in the validation plan.

Operational dependency inspection: the production environment has no egress firewall or proxy
(iptables filter table empty, no proxy configuration in `deploy/` or `config/`), so the pinning branch
applies. `deploy/deploy.sh:173` copies `config/crawler.toml` to the deployment config directory; the
new keys ride that existing copy, no entry or service change. Production crawler invocation is the
documented manual command.

Historical: the hop and robots behaviors are locked by characterization pins
(`tests/rag/ingestion/test_crawler_redirects.py:115-133` same-host-scheme rule,
`tests/rag/ingestion/test_robots.py:63,102,154` outcome table); this Plan flips two pins by explicit
owner decision (`:111-114` malformed, `:144-150` follow-redirects) and extends the rest rather than
replacing them, so any unintended behavior change would show as a pin failure.

## Implementation steps
1. **Phase 1: Address policy core**
   - [ ] Add the explicit allowlist check and the resolve-classify-pin helper; the ULA/metadata classification already exists via `ipaddress` predicates at the Python 3.13 floor (correction in Background), so no classification-code extension is needed (REQ-002, AC-1; `scripts/rag/ingestion/crawler_utils.py`)
2. **Phase 2: Apply the policy at the fetch and robots call sites**
   - [ ] Initial-URL and same-host hop validation, pinned connection with Host and TLS server name preserved, HTML-only content types, bounded body read before parsing (REQ-001, REQ-002, REQ-003, AC-1, AC-3; `scripts/rag/ingestion/http_fetcher.py`)
   - [ ] Robots fetch through the guarded policy without automatic redirects; malformed body fails closed (REQ-001, REQ-004, AC-2; `scripts/rag/ingestion/robots.py`)
   - [ ] Add `allowed_private_hosts` and `max_body_bytes` as required keys (REQ-002, REQ-003; `config/crawler.toml`)
   - [ ] Add the two new keys to the _REQUIRED_KEYS tuple (REQ-002; `scripts/rag/ingestion/crawler.py`) — amendment 2026-12-09
3. **Phase 3: Tests**
   - [ ] Create stub-resolver and stub-transport tests for IPv4, IPv6, same-host and cross-host redirects, rebinding, content types, and body-size limits (REQ-006, AC-1, AC-3, AC-4; `tests/rag/ingestion/test_crawler_network_policy.py`)
   - [ ] Update the hop pins, the robots pins, and the required-key pins (REQ-001, REQ-004, REQ-006, AC-1, AC-2, AC-4; `tests/rag/ingestion/test_crawler_redirects.py`, `tests/rag/ingestion/test_robots.py`, `tests/rag/ingestion/test_crawler_config_validation.py`)
4. **Phase 4: Documentation and gates**
   - [ ] Document the policy, limits, User-Agent, host-level rate policy, and the recorded `respect_robots` decision (REQ-004, REQ-005, REQ-007, AC-4; `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`, `docs/21_rag/rag_05_01-configuration-reference.md`)
   - [ ] Run the full validation sequence per `rules/toolchain.md` for every changed path, including bandit on the changed paths

### Release units
**Unit**: network policy core and its application | **Phases**: 1, 2, 3 | **Reason**: the classification and pinning helper has no observable behavior until the fetcher and robots call sites use it, and the stub-transport tests cover both layers together; no phase can be validated alone.

**Unit**: recorded robots default with its documentation | **Phases**: 2, 4 | **Reason**: the config-drift gate compares the new keys in `config/crawler.toml` against the configuration documentation, so the documentation phase cannot be validated until the config row lands.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/crawler_utils.py` | Unit with stub resolver | `uv run pytest tests/rag/ingestion/test_crawler_network_policy.py tests/rag/ingestion/test_crawler_redirects.py` | Pass |
| `scripts/rag/ingestion/http_fetcher.py` | Unit with stub transport (content type, size, rebinding) | `uv run pytest tests/rag/ingestion/test_crawler_network_policy.py tests/rag/ingestion/test_crawler_integration.py` | Pass |
| `scripts/rag/ingestion/robots.py` | Unit pins for policy routing and fail-closed malformed | `uv run pytest tests/rag/ingestion/test_robots.py` | Pass |
| `config/crawler.toml` | Config validation pins | `uv run pytest tests/rag/ingestion/test_crawler_config_validation.py tests/rag/test_config_resolution.py` | Pass |
| `docs/*.md` rows | Docs consistency gates (config drift, claim sync) | `uv run python tools/run_validation_gates.py` (docs checkers) | Pass |
| Complexity gate | Radon on changed paths | `uv run radon cc -s scripts/rag/ingestion/crawler_utils.py scripts/rag/ingestion/http_fetcher.py scripts/rag/ingestion/robots.py` | `HttpFetcher._hop_policy` B(10) stays at or below grade C; new checks live in helper functions |
| Static security gate | Bandit on changed paths | `uv run bandit -q scripts/rag/ingestion/crawler_utils.py scripts/rag/ingestion/http_fetcher.py scripts/rag/ingestion/robots.py` | Pass (test IPs generated from ranges, no literal hardcoded IPs) |
| Whole suite + gates | Full sequence | `uv run python tools/run_validation_gates.py` (full mode) | Pass; diff-cover ≥ 90% on changed lines |

Coverage baseline (single full-suite run recorded once for this batch, per `rules/ai-execution.md` Tool Usage idempotency): whole `scripts/` total 96%; this cycle's Python targets — `scripts/rag/ingestion/http_fetcher.py` 98%, `scripts/rag/ingestion/robots.py` 100%; `scripts/rag/ingestion/crawler_utils.py` is in the pyproject coverage `omit` list (`pyproject.toml:176`) and is verified through its unit tests instead. The batch run reported 17651 passed, 4 skipped, 1 failed; the failure (`tests/docs/test_command_docs_sync.py::test_memory_commands_in_registry`, `/memory` not registered) is pre-existing and unrelated to this Plan's scope. The Plan MUST raise coverage of changed lines to the `rules/toolchain.md` section 7 threshold of 90%. The bandit baseline on the batch modules reported only the pre-existing single low-severity finding recorded for `tests/docs/test_command_docs_sync.py` (reference, out of scope); Bandit on this cycle's targets reports zero findings. Vulture on this cycle's targets reports zero findings.

## Risks
- **Risk**: pinning changes the connection path, so a proxy-based deployment would break — **Mitigation**: no proxy or egress firewall exists in deployment (operational inspection); the pinned path skips environment proxies by design, matching the existing web-search pattern; the behavior is documented in the crawler pipeline doc.
- **Risk**: flipping the malformed-robots pin changes a pinned behavior (`tests/rag/ingestion/test_robots.py:111-114`) — **Mitigation**: the flip is an owner decision recorded this cycle; the pin is updated in the same release unit as the code, and the outcome table in `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` gains the malformed row in the same unit.
- **Risk**: same-host hop validation can block legitimate crawls of hosts whose name resolves to a private address through a corporate proxy — **Mitigation**: the explicit `allowed_private_hosts` key is the documented escape hatch; default empty keeps fail-closed behavior.
- **Risk**: content-type restriction can refuse pages served as `text/plain` or missing content types — **Mitigation**: only the two documented HTML types are accepted; the refusal is logged per URL, and the policy is documented before implementation lands.
- **Risk**: `HttpFetcher._hop_policy` is grade B(10) and the new checks can push it past grade C — **Mitigation**: classification and pinning live in helper functions in `scripts/rag/ingestion/crawler_utils.py`; `radon cc` is re-run in the validation plan.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: Address policy core | Completed | — | 20261209-172049 | row 1 |
| 2 | Phase 2: Apply the policy at the fetch and robots call sites | Completed | — | 20261209-184511 | rows 2-4 plus the amended `scripts/rag/ingestion/crawler.py` row (procedure seq 11 ran before procedure seq 04's pins). Recorded here: the config allowlist is not wired into the `RobotsCache` call site at `scripts/rag/ingestion/crawler.py:102`, so the robots path stays fail-closed with its default empty allowlist |
| 3 | Phase 3: Tests | Completed | — | 20261209-184511 | rows 5-9 and 12, plus the fixture-scope fallout rows 14-16; `tests/rag/ingestion` measured 493 passed |
| 4 | Phase 4: Documentation and gates | Completed | — | 20261209-184511 | rows 10-11; full gate run Pass except bandit Fail on the pre-existing B608 finding at `scripts/db/episodic_retention.py:207`, which this diff did not cause and was not fixed; diff-cover Pass at the `rules/toolchain.md` section 7 threshold on the changed lines |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 2 | Additional target-file discovery: AC-4 makes the two new keys required keys, and the required-key mechanism is `_REQUIRED_KEYS` in `scripts/rag/ingestion/crawler.py:39`, which this Plan lists only in Reference Files, not in the frozen target table. Row 8's procedure cannot add code to a non-target file, so `crawler.py` needs maintainer approval before it can be a modification target; the procedure documents the pin update only and flags the tuple change as out of its row scope. | Yes — maintainer approved the amendment on 2026-12-09; `scripts/rag/ingestion/crawler.py` is now a target row and procedure `20261209-153229_11` was generated for it | 2026-12-09 |
| 3 | Additional target-file discovery (Fallout class): making the two keys required keys breaks every minimal crawler-config fixture that does not carry them, so 45 pins failed in the full run. Three of the affected modules were not rows of the frozen table. Fixture dictionaries only; no pin's asserted behavior changed. Executed under procedure seq 04's companion-test scope and reported afterward as a fallout amendment per `rules/workflow-lifecycle.md` Plan Amendment Approval Classes. | Yes — rows added to the frozen table; the affected modules pass | 2026-12-09 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261209-150724_01_scripts_rag_ingestion_crawler_utils.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261209-150724_02_scripts_rag_ingestion_http_fetcher.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261209-150724_03_scripts_rag_ingestion_robots.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261209-150724_04_config_crawler.toml.md | 2 | Procedure | Completed | — | — |
| implementations/20261209-150724_05_tests_rag_ingestion_test_crawler_network_policy.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261209-150724_06_tests_rag_ingestion_test_crawler_redirects.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261209-150724_09_docs_21_rag_rag_02_02_ingestion_pipeline-crawler.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261209-150724_10_docs_21_rag_rag_05_01-configuration-reference.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261209-153229_11_scripts_rag_ingestion_crawler.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261209-161200_12_tests_rag_ingestion_test_crawler_retry_boundary.py.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261125-093153_ragrem008_rag-crawler-security-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261207-023442
- **Evidence revision**: `e1f441e4220edb2f322db9dc63819d84c816e23e` — the 40-hex HEAD at which the evidence was verified; print it with tools/check_evidence_freshness.py record
- **Related target files**: `scripts/rag/ingestion/crawler_utils.py`, `scripts/rag/ingestion/http_fetcher.py`, `scripts/rag/ingestion/robots.py`, `config/crawler.toml`, `tests/rag/ingestion/test_crawler_network_policy.py`, `tests/rag/ingestion/test_crawler_redirects.py`, `tests/rag/ingestion/test_robots.py`, `tests/rag/ingestion/test_crawler_config_validation.py`, `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`, `docs/21_rag/rag_05_01-configuration-reference.md`, `scripts/rag/ingestion/crawler.py`, `tests/rag/ingestion/test_crawler_integration.py`, `tests/rag/ingestion/test_crawler_retry_boundary.py`, `tests/rag/ingestion/test_crawl_persister_lang.py`, `tests/rag/ingestion/test_crawler_targets_file.py`, `tests/rag/ingestion/test_ingestion_freshness.py` — the full list of `File Path` values from `Implementation Target Files` above, once `Frozen`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-002 | Required Changes (block loopback/RFC1918/link-local/IPv6 ULA/metadata unless allowlisted, pin validated IPs); evidence: no ULA/metadata coverage and no pinning, resolution is separate from the connection (`scripts/rag/ingestion/crawler_utils.py:160-183`, docstring `:166-168`) | `scripts/rag/ingestion/crawler_utils.py` | 1 | AC-1 | `tests/rag/ingestion/test_crawler_network_policy.py` | Explicit in issue |
| REQ-001 | Required Changes (validate initial URL and every hop, same-host included); evidence: `host_is_public` is called only for cross-host hops (`scripts/rag/ingestion/http_fetcher.py:172`), same-host hops check only the scheme downgrade, the initial URL is never classified | `scripts/rag/ingestion/http_fetcher.py` | 2 | AC-1, AC-3 | `tests/rag/ingestion/test_crawler_network_policy.py` | Explicit in issue |
| REQ-002 | Required Changes (pin validated IPs with Host and SNI preserved); evidence: the connection is made separately from resolution (`scripts/rag/ingestion/crawler_utils.py:166-168`); no egress firewall exists (operational inspection) | `scripts/rag/ingestion/http_fetcher.py` | 2 | AC-1, AC-3 | `tests/rag/ingestion/test_crawler_network_policy.py` | Explicit in issue |
| REQ-003 | Required Changes (restrict content types, enforce body-size limits before parsing); evidence: no content-type or size check exists, `_build_fetched` parses `response.text` (`scripts/rag/ingestion/http_fetcher.py:195`); 2 MiB default is the owner decision this cycle | `scripts/rag/ingestion/http_fetcher.py` | 2 | AC-1, AC-3 | `tests/rag/ingestion/test_crawler_network_policy.py` | Explicit in issue |
| REQ-001 | Required Changes (route robots.txt through the guarded fetcher without automatic redirects); evidence: `follow_redirects=True` at `scripts/rag/ingestion/robots.py:56` | `scripts/rag/ingestion/robots.py` | 2 | AC-2 | `tests/rag/ingestion/test_robots.py` | Explicit in issue |
| REQ-004 | Required Changes (malformed or unavailable robots.txt behavior match the documented policy); policy decision taken this cycle by the owner: fail-closed disallow-all; UA and host-level rate policy documented | `scripts/rag/ingestion/robots.py` | 2 | AC-2 | `tests/rag/ingestion/test_robots.py` | Explicit in issue |
| REQ-002 | Constraints (the allowlist for intentionally allowed private hosts must be explicit configuration) | `config/crawler.toml` | 2 | AC-4 | `tests/rag/ingestion/test_crawler_config_validation.py` | Explicit in issue |
| REQ-003 | Required Changes (body-size limits); the `max_body_bytes = 2097152` value is the owner decision this cycle | `config/crawler.toml` | 2 | AC-4 | `tests/rag/ingestion/test_crawler_config_validation.py` | Explicit in issue |
| REQ-005 | Required Changes (decide and record the `respect_robots` default); decision recorded this cycle by the owner: opt-in `false` stays, consistent with Constraints | `config/crawler.toml` | 2 | AC-4 | `tests/rag/ingestion/test_crawler_config_validation.py` | Explicit in issue |
| REQ-003 | Testing Expectations (unit tests with a stub resolver and transport for each case) | `tests/rag/ingestion/test_crawler_network_policy.py` | 3 | AC-1, AC-3, AC-4 | `tests/rag/ingestion/test_crawler_network_policy.py` | Explicit in issue |
| REQ-006 | Testing Expectations (IPv4, IPv6, same-host and cross-host redirects, malformed robots.txt, body-size limits); evidence: the issue's named `tests/rag/ingestion/test_crawler_utils.py` does not exist, existing pins are in `tests/rag/ingestion/test_crawler_redirects.py:142-175` | `tests/rag/ingestion/test_crawler_network_policy.py` | 3 | AC-1, AC-3, AC-4 | `tests/rag/ingestion/test_crawler_network_policy.py` | Explicit in issue |
| REQ-001 | Acceptance Criteria; evidence: pins at `tests/rag/ingestion/test_crawler_redirects.py:115-133` observe the same-host-by-scheme-only rule this Plan changes | `tests/rag/ingestion/test_crawler_redirects.py` | 3 | AC-1, AC-4 | `tests/rag/ingestion/test_crawler_redirects.py` | Confirmed by repository evidence |
| REQ-006 | Testing Expectations; evidence: the DNS-stub pins at `tests/rag/ingestion/test_crawler_redirects.py:142-175` must stay green against the pinned connection | `tests/rag/ingestion/test_crawler_redirects.py` | 3 | AC-1, AC-4 | `tests/rag/ingestion/test_crawler_redirects.py` | Confirmed by repository evidence |
| REQ-001 | Acceptance Criteria (cross-host robots redirects under the same policy); evidence: the pin at `tests/rag/ingestion/test_robots.py:144-150` asserts `follow_redirects=True`, the behavior this Plan changes | `tests/rag/ingestion/test_robots.py` | 3 | AC-2, AC-4 | `tests/rag/ingestion/test_robots.py` | Confirmed by repository evidence |
| REQ-004 | Policy decision this cycle; evidence: the pin at `tests/rag/ingestion/test_robots.py:111-114` asserts the allow-all fallback for malformed bodies, flipped to fail-closed | `tests/rag/ingestion/test_robots.py` | 3 | AC-2, AC-4 | `tests/rag/ingestion/test_robots.py` | Confirmed by repository evidence |
| REQ-006 | Testing Expectations (malformed robots.txt case); evidence: existing outcome-table pins at `tests/rag/ingestion/test_robots.py:63`, `:102`, `:154` stay green | `tests/rag/ingestion/test_robots.py` | 3 | AC-2, AC-4 | `tests/rag/ingestion/test_robots.py` | Confirmed by repository evidence |
| REQ-002 | Constraints (explicit configuration allowlist); evidence: required-key pins at `tests/rag/ingestion/test_crawler_config_validation.py:28-54` must include the new key | `tests/rag/ingestion/test_crawler_config_validation.py` | 3 | AC-4 | `tests/rag/ingestion/test_crawler_config_validation.py` | Confirmed by repository evidence |
| REQ-003 | Acceptance Criteria (new keys are required keys); evidence: the same required-key pins must include `max_body_bytes` | `tests/rag/ingestion/test_crawler_config_validation.py` | 3 | AC-4 | `tests/rag/ingestion/test_crawler_config_validation.py` | Confirmed by repository evidence |
| REQ-004 | Documentation Impact (policy, limits, robots default); evidence: `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:89` pins the robots outcome table without a malformed row | `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` | 4 | AC-4 | N/A | Confirmed by repository evidence |
| REQ-006 | Documentation Impact; evidence: the pipeline doc has no hop-coverage statement for same-host hops or the initial URL | `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` | 4 | AC-4 | N/A | Confirmed by repository evidence |
| REQ-007 | Documentation Impact (update the crawler pipeline document for the policy, limits, and the robots default decision) | `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` | 4 | AC-4 | N/A | Explicit in issue |
| REQ-002 | Documentation Impact; evidence: the crawler key list at `docs/21_rag/rag_05_01-configuration-reference.md:33` must gain `allowed_private_hosts` (config-drift gate, `docs/00_governance/governance_04_documentation-checks.md:68`) | `docs/21_rag/rag_05_01-configuration-reference.md` | 4 | AC-4 | N/A | Confirmed by repository evidence |
| REQ-003 | Documentation Impact; evidence: the key list must gain `max_body_bytes` (config-drift gate) | `docs/21_rag/rag_05_01-configuration-reference.md` | 4 | AC-4 | N/A | Confirmed by repository evidence |
| REQ-005 | Documentation Impact (record the `respect_robots` default decision); evidence: `docs/21_rag/rag_05_01-configuration-reference.md:35` documents the opt-in default | `docs/21_rag/rag_05_01-configuration-reference.md` | 4 | AC-4 | N/A | Explicit in issue |
| REQ-007 | Documentation Impact (update the configuration document for the policy, limits, and the robots default decision) | `docs/21_rag/rag_05_01-configuration-reference.md` | 4 | AC-4 | N/A | Explicit in issue |
| REQ-002 | Amendment 2026-12-09: AC-4 makes the new keys required keys; the required-key pins parametrize over this tuple and cannot cover them until it gains the keys (maintainer-approved amendment, 2026-12-09) | scripts/rag/ingestion/crawler.py | Phase 2 | AC-1, AC-4 | tests/rag/ingestion/test_crawler_config_validation.py | Confirmed by repository evidence |
| REQ-003 | Amendment 2026-12-09 (Fallout): the accepted-outcome pins as they stand cannot survive the content-type gate (`:73` sets `resp_mock.headers = {}`, respx defaults to `text/plain`); they are modified to carry an HTML content type and stub name resolution | `tests/rag/ingestion/test_crawler_integration.py` | 3 | AC-3 | `tests/rag/ingestion/test_crawler_integration.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261209-150724 -->
