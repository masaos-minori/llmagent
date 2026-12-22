# crawlrev004: Bound the body at download time instead of after full buffering

## Goal
- Enforce `max_body_bytes` at download time: abort the response once the running byte total passes the bound, so a lying or absent `Content-Length` cannot drive the crawler process's memory before the refusal happens.

## Priority
Medium

## Scope
- **In-Scope**: the streaming page request in `_request_with_retry`, the bounded body read that replaces the post-buffer check, the per-hop close of redirect/304/refused responses, the streamed-oversize test cases, and the `max_body_bytes` guarantee wording in the config reference.
- **Out-of-Scope**: `max_body_bytes` value tuning; content-type policy; robots body-size handling (`robots.py:156` fetches with its own `client.get`, not the page request helper — confirmed in Step 2); the visited/budget counters (open ingestrev001 issue).
- **Dependencies**: ragrem008 (landed) — the bound's origin, sharpened not reversed; crawlrev003-config (landed) — the required-key contract preserved unchanged.
  - **Depends on**: plans/20261222-184029_crawlrev001_trailing-slash-self-redirect.md and plans/20261222-185256_crawlrev002_conditional-lookup-final-url.md | phase all | both edit the `fetch_html` hop loop that this Plan restructures into the streaming style; implementing them first keeps this Plan's diff symbol-anchored and their refusal/header semantics already settled.

## Background
Verified at current source (`ce4c9bee2`):
- `scripts/rag/ingestion/http_fetcher.py` `_request_with_retry` calls non-streaming `await client.get(...)` (`:208-210`); `fetch_html` then gates the completed response with `_body_within_limit`, whose docstring itself states the read-then-check posture ("a lying header cannot be trusted before the read has happened") (`:325-339`); a refusal logs "refused body size: ... (max_body_bytes ...)" and returns `FetchFailed` (`:167-172`) (checked in Step 2).
- `max_body_bytes` is a required config key (`crawler.py` `_REQUIRED_KEYS` at `:50`) and the doc presents it as an address-policy bound (`docs/21_rag/rag_05_01-configuration-reference.md:35` states only "refused before any parse call", not when bytes are bounded) (checked in Step 2/3).
- The hop loop reads only headers to decide a hop (`_redirect_target` reads `Location`, `:342-347`; `_hop_policy`), but today `client.get` has already buffered the redirect response's body before that decision — the streaming route also removes that buffering (checked in Step 3).
- Existing outcome-level pins that must stay green: `test_oversized_body_refused_via_content_length` (`test_crawler_network_policy.py:305`), `test_lying_content_length_refused_by_read_length` (`:328`), `test_unparseable_content_length_falls_back_to_read_length` (`:444`), and the retry posture tests in `tests/rag/ingestion/test_crawler_retry_boundary.py` (`test_retry_on_503_then_succeeds` `:63`); no test references `_body_within_limit` or `_request_with_retry` by name (`rg` over `tests/` matches none) (checked in Step 3).
- `robots.py` fetches `robots.txt` with its own `client.get` at `:156` — the page request helper is not shared, so the Issue's robots carve-out keeps robots out of scope (checked in Step 3).

## Problem
A misbehaving or hostile crawl target can drive the crawler's memory use without bound: the cap is checked only after httpx has downloaded and buffered the full body, so the bound named `max_body_bytes` caps parsing, not memory.

## Reason for Change
The guard's documented purpose (a byte cap presented as a network bound) should match its enforcement point: the refusal should happen at or before the point the oversized bytes would be fully buffered.

## Implementation Intent
Issue instruction followed: prefer the streaming route. Switch the page request to a streaming send with an incremental byte cap that aborts once the running total exceeds `max_body_bytes`, pre-close on an over-cap `Content-Length`, and state in `_body_within_limit`'s docstring which guarantee the new enforcement provides.

