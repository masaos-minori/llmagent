## Goal
- Add the two-run redirect freshness regression test: run 1 persists the redirect target `/b` with its etag; run 2 sends `If-None-Match` on the hop request to `/b`, takes the not-modified path, and re-persists nothing (REQ-004, AC-1).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Evidence freshness judgment: shared with the sibling documents of this Plan — code evidence unchanged at revision ce4c9bee2aba; the harness citations `tests/rag/ingestion/test_crawler_integration.py:962` (`TestNotModifiedLinkDiscovery`) and `:809` (`_seed_documents`) were manually verified against the current file.
- Cross-plan overlap judgment (`tests/rag/ingestion/test_crawler_integration.py` shared with the ingestrev001 and crawlrev003 Frozen Plans): compatible; ingestrev001 adds a redirect-heavy budget test and a dedup characterization assertion, crawlrev003 adds link-scheme-gate cases — each in its own new test class or existing class method; this document adds a distinct new class `TestRedirectFreshnessReLookup` (new). No shared test function or assertion.

## Design decisions
- Integration through `crawl_site` with respx and the seeded `documents` table (Plan Validation plan row 1): the test drives the real orchestrator path so the session-bound lookup wiring is exercised end to end, not a unit call of `fetch_html`.
- Two `crawl_site` runs share one `tmp_path` rag db and src dir so run 2 reads the row for the final URL. Correction (adversarial verification against current source): the crawl path never writes `documents` rows (`orchestrator.py`/`crawl_persister.py` execute no DML; the row is written by `DocumentManager` at ingest), so run 2 cannot read a row run 1 persisted. The test seeds the `documents` table before run 1 (no rows), then inserts the row for `/b` from the etag in run 1's persisted payload, standing in for the production ingest writer.

## Alternatives considered
- Unit test of `fetch_html` with a hand-built lookup callable: rejected as the primary vehicle — it would not pin the orchestrator wiring (REQ-002) that the AC-1 outcome depends on. The integration route covers both files.

## Implementation
### Target file
`tests/rag/ingestion/test_crawler_integration.py`

### Procedure
- Add a new class `TestRedirectFreshnessReLookup` (new) with one async test `test_second_run_relookup_at_final_url_304` (new):
  - Fixtures: `mock_config` redirected at `tmp_path` (rag_db_path, rag_src_dir) as `TestNotModifiedLinkDiscovery._config` (`:978`) does; respx routes for `http://example.com/a` answering 301 with `Location: /b` and for `http://example.com/b` answering 200 HTML with an `ETag` header.
  - Run 1: `crawler.crawl_site("http://example.com/a", "en")`; assert `/b` persisted (src dir contains the final URL) and the persisted payload carries the served etag; then insert the `documents` row for `http://example.com/b` from that payload etag (correction: the crawl writes no `documents` row; the test stands in for the ingest writer) and assert the read-back row carries it.
  - Run 2: same routes, `/b` answering 304 to a conditional request; `crawl_site` again; assert the hop request to `/b` carried `If-None-Match` (respx call capture inside the mock block, the calls recorder clears at context exit) and nothing was re-persisted (src file set and `documents` row unchanged).
- Do not modify existing classes: `TestSessionDbParameter`, `TestSessionConnectionLifecycle`, `TestNotModifiedLinkDiscovery` stay green unmodified (AC-2).

### Method
- Reuse the file's existing helpers and fixtures rather than new shared infrastructure: `mock_config` fixture, the `_config`-style tmp_path redirection, respx async routes; seed no `documents` rows before run 1 (the crawl path writes no `documents` rows; per the Procedure correction the test inserts the `/b` row from run 1's persisted payload etag).

### Details
- Assert on the captured hop request headers, not on log text, for the `If-None-Match` presence; assert the not-modified outcome by the absence of new persisted artifacts.
- 304 route matching: match on the presence of `If-None-Match` in the route so an unconditional request to `/b` in run 2 would fail the test loudly (200 path re-persists, assertion fires).

## Compatibility considerations
- The test depends on both sibling code documents landing first (the `conditional_lookup` parameter and the orchestrator wiring); run it after them in the same implementation pass.
- `tests/rag/ingestion/test_crawler_redirects.py` runs in the same validation command and must stay green unmodified.

## Security considerations
- N/A: test-only change.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_crawler_integration.py tests/rag/ingestion/test_crawler_redirects.py -q` (Plan Validation plan row 1): new two-run test passes (hop request carries `If-None-Match`, not-modified outcome, nothing re-persisted); pins green.
- `uv run python tools/run_validation_gates.py`, then the `rules/toolchain.md` section 7 sequence with diff coverage `--fail-under=90`.

## Completion criteria
- The new test proves AC-1: run 2's hop request to `/b` carries `If-None-Match` and nothing is re-persisted; AC-2 pins (`TestSessionDbParameter`, `TestSessionConnectionLifecycle`, `TestNotModifiedLinkDiscovery`, the redirects file) pass unmodified.

## Out of Scope
- ETag/last-modified parsing rules; the counter/budget semantics (ingestrev001 Plan); NotModified link-discovery subtree semantics (ragrev011, already pinned by `TestNotModifiedLinkDiscovery`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `TestRedirectFreshnessReLookup` (new) per Procedure | Completed | — | 20261222-223230 | Run after the sibling code documents land Changed files: tests/rag/ingestion/test_crawler_integration.py; sibling code documents landed first; corrections recorded: the crawl path writes no documents rows (DocumentManager at ingest does), so the test seeds the table with no rows and inserts the /b row from run 1's persisted payload etag; respx call capture asserted inside the mock block TestRedirectFreshnessReLookup added at the end of the file beside the NotModified harness; corrections applied: crawl writes no documents rows so the test seeds the table with no rows and inserts the /b row from run 1's persisted payload etag, standing in for the ingest writer; respx call capture asserted inside the mock block; run 2 asserts the conditional hop then the depth-below-bound link-discovery re-fetch; the two mutation checks for the sibling branch and closure were caught |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261222-223411 | new test passes; targeted pair 54 passed with pins green unmodified (TestSessionDbParameter, TestSessionConnectionLifecycle, TestNotModifiedLinkDiscovery, redirects file); ruff format and check Pass; full filtered suite Pass, diff-cover Pass |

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
- **Requirement ID**: `REQ-004` (two-run redirect 304 regression test)
- **Source issue**: `issues/done/20261221-045556_crawlrev002_conditional-lookup-final-url.md` (archived after generation; content identical to the cited revision)
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/done/20261222-185256_crawlrev002_conditional-lookup-final-url.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-194921
- **Related target files**: `tests/rag/ingestion/test_crawler_integration.py`, `scripts/rag/ingestion/http_fetcher.py`, `scripts/rag/ingestion/orchestrator.py`
