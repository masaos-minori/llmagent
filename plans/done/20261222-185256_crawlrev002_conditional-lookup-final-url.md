# crawlrev002: Look up conditional headers by the URL the document was persisted under

## Goal
- Make the freshness lookup key describe the same identity as the persist key, so a re-crawl of a URL that redirects to a different path sends the stored validators to the resolved URL and answers 304 instead of re-downloading the page and its hop targets.

## Priority
Medium

## Scope
- **In-Scope**: hop-target conditional re-lookup inside `fetch_html`; the orchestrator passing its session-bound lookup to `fetch_html`; the identity rule stated in the `get_conditional_headers` docstring; the second-run redirect 304 regression test; the one-sentence doc fix naming which URL the lookup keys on.
- **Out-of-Scope**: the `visited`/budget counter semantics (open ingestrev001 issue); ETag/last-modified parsing rules; the self-redirect cycle defect (crawlrev001, planned separately — this Plan sequences after it); the NotModified link-discovery re-fetch semantics established by ragrev011.
- **Dependencies**: crawlrev006 (landed) — the lookup-ownership fix this Plan keeps while re-keying the hop lookup; ragrev011 (landed) — the freshness mechanism this restores for redirecting URLs; ragrev012 (landed) — persist under `final_url`, unchanged; ingestrev001 (open) — adjacent redirect handling, no ordering need.
  - **Depends on**: plans/20261222-184029_crawlrev001_trailing-slash-self-redirect.md | phase all | shared `fetch_html` hop-loop edit region and the source Issue's deliberate-order instruction: the cycle guard lands first so cycle-trapped pages persist at all and this re-key's observable effect is testable on production crawl traffic.

## Background
Verified at current source (`ce4c9bee2`):
- `scripts/rag/ingestion/orchestrator.py` `_process_crawl_url_async` calls `get_conditional_headers(url, db=session.session_db)` with the queue URL (`:250-252`) and persists via `save_http(final_url, ...)` with `final_url = result.final_url` (`:269`, `:287`). `scripts/rag/ingestion/http_fetcher.py` `get_conditional_headers` runs `SELECT etag, last_modified FROM documents WHERE url = ?` on the caller's URL (`:370-372`). A hop from `/a` to `/b` stores the row under `/b`; the next run looks up `/a` (checked in Step 2).
- Hop requests today reuse `req_headers` built once from the pre-fetch lookup (`fetch_html` `:119`, request at `:144-149`), so a validator row found under `/a` is today sent on requests to every hop target — a cross-key side effect the re-lookup also corrects (checked in Step 3).
- `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` "Redirect Handling" states today's miss as behavior: "a redirected page is looked up under the requested URL on the next run and re-fetched by the freshness check" (`:99`, checked in Step 3).
- Operational inspection (Path B): the production `documents` table is empty — `sqlite3 mode=ro` on `/opt/llm/db/rag.sqlite` reports `COUNT(*) = 0`; `documents.url` is `TEXT NOT NULL UNIQUE` (schema read in Step 5). A lock check (`fuser`) was not run because the tool is unavailable on this host; no crawl process was active during the read.
- Adversarial finding on the Issue's test areas: `tests/rag/ingestion/test_ingestion_freshness.py` holds only file-path freshness tests (`TestIsFileUnchanged`, `TestCrawlFilePayload`, `TestDecideExistingDocumentFreshness`); every HTTP 304/conditional harness lives in `tests/rag/ingestion/test_crawler_integration.py` (`TestNotModifiedLinkDiscovery` `:962`, conditional pins `:607-921`, `_seed_documents` `:809`), so the redirect 304 test belongs there (checked in Step 3).

## Problem
Every re-crawl of a redirecting URL re-downloads the page (and its hop targets) in full: the freshness lookup key misses the persist key, defeating the mechanism ragrev011/ragrev018 built for exactly this traffic.

## Reason for Change
The freshness lookup and the persist key must describe the same identity; today the code writes one key and reads another.

## Implementation Intent
Re-run the conditional-header lookup against the resolved hop target before the hop request, keeping `get_conditional_headers` as the single lookup owner on the caller's already-open connection. Do not persist an alias and do not change the persist key.

