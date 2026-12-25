# Contain response-body read failures and bound the robots.txt body

## Priority
Medium

## Summary
A network error while the page body is read escapes `fetch_html`, and `robots.txt` is read with no size limit.

## Background
`HttpFetcher.fetch_html` documents `FetchFailed` for every refusal or failure; page bodies are bounded by `max_body_bytes`.

## Problem
- `HttpFetcher._read_body_within_limit` iterates `aiter_bytes()` outside any `except`. Reproduced: a body that raises `httpx.ReadTimeout` makes `fetch_html` raise; the streamed response is not closed and no retry happens.
- The error then surfaces in `CrawlOrchestrator._run_crawl_loop` as `Crawl task error: <text>` with no URL.
- `RobotsCache._request` uses `client.get`, which loads the whole body of an untrusted server into memory.

## Reason for Change
Operators cannot tell which page failed, and a hostile host can exhaust memory through robots.txt.

## Implementation Intent
Turn a body-read `httpx.HTTPError` into `FetchFailed` with the URL logged and the response closed. Read robots.txt through the same kind of bounded read, disallowing all when it is over the bound.

## Target Files or Areas
- `scripts/rag/ingestion/http_fetcher.py`
- `scripts/rag/ingestion/robots.py`
- `tests/rag/ingestion`

## Required Changes
- Catch `httpx.HTTPError` around the body read and always close the response.
- Bound the robots.txt download; over the bound or a read error stores the disallow-all parser.

## Constraints
Page size bound, redirect policy and address pinning are unchanged. Robots stays fail-closed.

## Acceptance Criteria
- A body read error returns `FetchFailed` and logs the URL.
- An oversized robots.txt disallows the host without being held in memory beyond the bound.

## Testing Expectations
Mock-transport tests in `tests/rag/ingestion`, then `uv run pytest tests/rag`, ruff, mypy.

## Documentation Impact
State the robots.txt size bound in `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` (Robots.txt Policy).

## Out of Scope
- Retry policy for status errors.

## Dependencies
N/A: none

## Unresolved Questions
Robots bound value: a fixed constant (RFC 9309 asks for at least 500 KiB) or `max_body_bytes`. Recommended: a fixed constant.
Decision: a fixed 500 KiB constant. Verification confirmed the problem; only a 200 body needs to be read.

## AI Implementation Instruction
Keep the change inside the two modules and their tests.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-211413
- **Related target files**: `scripts/rag/ingestion/http_fetcher.py`, `scripts/rag/ingestion/robots.py`, `tests/rag/ingestion`