## Requirements
- `REQ-001`: The page request is issued as a streaming request; the body is read incrementally and the fetch aborts (refusal, `FetchFailed`) as soon as the running total exceeds `max_body_bytes`; an over-cap `Content-Length` closes the response before its body is read.
- `REQ-002`: Retry posture and `FetchFailed` classification are unchanged: retries on transport/4xx/5xx errors (error responses closed before the next attempt), `FetchFailed` after retry exhaustion, and the distinct "refused body size" log reason preserved.
- `REQ-003`: Redirect-hop handling keeps working with the streaming request style: hop decisions read only headers, and a redirect or 304 response is closed without reading its body.
- `REQ-004`: Tests cover oversized `Content-Length`, lying/absent `Content-Length`, and a streamed oversized body; the existing body-bound and retry posture pins stay green.
- `REQ-005`: `docs/21_rag/rag_05_01-configuration-reference.md` states the enforced guarantee of `max_body_bytes` after the change (download bound, not parse bound).

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/ingestion/http_fetcher.py` | Modify | Streaming send in `_request_with_retry`; bounded body read replacing the post-buffer check in `_body_within_limit`; per-hop close of redirect/304/refused responses; docstring states the guarantee | REQ-001, REQ-002, REQ-003 | non-streaming `client.get` at `:208-210`; post-buffer `_body_within_limit` at `:325-339`; header-only hop decision at `:342-347` (checked in Step 2) | `tests/rag/ingestion/test_crawler_network_policy.py` | Verified |
| `tests/rag/ingestion/test_crawler_network_policy.py` | Modify | Add the streamed-oversize abort cases (lying/absent `Content-Length`, streamed oversized body) beside the existing body-bound class | REQ-004 | existing pins at `:305`, `:328`, `:444` show the class and respx harness (checked in Step 3) | itself | Verified |
| `docs/21_rag/rag_05_01-configuration-reference.md` | Modify | Rewrite the `max_body_bytes` bullet to name the download-time guarantee | REQ-005 | current wording states only "refused before any parse call" at `:35` (checked in Step 3) | N/A: doc row checked by the docs-consistency gate | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tests/rag/ingestion/test_crawler_retry_boundary.py` | Retry posture pins (`:63` onward) must stay green unmodified under the streaming helper | `scripts/rag/ingestion/http_fetcher.py` / REQ-002 |
| `tests/rag/ingestion/test_crawler_redirects.py` | Hop-policy and redirect pins must stay green with the streaming request style | `scripts/rag/ingestion/http_fetcher.py` / REQ-003 |
| `scripts/rag/ingestion/robots.py` | Own `client.get` at `:156`: proves the robots path is a separate helper and stays out of scope | — |
| `scripts/rag/ingestion/crawler.py` | `_REQUIRED_KEYS` (`:50`) unchanged — the required-key contract the Issue pins | — |
| `plans/20261222-184029_crawlrev001_trailing-slash-self-redirect.md` | Ordered Plan editing the same hop loop first (cycle guard) | `scripts/rag/ingestion/http_fetcher.py` / REQ-003 |
| `plans/20261222-185256_crawlrev002_conditional-lookup-final-url.md` | Ordered Plan editing the same hop loop (hop header re-lookup) | `scripts/rag/ingestion/http_fetcher.py` / REQ-001 |

## Acceptance Criteria
- `AC-1`: A streamed oversized body test shows the fetch aborts without the crawler holding the full body: the request to a body far above `max_body_bytes` with a lying or absent `Content-Length` yields `FetchFailed` with the "refused body size" reason, one request issued, and the bounded read observable at the stream-abort path (REQ-001, REQ-004).
- `AC-2`: The three pinned cases pass: over-cap `Content-Length` closes the response before body read; lying/absent `Content-Length` aborts at the running total; a streamed oversized body is refused — and the existing pins in `test_crawler_network_policy.py` and `test_crawler_retry_boundary.py` (`test_retry_on_503_then_succeeds`) stay green (REQ-002, REQ-004).
- `AC-3`: The redirect pins in `tests/rag/ingestion/test_crawler_redirects.py` and the hop tests in `test_crawler_network_policy.py` stay green, and the hop decision code path closes the redirect response without reading its body (REQ-003).
- `AC-4`: The `max_body_bytes` bullet in `rag_05_01` names the download-time guarantee in its wording (REQ-005).