## Requirements
- `REQ-001`: `fetch_html` consults the caller-supplied conditional lookup for each redirect target before issuing the hop request; a target with a stored validator row is requested conditionally, and its 304 yields `NotModified` through the existing result path.
- `REQ-002`: The orchestrator supplies the lookup bound to the session connection; no per-hop connection is opened, closed, or re-configured (crawlrev006 ownership unchanged), and the pre-fetch lookup on the queue URL keeps its current behavior.
- `REQ-003`: The `get_conditional_headers` docstring states the identity rule: the lookup follows the URL the fetch resolved to (re-lookup route), with no alias of the pre-redirect URL.
- `REQ-004`: A test drives two crawl runs over a redirecting fixture: run 1 persists `/b` with its etag; run 2's hop request to `/b` carries `If-None-Match` and the run treats the URL as not modified; nothing is re-persisted.
- `REQ-005`: The crawler doc names which URL the freshness lookup keys on (the resolved final URL), replacing the sentence that describes today's lookup under the requested URL.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/ingestion/http_fetcher.py` | Modify | Add the hop-target conditional re-lookup to the `fetch_html` loop and state the identity rule in the `get_conditional_headers` docstring | REQ-001, REQ-003 | `fetch_html` reuses `req_headers` for every hop (`:119`, `:144-149`) and `get_conditional_headers` keys on the caller's URL (`:370-372`) (checked in Step 2) | `tests/rag/ingestion/test_crawler_integration.py` | Verified |
| `scripts/rag/ingestion/orchestrator.py` | Modify | Pass the session-bound conditional lookup into `fetch_html` at the lookup/persist call site | REQ-002 | lookup at `:250-252` with the queue URL and persist at `:269`/`:287` with `final_url` (checked in Step 2) | `tests/rag/ingestion/test_crawler_integration.py` | Verified |
| `tests/rag/ingestion/test_crawler_integration.py` | Modify | Add the two-run redirect 304 regression test beside the existing NotModified harness | REQ-004 | `TestNotModifiedLinkDiscovery` at `:962` and the `_seed_documents` seed helper at `:809` provide the harness (checked in Step 3) | itself | Verified |
| `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` | Modify | Rewrite the "Redirect Handling" freshness sentence to name the resolved final URL as the lookup key | REQ-005 | the bullet reads "a redirected page is looked up under the requested URL on the next run and re-fetched by the freshness check" at `:99` (checked in Step 3) | N/A: doc row checked by the docs-consistency gate | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/rag/ingestion/crawl_persister.py` | `save_http` persists under `final_url` unchanged; the rejected alias route would have added a row here | `scripts/rag/ingestion/http_fetcher.py` / REQ-001 |
| `tests/rag/ingestion/test_ingestion_freshness.py` | Named by the Issue's Testing Expectations but holds only file-path freshness tests; it must stay green unmodified | `tests/rag/ingestion/test_crawler_integration.py` / REQ-004 |
| `tests/rag/ingestion/test_crawler_redirects.py` | Hop-policy and persist pins that must stay green | `scripts/rag/ingestion/http_fetcher.py` / REQ-001 |
| `plans/20261222-184029_crawlrev001_trailing-slash-self-redirect.md` | The ordered Plan that edits the same hop loop first (cycle guard) | `scripts/rag/ingestion/http_fetcher.py` / REQ-001 |

## Acceptance Criteria
- `AC-1`: The two-run redirect test asserts the not-modified outcome on the second run: the hop request to `/b` carries `If-None-Match` and nothing is re-persisted (REQ-001, REQ-004).
- `AC-2`: The existing conditional/freshness pins stay green unmodified except as the new behavior requires: `TestSessionDbParameter`, `TestSessionConnectionLifecycle` (one open/one close per session), `TestNotModifiedLinkDiscovery`, and `tests/rag/ingestion/test_crawler_redirects.py` (REQ-002).
- `AC-3`: The named doc's "Redirect Handling" bullet names the resolved final URL as the lookup key in one sentence (REQ-005).
- `AC-4`: The `get_conditional_headers` docstring states the re-lookup identity rule (REQ-003).

## Tests
- `REQ-004`: targeted pytest on `tests/rag/ingestion/test_crawler_integration.py` and `tests/rag/ingestion/test_crawler_redirects.py`; no full-suite run beyond the validation gates' coverage pass. The new test runs `crawl_site` twice against one respx fixture (`/a` answers 301 `Location: /b`; `/b` answers 200 with an `ETag` in run 1 and asserts the request's `If-None-Match` in run 2), asserting the second run takes the not-modified path and the persisted row is unchanged.
- Regression pins: `test_one_open_one_close_per_session` and `test_headers_lookup_uses_session_connection` keep their single-connection and queue-URL pre-lookup assertions; the new test must not add a connection open.

## Documentation Impact
Required: the "Redirect Handling" freshness sentence in `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` is rewritten to name the resolved final URL as the lookup key (driven by REQ-005). Target doc named via `docs/00_index.md`'s "Document References by Task" mapping (RAG ingestion-crawler row).

## Assumptions
- The Step 8b overlap report flags `scripts/rag/ingestion/http_fetcher.py` and `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` as shared with the crawlrev001 Plan; judged compatible: that Plan adds a refusal guard after the hop target is computed and names a new refusal reason, this Plan changes hop request-header selection and the `get_conditional_headers` docstring and rewrites the freshness sentence — different regions of the same loop/bullet, sequenced by the `Depends on` bullet above.
- The Issue's lookup-count constraint ("must not regress into extra per-page queries") is read as: a non-redirect page keeps exactly one freshness read per fetch, and hop pages add at most one indexed read per different-path hop on the same session connection. Strict one-read-even-for-redirect-fetches is only achievable through the alias route (a DB read cannot know the hop target before the 301), which the Issue reserves for an explicit owner request.
- The re-lookup applies only when the hop target differs from the current URL; the pre-fetch lookup on the queue URL keeps its behavior and its existing test pins.
- `Fetched`/`NotModified` result contracts are unchanged, so `scripts/rag/ingestion/crawler.py` and `scripts/rag/ingestion/link_discovery.py` need no changes.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Operational frequency: the share of production crawl targets whose `Location` lands on a different path (the Issue's `Needs confirmation`) | Production `documents` table is empty (`COUNT(*) = 0`, read-only query in Step 5), so the share is unmeasurable now | Owner measures `documents.url` values or crawl logs after the first production crawl run; Priority stays Medium | False |
| UNK-02 | Ordered dependency crawlrev001 is Frozen but not yet implemented (all its Execution Status rows Pending) and edits the same `fetch_html` hop-loop region | Its implementation status until it lands | The `Depends on` bullet above: implement `plans/20261222-184029_crawlrev001_trailing-slash-self-redirect.md` first | False |
| UNK-03 | Adjacent open dependency ingestrev001 (redirect budget counters) | Its issue stays open in `issues/` | No file or contract this Plan targets depends on it; `issues/20261221-043850_ingestrev001_redirect-budget-inflation.md` | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/ingestion/http_fetcher.py` | Modify | Medium: `fetch_html` gains one optional lookup parameter and per-hop header selection; its only production caller is the orchestrator | 6 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/orchestrator.py` | Modify | Low: one added argument at one call site | 9 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_crawler_integration.py` | Modify | Low: one added test case only | 7 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` | Modify | Low: citation, sentence, row or test cases only | 6 | High (100% single author) | not applicable (rsynced) |

## Design
Path B analyses (architecture, dependency graphing, historical, operational) completed in Step 5:
- Route decision (Issue's open choice, resolved per its AI Implementation Instruction): re-lookup-after-hop-resolution. Alternative — persist an alias of the pre-redirect URL and look up both — rejected: `documents.url` is a UNIQUE-keyed retrieval table (schema read in Step 5), so an alias needs a new table/column (persisted-schema check would apply: `rules/persisted-schema-change.md`), and the Issue reserves the alias route for an explicit owner request to keep the pre-redirect URL queryable, which was not made. Compatibility impact of the chosen route: `fetch_html` gains an optional keyword parameter defaulting to None, so every existing call signature keeps working; the dependency graph shows exactly one production caller (`rg`: `fetch_html(` in `scripts/` matches only `orchestrator.py` and the module itself) and no other consumer of `get_conditional_headers` besides the orchestrator call site and tests.
- Import-linter: `uv run lint-imports` at Step 5 reports 10 contracts kept, 0 broken; the change adds no cross-layer import (`http_fetcher` already imports only `crawler_utils` and stdlib; the lookup arrives as a callable parameter, so no new module dependency).
- Predictable fallout check (Step 3): module sizes `http_fetcher.py` 15606 B and `orchestrator.py` (under the 32768 B gate) — after the guard from crawlrev001 lands, both stay below; no split row. Pinned counts: `tests/` assert no refusal-reason strings and no `fetch_html` signature arity that the optional parameter would break (verified by search in Step 3); tool inventory and generated blocks not affected; `registry/manifests/invariant_coverage.yaml` has no conditional-header rows — not affected.
- Secondary correction in scope: hop requests today carry the pre-fetch lookup's validators (keyed to the queue URL) on every hop (`:119`, `:144-149`); the per-hop re-lookup replaces them with the target's own validators.
- Validation quality baseline (Step 5, recorded without `--fail-under`): full parallel suite with the section 7 marker filter and `--cov=scripts` at `ce4c9bee2` — 20326 passed, 1 skipped; coverage TOTAL 97%; `diff-cover coverage.xml --compare-branch=master` reports no changed lines on the clean tree. The `--fail-under=90` gate applies to the implementation diff.
- Persisted schema check: not applicable to the chosen route (no DDL, no schema version change); recorded because the rejected alias route would have triggered it.

## Implementation steps
1. **Phase 1: Core Logic — fetcher**
   - [ ] Add the optional conditional-lookup parameter to `fetch_html` in `scripts/rag/ingestion/http_fetcher.py`, re-lookup each different-path hop target before its request, take the 304 through the existing `NotModified` path, and state the identity rule in the `get_conditional_headers` docstring (REQ-001, REQ-003; `scripts/rag/ingestion/http_fetcher.py`)
2. **Phase 2: Core Logic — call site**
   - [ ] Pass the session-bound lookup from `_process_crawl_url_async` in `scripts/rag/ingestion/orchestrator.py` into `fetch_html`, keeping the pre-fetch lookup and the one-open/one-close session semantics (REQ-002; `scripts/rag/ingestion/orchestrator.py`)
3. **Phase 3: Regression Test**
   - [ ] Add the two-run redirect 304 test to `tests/rag/ingestion/test_crawler_integration.py` and keep `TestSessionConnectionLifecycle`, `TestSessionDbParameter`, `TestNotModifiedLinkDiscovery`, and `tests/rag/ingestion/test_crawler_redirects.py` green (REQ-004; `tests/rag/ingestion/test_crawler_integration.py`)
4. **Phase 4: Documentation & Verification**
   - [ ] Rewrite the freshness sentence in the "Redirect Handling" bullet of `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` to name the resolved final URL as the lookup key (REQ-005; `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`)
   - [ ] Run the targeted pytest pair, then `uv run python tools/run_validation_gates.py` and the `rules/toolchain.md` section 7 diff-cover sequence; deploy check: no `deploy.sh` change needed (all changed `scripts/` files are rsynced) (REQ-001-REQ-005; `scripts/rag/ingestion/http_fetcher.py`, `scripts/rag/ingestion/orchestrator.py`, `tests/rag/ingestion/test_crawler_integration.py`, `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`)

### Release units
N/A: no release unit — Phase 1 lands inert (optional parameter unused until Phase 2 wires it), and every phase passes validation alone.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/http_fetcher.py`, `scripts/rag/ingestion/orchestrator.py` | Integration through `crawl_site` with respx and the seeded `documents` table | `uv run pytest tests/rag/ingestion/test_crawler_integration.py tests/rag/ingestion/test_crawler_redirects.py -q` | New two-run test passes: run 2 sends `If-None-Match` on the hop to `/b` and takes the not-modified path; existing pins green |
| All changed files | Static gates and diff coverage | `uv run python tools/run_validation_gates.py`, then `uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not integration and not production_paths_allowed and not repo_scan"`, `uv run coverage xml`, `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` | ruff/mypy clean; docs consistency clean for the RAG domain; diff-cover at least 90% on changed `scripts/` lines (baseline 97% TOTAL recorded in Design) |

## Risks
- **Risk**: per-hop lookups add DB reads for redirecting pages → **Mitigation**: at most one indexed read per different-path hop on the already-open session connection (no new opens, pinned by `test_one_open_one_close_per_session`); non-redirect pages keep exactly one read; likelihood bounded by hop count already capped by `MAX_REDIRECT_HOPS`.
- **Risk**: a 304 on the main fetch does not skip the NotModified link-discovery re-fetch (ragrev011 semantics), so the body is still downloaded once below the depth bound → **Mitigation**: unchanged by design and named Out-of-Scope; the restored 304 removes re-persist, re-ingest, and the freshness-check re-fetch of the hop chain.
- **Risk**: the shared `fetch_html` hop-loop region with the crawlrev001 Plan invites textual conflicts during implementation → **Mitigation**: `Depends on` ordering (crawlrev001 first) and symbol-anchored procedure steps, not line numbers.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: `fetch_html` hop re-lookup and docstring | Completed | — | 20261222-223431 |  |
| 2 | Phase 2: orchestrator passes the session-bound lookup | Completed | — | 20261222-223435 |  |
| 3 | Phase 3: two-run redirect 304 test | Completed | — | 20261222-223438 |  |
| 4 | Phase 4: doc sentence and verification | Completed | — | 20261222-223612 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261222-194921_01_scripts_rag_ingestion_http_fetcher.py.md | 1,4 | Procedure | Completed | — | — |
| implementations/20261222-194921_02_scripts_rag_ingestion_orchestrator.py.md | 2,4 | Procedure | Completed | — | — |
| implementations/20261222-194921_03_tests_rag_ingestion_test_crawler_integration.py.md | 3,4 | Procedure | Completed | — | — |
| implementations/20261222-194921_04_docs_21_rag_rag_02_02_ingestion_pipeline-crawler.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261221-045556_crawlrev002_conditional-lookup-final-url.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261222-185256
- **Evidence revision**: ce4c9bee2aba9ebf9eef5b2d75835f809f6ff2b7
- **Related target files**: `scripts/rag/ingestion/http_fetcher.py`, `scripts/rag/ingestion/orchestrator.py`, `tests/rag/ingestion/test_crawler_integration.py`, `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes + Implementation Intent; key mismatch verified at `scripts/rag/ingestion/orchestrator.py:250` `:269` and `scripts/rag/ingestion/http_fetcher.py:370` (checked in Step 2) | `scripts/rag/ingestion/http_fetcher.py` | 1, 4 | AC-1 | `tests/rag/ingestion/test_crawler_integration.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes; identity rule to be stated in the `get_conditional_headers` docstring (checked in Step 2) | `scripts/rag/ingestion/http_fetcher.py` | 1, 4 | AC-4 | `tests/rag/ingestion/test_crawler_integration.py` | Explicit in issue |
| REQ-002 | Constraints (crawlrev006 landed); call-site ownership verified at `scripts/rag/ingestion/orchestrator.py:246-256` (checked in Step 2) | `scripts/rag/ingestion/orchestrator.py` | 2, 4 | AC-2 | `tests/rag/ingestion/test_crawler_integration.py` | Confirmed by repository evidence |
| REQ-004 | Acceptance Criteria + Testing Expectations; harness verified at `tests/rag/ingestion/test_crawler_integration.py:962` `:809` (checked in Step 3) | `tests/rag/ingestion/test_crawler_integration.py` | 3, 4 | AC-1 | `tests/rag/ingestion/test_crawler_integration.py` | Confirmed by repository evidence |
| REQ-005 | Documentation Impact; sentence verified at `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:99` (checked in Step 3) | `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` | 4 | AC-3 | Validation plan row 2 | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261222-194921 -->
