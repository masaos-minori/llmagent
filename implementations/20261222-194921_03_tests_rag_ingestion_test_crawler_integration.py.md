## Goal
- Add the two-run redirect freshness regression test: run 1 persists the redirect target `/b` with its etag; run 2 sends `If-None-Match` on the hop request to `/b`, takes the not-modified path, and re-persists nothing (REQ-004, AC-1).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Evidence freshness judgment: shared with the sibling documents of this Plan — code evidence unchanged at revision ce4c9bee2aba; the harness citations `tests/rag/ingestion/test_crawler_integration.py:962` (`TestNotModifiedLinkDiscovery`) and `:809` (`_seed_documents`) were manually verified against the current file.
- Cross-plan overlap judgment (`tests/rag/ingestion/test_crawler_integration.py` shared with the ingestrev001 and crawlrev003 Frozen Plans): compatible; ingestrev001 adds a redirect-heavy budget test and a dedup characterization assertion, crawlrev003 adds link-scheme-gate cases — each in its own new test class or existing class method; this document adds a distinct new class `TestRedirectFreshnessReLookup` (new). No shared test function or assertion.

## Design decisions
- Integration through `crawl_site` with respx and the seeded `documents` table (Plan Validation plan row 1): the test drives the real orchestrator path so the session-bound lookup wiring is exercised end to end, not a unit call of `fetch_html`.
- Two `crawl_site` runs share one `tmp_path` rag db and src dir so run 2 reads the row run 1 persisted under the final URL.

## Alternatives considered
- Unit test of `fetch_html` with a hand-built lookup callable: rejected as the primary vehicle — it would not pin the orchestrator wiring (REQ-002) that the AC-1 outcome depends on. The integration route covers both files.

## Implementation
### Target file
`tests/rag/ingestion/test_crawler_integration.py`

### Procedure
- Add a new class `TestRedirectFreshnessReLookup` (new) with one async test `test_second_run_relookup_at_final_url_304` (new):
  - Fixtures: `mock_config` redirected at `tmp_path` (rag_db_path, rag_src_dir) as `TestNotModifiedLinkDiscovery._config` (`:978`) does; respx routes for `http://example.com/a` answering 301 with `Location: /b` and for `http://example.com/b` answering 200 HTML with an `ETag` header.
  - Run 1: `crawler.crawl_site("http://example.com/a", "en")`; assert `/b` persisted (src dir contains the final URL) and the `documents` row for `http://example.com/b` carries the etag.
  - Run 2: same routes, `/b` answering 304 to a conditional request; `crawl_site` again; assert the hop request to `/b` carried `If-None-Match` (respx call capture) and nothing was re-persisted (src file set and `documents` row unchanged).
- Do not modify existing classes: `TestSessionDbParameter`, `TestSessionConnectionLifecycle`, `TestNotModifiedLinkDiscovery` stay green unmodified (AC-2).

### Method
- Reuse the file's existing helpers and fixtures rather than new shared infrastructure: `mock_config` fixture, the `_config`-style tmp_path redirection, respx async routes; seed nothing before run 1 (run 1 itself produces the `documents` row via the persist path).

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
| 1 | Add `TestRedirectFreshnessReLookup` (new) per Procedure | Pending | — | — | Run after the sibling code documents land |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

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
- **Source issue**: `issues/20261221-045556_crawlrev002_conditional-lookup-final-url.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261222-185256_crawlrev002_conditional-lookup-final-url.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-194921
- **Related target files**: `tests/rag/ingestion/test_crawler_integration.py`, `scripts/rag/ingestion/http_fetcher.py`, `scripts/rag/ingestion/orchestrator.py`
