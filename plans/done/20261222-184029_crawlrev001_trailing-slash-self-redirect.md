# crawlrev001: Refuse a redirect hop that resolves back to the current URL

## Goal
- Make the crawler's page-fetch hop loop refuse a redirect hop whose resolved target equals the current URL, so a server that canonicalizes the trailing slash fails fast with a named reason instead of burning the whole hop budget on identical requests.

## Priority
High

## Scope
- **In-Scope**: the `target == current_url` cycle guard inside the `fetch_html` hop loop; its distinct self-redirect log reason; the end-to-end regression test for the queued-slashless / `Location`-with-slash case; the one-sentence crawler-doc statement of the refusal.
- **Out-of-Scope**: the conditional-header lookup-key mismatch (crawlrev002); the `visited`/budget counter semantics (open ingestrev001 issue); `MAX_REDIRECT_HOPS` value tuning; multi-URL (length > 1) redirect cycles, which stay bounded by the hop cap.
- **Dependencies**: crawlrev010 (landed) — the shared hop vocabulary whose page-loop/robots-loop normalization asymmetry this finding is a consequence of; ragrev012 (landed) — the hop-policy contract (origin and scheme refusals) this change must not alter. No ordering `Depends on` bullet: both are already in the codebase.

## Background
Verified at current source (`ce4c9bee2`):
- `scripts/rag/ingestion/crawler_utils.py` `normalize_url` (`:138`) strips the fragment and trailing slash for queue entries; `resolve_redirect_target` deliberately keeps the slash because the robots path's `robotparser` prefix-rule match changes with it. This asymmetry is pinned by `tests/rag/ingestion/test_crawler_utils_hops.py` (`test_trailing_slash_is_not_stripped`, module docstring "the page loop keeps its own trailing-slash strip") after crawlrev010 landed.
- `scripts/rag/ingestion/http_fetcher.py` `_redirect_target` (`:342-347`) re-applies `.rstrip("/")` to every page-loop hop, and the `fetch_html` loop (`:123-190`, `for _hop in range(MAX_REDIRECT_HOPS): ... current_url = target`) has no `target == current_url` check (checked in Step 2).
- Reproduction (`/tmp/opencode/repro_crawlrev001.py`, respx-mocked, real `HttpFetcher`): queued-form `http://example.com/page`, server 301 `Location: /page/` — 8 requests, 1 unique URL, then `FetchFailed` with the log line "redirect chain exceeds 8 hops, refusing" (checked in Step 2).

## Problem
Any page behind a canonical-trailing-slash redirect is permanently unfetchable: the loop re-requests the identical URL until `MAX_REDIRECT_HOPS` is exhausted, the subtree under it goes undiscovered, and each such URL wastes the full hop budget in identical requests. Servers that canonicalize trailing slashes (Apache `mod_autoindex`, Django `APPEND_SLASH`, most CMSes) therefore fail on every fetch.

## Reason for Change
A redirect chain that returns to the request URL is a cycle, not progress; failing fast on a cycle is the posture the hop-policy work (crawlrev001, ragrev012) already applies to origin and scheme refusals, and no test currently hands the page loop a `Location` whose canonical form equals the normalized queue URL.

## Implementation Intent
Add a cycle guard inside the `fetch_html` hop loop: when the resolved hop target equals the current URL, refuse immediately with `FetchFailed` and log a distinct self-redirect reason at the existing refusal-log point. Keep `resolve_redirect_target` and the robots path untouched. Pin the behavior with an end-to-end regression test and state the refusal in the crawler doc.