## Tests
- `REQ-004`: targeted pytest on `tests/rag/ingestion/test_crawler_network_policy.py`, `tests/rag/ingestion/test_crawler_retry_boundary.py`, and `tests/rag/ingestion/test_crawler_redirects.py`; no full-suite run beyond the validation gates' coverage pass. New cases in `test_crawler_network_policy.py` drive `fetch_html` through respx with `max_body_bytes = 100` and bodies of several kilobytes: (a) lying `Content-Length` below the bound → abort mid-stream, `FetchFailed`, "refused body size" log, exactly one request; (b) absent `Content-Length`, oversized body → same outcome; (c) over-cap `Content-Length` → refusal with the body never read (observable through the response-close path). The abort path is the observable proxy for "not held in memory" per the Issue's AC.
- Regression pins: `test_oversized_body_refused_via_content_length`, `test_lying_content_length_refused_by_read_length`, `test_unparseable_content_length_falls_back_to_read_length`, `test_retry_on_503_then_succeeds`, and the redirect pins keep their current outcome-level assertions; the streaming change must not alter `FetchFailed` classification or log reasons.

## Documentation Impact
Required: the `max_body_bytes` bullet in `docs/21_rag/rag_05_01-configuration-reference.md` (`:35`) is rewritten to state the enforced guarantee (bounded download, abort past the cap, pre-close on over-cap `Content-Length`) instead of only the before-parse refusal (driven by REQ-005). Target doc named via `docs/00_index.md`'s "Document References by Task" mapping (RAG configuration-reference row).

