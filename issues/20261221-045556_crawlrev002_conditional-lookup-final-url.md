# Look up conditional headers by the URL the document was persisted under

## Priority
Medium

## Summary

`get_conditional_headers` matches `documents.url` exactly against the queue URL, while the persist path stores the row under `Fetched.final_url`. For any document whose fetch followed a redirect to a different path, the next run's lookup key misses the stored row, so the 304 freshness mechanism never engages for redirecting URLs.

## Background

`scripts/rag/ingestion/orchestrator.py` `_process_crawl_url_async` calls `self._http_fetcher.get_conditional_headers(url, db=session.session_db)` with the queue URL before the fetch, then persists via `self._persister.save_http(final_url, ...)` with `final_url = result.final_url`. `scripts/rag/ingestion/http_fetcher.py` `get_conditional_headers` runs `SELECT etag, last_modified FROM documents WHERE url = ?` with the caller's URL. When a hop lands on a different path (`Location: /b` from `/a`), the stored row is keyed `/b` and the next run looks up `/a`. The same-path-redirect case collapses into the open `issues/20261221-045555_crawlrev001_trailing-slash-self-redirect.md` self-redirect defect; the counter half of redirect handling is already owned by `issues/20261221-043850_ingestrev001_redirect-budget-inflation.md` and is not re-filed here.

## Problem

Every re-crawl of a redirecting URL re-downloads the page (and its hop targets) in full, defeating the freshness mechanism ragrev011/ragrev018 built for exactly this traffic.

## Reason for Change

The freshness lookup and the persist key must describe the same identity; today the code writes one key and reads another.

## Implementation Intent

Make the lookup follow the same normalization the persist path uses: re-run the conditional-header lookup after hop resolution against the resolved URL, or persist an alias of the pre-redirect URL alongside `documents.url` and look up both. Sequence deliberately with `issues/20261221-045555_crawlrev001_trailing-slash-self-redirect.md`: today many redirecting pages never persist at all, so the fix's observable effect depends on the cycle fix landing.

## Target Files or Areas

- `scripts/rag/ingestion/orchestrator.py` (`_process_crawl_url_async` lookup and persist sites)
- `scripts/rag/ingestion/http_fetcher.py` (`get_conditional_headers`)
- `scripts/rag/ingestion/crawl_persister.py` (`save_http`, under the alias route)
- `tests/rag/ingestion/test_ingestion_freshness.py`

## Required Changes

- A redirect-to-different-path case yields a 304 on the second crawl run (asserted by test).
- The chosen identity rule (re-lookup vs alias) is stated in the `get_conditional_headers` docstring.

## Constraints

- `get_conditional_headers` keeps owning only the lookup on the caller's open connection (crawlrev006 landed).
- Persisting under `final_url` (ragrev012 landed) unchanged.
- The single freshness read invariant from the ingestion side must not regress into extra per-page queries.

## Acceptance Criteria

- A test with a redirecting fixture asserts `NotModified` on a second run for the redirecting URL.

## Testing Expectations

Targeted pytest on `tests/rag/ingestion/test_ingestion_freshness.py` and `test_crawler_redirects.py`. No full-suite run.

## Documentation Impact

`docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` already documents the 304 re-fetch cost; confirm one sentence names which URL the lookup keys on.

## Out of Scope

The scheduling-budget counter (open ingestrev001 issue); ETag/last-modified parsing rules; the self-redirect cycle defect (`issues/20261221-045555_crawlrev001_trailing-slash-self-redirect.md`).

## Dependencies

- `issues/done/20261214-221006_crawlrev006_conditional-header-dead-fallback.md` (landed) — the lookup-ownership fix whose lookup this issue keeps but re-keys.
- `issues/done/20261108-131125_ragrev011_recrawl-304-drops-subtree.md` (landed) — the freshness mechanism this restores for redirecting URLs.
- `issues/20261221-043850_ingestrev001_redirect-budget-inflation.md` (open) — adjacent redirect handling; do not re-file its counter half.

## Unresolved Questions

- Operational frequency: the key-mismatch mechanism is confirmed in code, but the share of production crawl targets whose `Location` lands on a different path than the normalized link was not measured (`Needs confirmation`; check `documents.url` values in a production crawl DB before prioritizing).

## AI Implementation Instruction

Prefer the re-lookup-after-hop-resolution route if it keeps one lookup per fetch; the alias route only if the owner wants the pre-redirect URL to remain queryable.

## Traceability

- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-045556
- **Related target files**: `scripts/rag/ingestion/orchestrator.py`, `scripts/rag/ingestion/http_fetcher.py`