## Requirements
- `REQ-001`: In `fetch_html`, a hop whose resolved target equals the current URL returns `FetchFailed` immediately, before the hop policy runs and before any further request; the hop budget is not consumed by the cycle.
- `REQ-002`: The refusal logs a distinct self-redirect reason naming the rule, so operators can tell a cycle apart from hop exhaustion and from the four existing refusal reasons.
- `REQ-003`: A regression test pins the queued-slashless / `Location`-with-slash case end to end through `crawl_site`: exactly one request, self-redirect refusal, nothing persisted.
- `REQ-004`: The crawler documentation states the self-redirect refusal in one sentence alongside the existing hop rules.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/ingestion/http_fetcher.py` | Modify | Add the `target == current_url` cycle guard to the `fetch_html` hop loop with a distinct self-redirect log reason at the refusal-log point | REQ-001, REQ-002 | `fetch_html` loop `for _hop in range(MAX_REDIRECT_HOPS): ... current_url = target` has no guard and `_redirect_target` ends with `.rstrip("/")` (checked in Step 2) | `tests/rag/ingestion/test_crawler_redirects.py` | Verified |
| `tests/rag/ingestion/test_crawler_redirects.py` | Modify | Add the end-to-end self-redirect regression test to `TestCrawlRedirects` | REQ-003 | `TestCrawlRedirects` already drives `crawl_site` under respx with path-bound routes, `stub_dns`, and `_saved_urls(config["rag_src_dir"]) == []` assertions (checked in Step 3) | itself | Verified |
| `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` | Modify | Add the self-redirect refusal reason to the "Redirect Handling" bullet's refusal-reason inventory | REQ-004 | the "Redirect Handling" bullet lists "Each refusal reason names the rule it enforces: `cross-origin hop refused`, `same-host downgrade refused`, `non-public destination`, and `robots denied`" (checked in Step 3) | N/A: doc row checked by the docs-consistency gate | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/rag/ingestion/crawler_utils.py` | `normalize_url` queue-strip and `resolve_redirect_target` keep-the-slash semantics must be preserved unchanged | `scripts/rag/ingestion/http_fetcher.py` / REQ-001 |
| `tests/rag/ingestion/test_crawler_utils_hops.py` | Pins the page-loop/robots-loop normalization asymmetry, the shared hop cap, and multi-hop chain exhaustion; it must stay green unmodified | `tests/rag/ingestion/test_crawler_redirects.py` / REQ-003 |

## Acceptance Criteria
- `AC-1`: The reproduction case (queued slashless `/page`, server 301 `Location: /page/`) produces a distinct self-redirect failure — never hop exhaustion (REQ-001, REQ-002).
- `AC-2`: `tests/rag/ingestion/test_crawler_redirects.py` and `tests/rag/ingestion/test_crawler_utils_hops.py` stay green, including the new regression test (REQ-003).
- `AC-3`: The named doc's "Redirect Handling" bullet states the self-redirect refusal in one sentence alongside the existing hop rules (REQ-004).

## Tests
- `REQ-003`: targeted pytest on `tests/rag/ingestion/test_crawler_redirects.py` and `tests/rag/ingestion/test_crawler_utils_hops.py`; no full-suite run beyond the validation gates' coverage pass. The new test queues the slashless form, answers every request with a 301/303 to the trailing-slash form, and asserts: the route called exactly once, `FetchFailed` handling by `crawl_site` persists nothing, and the log carries the self-redirect reason (caplog).
- Regression guard for the cap behavior: the existing multi-hop chain test in `tests/rag/ingestion/test_crawler_utils_hops.py` (distinct `/hop{n}` targets) must still reach the hop cap, proving the guard fires only on the fixed point.