## Assumptions
- The Step 8b overlap report flags `scripts/rag/ingestion/http_fetcher.py` as shared with the crawlrev001 and crawlrev002 Plans; judged compatible: that pair adds a refusal guard after the hop target is computed and per-hop request-header selection, this Plan changes the request style (`send(stream=True)`) and the body-read path — the guard's and header lookup's symbols stay where they are; implementation order is pinned by the `Depends on` bullets (crawlrev001, then crawlrev002, then this Plan).
- The Issue's `Needs confirmation` sizing choice was decided in planning per the Issue's own AI Implementation Instruction and AC analysis: the streaming route is implemented; the smaller pre-close-only alternative was rejected because a lying/absent `Content-Length` cannot be bounded without a streaming read, so it cannot satisfy the Issue's Required Changes and AC-1 (recorded in Design and Unknowns UNK-01).
- Streaming is implemented with `client.build_request` + `client.send(request, stream=True)` (not the `client.stream(...)` context manager) so `_request_with_retry` keeps returning a Response the hop loop owns; the hop loop closes every acquired response on every exit path (redirect hop, 304, refusals, final body read).
- The bounded read accumulates chunks itself and hands the body to `_build_fetched` as bytes, so `_build_fetched` does not depend on a fully buffered `response.text`; the content-type gate order (headers before body) is unchanged.
- respx (already the test transport) serves streaming responses through httpx's mock transport, so the existing harness style extends to the new cases without a new test framework.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the owner accepts the streaming rewrite's diff size (the Issue's `Needs confirmation` sizing choice) | No recorded owner approval beyond the Issue's AI Implementation Instruction | Proceed with the recommended streaming route per the Issue instruction and the Design's AC-feasibility analysis (pre-close-only cannot bound a lying `Content-Length`); an owner veto before implementation re-scopes to the pre-close route plus a documented weaker guarantee | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/ingestion/http_fetcher.py` | Modify | Medium: request helper and body-read internals of `fetch_html`; public result types and log reasons unchanged | 6 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_crawler_network_policy.py` | Modify | Low: added test cases only | 5 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_05_01-configuration-reference.md` | Modify | Low: citation, sentence, row or test cases only | 13 | High (100% single author) | not applicable (rsynced) |

## Design
Path A classification (3 target files; private-method restructuring, no public interface-signature or schema change). Direct-verification inspection:
- Route decision (Issue's open choice, resolved per its AI Implementation Instruction "prefer the streaming route if it does not complicate the redirect-hop loop's header access"): streaming. Header access is not complicated — headers arrive before any body read with `stream=True`, and the hop loop already reads only headers for hop decisions (`:342-347`, `:160-166`). Alternative — pre-close on a trusted `Content-Length` with the non-streaming request kept — rejected: a lying or absent `Content-Length` (the Issue's named exposure) cannot be bounded without an incremental read, so the alternative cannot satisfy the Required Changes or AC-1.
- Resource lifecycle: `send(stream=True)` transfers body-stream ownership to the caller, so every acquired response must be closed on every path (retry attempts close the error response before the next try; hop-loop exits close the redirect/304/refusal responses; the bounded read closes at completion or abort). This is the change's main new invariant and is pinned by the outcome tests plus the review of the read/close paths at implementation.
- Compatibility: `fetch_html`'s public contract (`Fetched`/`NotModified`/`FetchFailed`, log reasons "refused body size", "refused content type", hop-refusal reasons) is unchanged; `get_conditional_headers`, `_hop_policy`, and `_redirect_target` are untouched; `_body_within_limit` becomes the async bounded reader whose docstring states the enforcement point (Issue instruction to document the choice there).
- Predictable fallout check (Step 3): `http_fetcher.py` is 15606 B (headroom 17162 B); no test references the private helpers by name (Step 2 evidence); `registry/manifests/invariant_coverage.yaml` has no `max_body_bytes` or body-size rows — not affected; tool inventory and generated blocks not affected.
- Validation quality baseline (recorded at `ce4c9bee2` with the crawlrev001 cycle): full parallel suite with the section 7 marker filter and `--cov=scripts` — 20326 passed, 1 skipped; coverage TOTAL 97%; `diff-cover coverage.xml --compare-branch=master` reports no changed lines on the clean tree. The `--fail-under=90` gate applies to the implementation diff.

## Implementation steps
1. **Phase 1: Core Logic**
   - [ ] Switch `_request_with_retry` to `build_request` + `send(stream=True)` with close-before-retry, add the bounded body read replacing `_body_within_limit`'s post-buffer check (docstring states the guarantee), and close redirect/304/refused responses in the `fetch_html` hop loop (REQ-001, REQ-002, REQ-003; `scripts/rag/ingestion/http_fetcher.py`)
2. **Phase 2: Regression Test**
   - [ ] Add the three streamed body-bound cases to `tests/rag/ingestion/test_crawler_network_policy.py` and keep `test_crawler_retry_boundary.py` and `test_crawler_redirects.py` pins green (REQ-004; `tests/rag/ingestion/test_crawler_network_policy.py`)
3. **Phase 3: Documentation & Verification**
   - [ ] Rewrite the `max_body_bytes` bullet in `docs/21_rag/rag_05_01-configuration-reference.md` to state the download-time guarantee (REQ-005; `docs/21_rag/rag_05_01-configuration-reference.md`)
   - [ ] Run the targeted pytest trio, then `uv run python tools/run_validation_gates.py` and the `rules/toolchain.md` section 7 diff-cover sequence; deploy check: no `deploy.sh` change needed (the changed `scripts/` file is rsynced) (REQ-001-REQ-005; `scripts/rag/ingestion/http_fetcher.py`, `tests/rag/ingestion/test_crawler_network_policy.py`, `docs/21_rag/rag_05_01-configuration-reference.md`)

### Release units
N/A: no release unit — Phase 1 changes enforcement behavior directly and is only landed with Phase 2's tests in the same validated change.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/http_fetcher.py` | Integration through `fetch_html` with respx streaming fixtures | `uv run pytest tests/rag/ingestion/test_crawler_network_policy.py tests/rag/ingestion/test_crawler_retry_boundary.py tests/rag/ingestion/test_crawler_redirects.py -q` | New body-bound cases pass (AC-1, AC-2); existing body/retry/redirect pins green (AC-2, AC-3) |
| All changed files | Static gates and diff coverage | `uv run python tools/run_validation_gates.py`, then `uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not integration and not production_paths_allowed and not repo_scan"`, `uv run coverage xml`, `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` | ruff/mypy clean; docs consistency clean for the RAG domain; diff-cover at least 90% on changed `scripts/` lines (baseline 97% TOTAL recorded in Design) |

## Risks
- **Risk**: an unclosed body stream leaks a connection (stream ownership moves to the caller) → **Mitigation**: every acquired response is closed on every exit path (retry, refusals, redirect hops, bounded read); the retry-boundary and integration tests already assert one-client-per-crawl and per-request outcomes, and the implementation review enumerates the close paths.
- **Risk**: respx streaming semantics differ from the mock's non-streaming path and change test observability (e.g. `Content-Length` synthesis) → **Mitigation**: the new cases assert only outcome-level facts (`FetchFailed`, log reason, request count), the same style as the existing pins, and the lying-`Content-Length` case pins explicit headers.
- **Risk**: the three Plans sharing `fetch_html` (crawlrev001, crawlrev002, this one) create textual conflicts during implementation → **Mitigation**: `Depends on` ordering (guard, then header re-lookup, then streaming restructure) and symbol-anchored procedure steps, not line numbers.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: streaming request + bounded body read | Completed | 20261222-230500 | 20261222-233200 | implemented by procedure 20261222-195804_01; targeted trio 58 passed, gates Pass, mutation check caught |
| 2 | Phase 2: streamed body-bound test cases | Completed | 20261222-231300 | 20261222-233200 | two streamed body-bound cases added; full filtered suite Pass, diff-cover Pass |
| 3 | Phase 3: config-reference doc and verification | Completed | — | 20261222-234000 | config-reference guarantee sentence rewritten by procedure 20261222-195804_03; docs gates Pass |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261222-195804_01_scripts_rag_ingestion_http_fetcher.py.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261222-195804_03_docs_21_rag_rag_05_01-configuration-reference.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261221-045558_crawlrev004_post-download-body-cap.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261222-190401
- **Evidence revision**: ce4c9bee2aba9ebf9eef5b2d75835f809f6ff2b7
- **Related target files**: `scripts/rag/ingestion/http_fetcher.py`, `tests/rag/ingestion/test_crawler_network_policy.py`, `docs/21_rag/rag_05_01-configuration-reference.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes + Implementation Intent; post-buffer posture verified at `scripts/rag/ingestion/http_fetcher.py:208-210` `:325-339` (checked in Step 2) | `scripts/rag/ingestion/http_fetcher.py` | 1, 3 | AC-1 | `tests/rag/ingestion/test_crawler_network_policy.py` | Confirmed by repository evidence |
| REQ-002 | Constraints; retry posture verified at `scripts/rag/ingestion/http_fetcher.py:206-222` and pinned at `tests/rag/ingestion/test_crawler_retry_boundary.py:63` (checked in Step 2/3) | `scripts/rag/ingestion/http_fetcher.py` | 1, 3 | AC-2 | `tests/rag/ingestion/test_crawler_network_policy.py` | Confirmed by repository evidence |
| REQ-003 | Constraints; header-only hop decision verified at `scripts/rag/ingestion/http_fetcher.py:342-347` `:160-166` (checked in Step 3) | `scripts/rag/ingestion/http_fetcher.py` | 1, 3 | AC-3 | `tests/rag/ingestion/test_crawler_network_policy.py` | Confirmed by repository evidence |
| REQ-004 | Required Changes + Acceptance Criteria; existing body-bound pins verified at `tests/rag/ingestion/test_crawler_network_policy.py:305` `:328` `:444` (checked in Step 3) | `tests/rag/ingestion/test_crawler_network_policy.py` | 2, 3 | AC-1, AC-2 | `tests/rag/ingestion/test_crawler_network_policy.py` | Explicit in issue |
| REQ-005 | Documentation Impact; current wording verified at `docs/21_rag/rag_05_01-configuration-reference.md:35` (checked in Step 3) | `docs/21_rag/rag_05_01-configuration-reference.md` | 3 | AC-4 | Validation plan row 2 | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261222-195804 -->