## Documentation Impact
Required (the Issue's Documentation Impact section): one sentence naming the self-redirect refusal reason in the "Redirect Handling" bullet of `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`, driven by REQ-004. Target doc named via `docs/00_index.md`'s "Document References by Task" mapping (RAG ingestion-crawler row).

## Assumptions
- The Step 8b overlap report of the crawlrev002 Plan flags `scripts/rag/ingestion/http_fetcher.py` and `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` as shared with this Plan; judged compatible there: that Plan changes hop request-header selection, the `get_conditional_headers` docstring, and the freshness sentence — not the refusal-guard region or the refusal-reason inventory this Plan edits — and its `Depends on` bullet sequences it after this Plan.
- The guard route (cycle guard) is the implemented route: the source Issue records it as the default per its AI Implementation Instruction and the review recommendation; the preserve-slash route is not implemented (see Design).
- Only single-URL cycles are guarded; longer cycles stay bounded by `MAX_REDIRECT_HOPS`, whose value and chain-exhaustion message are unchanged.
- The `FetchFailed` return contract is unchanged for callers: `scripts/rag/ingestion/crawler.py` and `scripts/rag/ingestion/orchestrator.py` already handle `FetchFailed` generically, so no consumer changes.

## Unknowns
None: the Issue's guard-vs-preserve-slash open question is resolved by the Issue's own recorded default route (AI Implementation Instruction), and all cited code, tests, and doc text were verified at `ce4c9bee2` in Step 2/3.

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/ingestion/http_fetcher.py` | Modify | Low: one added guard inside the hop loop; only the self-redirect fixed-point path changes behavior | 6 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_crawler_redirects.py` | Modify | Low: one added test case only | 6 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` | Modify | Low: citation, sentence, row or test cases only | 6 | High (100% single author) | not applicable (rsynced) |

## Design
- Route choice: cycle guard inside the hop loop, per the Issue's AI Implementation Instruction. The preserve-slash route would change which URL the page loop requests and contradict the documented normalization asymmetry that `tests/rag/ingestion/test_crawler_utils_hops.py` pins after crawlrev010; the guard keeps `resolve_redirect_target`, `normalize_url`, and the robots path untouched.
- Guard placement: in `fetch_html`, after `target = self._redirect_target(response, current_url)` and its `None` check, before `self._hop_policy(...)` — the cycle is refused before the policy spends a robots lookup on the looping target. Log at the existing refusal point, `logger.error("refused redirect hop: %s (%s)", target, reason)`, with a distinct reason naming the rule (the shape the docs' reason inventory expects: `cross-origin hop refused`, `same-host downgrade refused`, `non-public destination`, `robots denied`). No test asserts any refusal reason string today (verified by search over `tests/`), so the new reason name adds no pinned-count fallout.
- Predictable fallout check (Step 3): module size `wc -c scripts/rag/ingestion/http_fetcher.py` = 15606 B, below the 32768 B gate, so no split row; pinned counts, tool inventory, and generated blocks not affected; `registry/manifests/invariant_coverage.yaml` references `rag.ingestion` but has no redirect rows — not affected. Consumer scan: `fetch_html` keeps its `FetchFailed` contract, so `scripts/rag/ingestion/crawler.py` and `scripts/rag/ingestion/orchestrator.py` are `not affected: contract unchanged`.
- Validation quality baseline (Step 5, recorded without `--fail-under`): full parallel suite with the section 7 marker filter and `--cov=scripts` at `ce4c9bee2` — 20326 passed, 1 skipped; coverage TOTAL 97%; `diff-cover coverage.xml --compare-branch=master` reports no changed lines on the clean tree. The `--fail-under=90` gate applies to the implementation diff.
- Dev notes: reproduction `/tmp/opencode/repro_crawlrev001.py` (`uv run python /tmp/opencode/repro_crawlrev001.py`) currently prints `requests=8 unique_urls={'http://93.184.216.34/page'}` with the cap log line; after the guard it must print a first-hop refusal.

## Implementation steps
1. **Phase 1: Core Logic Implementation**
   - [ ] Add the `target == current_url` cycle guard to the `fetch_html` hop loop in `scripts/rag/ingestion/http_fetcher.py`, returning `FetchFailed` with the distinct self-redirect log reason before `_hop_policy` runs (REQ-001, REQ-002; `scripts/rag/ingestion/http_fetcher.py`)
2. **Phase 2: Regression Test**
   - [ ] Add the self-redirect regression test to `TestCrawlRedirects` in `tests/rag/ingestion/test_crawler_redirects.py`: queued slashless form, 301 `Location` with trailing slash, one request, `FetchFailed`, self-redirect reason in the log, nothing persisted; keep the multi-hop cap test green (REQ-003; `tests/rag/ingestion/test_crawler_redirects.py`)
3. **Phase 3: Documentation & Verification**
   - [ ] Add the one-sentence self-redirect refusal to the "Redirect Handling" bullet in `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` (REQ-004; `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`)
   - [ ] Run the targeted pytest pair, then `uv run python tools/run_validation_gates.py` and the `rules/toolchain.md` section 7 diff-cover sequence; deploy check: no `deploy.sh` change needed (all changed `scripts/` files are rsynced) (REQ-001-REQ-004; `scripts/rag/ingestion/http_fetcher.py`, `tests/rag/ingestion/test_crawler_redirects.py`, `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/http_fetcher.py` | Integration through `TestCrawlRedirects` (respx, stubbed DNS) | `uv run pytest tests/rag/ingestion/test_crawler_redirects.py tests/rag/ingestion/test_crawler_utils_hops.py -q` | New test passes: 1 request, `FetchFailed`, self-redirect reason logged, nothing persisted; both files green including the cap-exhaustion test |
| All changed files | Static gates and diff coverage | `uv run python tools/run_validation_gates.py`, then `uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not integration and not production_paths_allowed and not repo_scan"`, `uv run coverage xml`, `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` | ruff/mypy clean; docs consistency clean for the RAG domain; diff-cover at least 90% on changed `scripts/` lines (baseline 97% TOTAL recorded in Design) |

## Risks
- **Risk**: a redirect that legitimately lands back on the identical normalized URL is refused where the preserve-slash route could have completed a one-hop fetch → **Mitigation**: recorded route choice (Issue's AI Implementation Instruction); the distinct log reason names the rule so operators can diagnose such servers; the refusal is fast and persists nothing.
- **Risk**: multi-URL cycles still burn the hop budget → **Mitigation**: unchanged, capped by `MAX_REDIRECT_HOPS`; named in this Plan's Out-of-Scope, adjacent to the open ingestrev001 budget issue.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: cycle guard in `fetch_html` | Completed | — | 20261222-215800 |  |
| 2 | Phase 2: regression test in `TestCrawlRedirects` | Completed | — | 20261222-215800 |  |
| 3 | Phase 3: doc sentence and verification | Completed | — | 20261222-220146 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261222-194245_01_scripts_rag_ingestion_http_fetcher.py.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261222-194245_03_docs_21_rag_rag_02_02_ingestion_pipeline-crawler.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261221-045555_crawlrev001_trailing-slash-self-redirect.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261222-184029
- **Evidence revision**: ce4c9bee2aba9ebf9eef5b2d75835f809f6ff2b7
- **Related target files**: `scripts/rag/ingestion/http_fetcher.py`, `tests/rag/ingestion/test_crawler_redirects.py`, `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes; missing guard verified at the `fetch_html` hop loop (`checked in Step 2`) | `scripts/rag/ingestion/http_fetcher.py` | 1, 3 | AC-1 | `tests/rag/ingestion/test_crawler_redirects.py` | Confirmed by repository evidence |
| REQ-002 | AI Implementation Instruction; distinct failure reason in the log line; reason inventory verified at `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` (checked in Step 3) | `scripts/rag/ingestion/http_fetcher.py` | 1, 3 | AC-1 | `tests/rag/ingestion/test_crawler_redirects.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes + Testing Expectations; `TestCrawlRedirects` respx/crawl_site harness verified (checked in Step 3) | `tests/rag/ingestion/test_crawler_redirects.py` | 2, 3 | AC-2 | `tests/rag/ingestion/test_crawler_redirects.py` | Confirmed by repository evidence |
| REQ-004 | Documentation Impact; one sentence alongside the existing hop rules | `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` | 3 | AC-3 | Validation plan row 2 | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261222-194245 -->
