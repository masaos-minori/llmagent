# Bound the body at download time instead of after full buffering

## Priority
Medium

## Summary

`max_body_bytes` is enforced after httpx has already downloaded and buffered the complete body: `_request_with_retry` uses non-streaming `client.get` and `_body_within_limit` inspects `Content-Length` and `len(response.content)` only once the response is complete. A lying or absent `Content-Length` lets an arbitrarily large body enter memory before the check rejects it.

## Background

`scripts/rag/ingestion/http_fetcher.py` `_request_with_retry` calls `await client.get(url, headers=..., extensions=...)` (non-streaming); the hop loop then calls `_body_within_limit(response)`, whose own docstring states "the length of the read body is checked as well, because a lying header cannot be trusted before the read has happened". `max_body_bytes` is a required config key (`crawler.py` `_REQUIRED_KEYS` includes it; crawlrev003 landed the required-key split), and the name presents it as a network guard. The security-policy work that introduced the bound (`issues/done/20261125-093153_ragrem008_rag-crawler-security-policy.md`, `plans/done/20261207-023442_ragrem008_rag-crawler-security-policy.md`) never weighed a streaming or download-bound posture.

## Problem

A misbehaving or hostile crawl target — reachable when `skip_external=False`, an allowlisted host, or simply an oversized allowed page — can drive the crawler process's memory use without bound despite the configured bound being named a cap.

## Reason for Change

A byte cap that is checked only after the full download caps parsing, not memory; the guard's documented purpose should match its enforcement point.

## Implementation Intent

Switch the page request to `client.stream(...)` with an incremental byte cap that aborts once the running total exceeds `max_body_bytes`, or pre-close on a trusted `Content-Length` and cap the read length; then state in the config documentation exactly which guarantee `max_body_bytes` provides (download bound vs parse bound).

## Target Files or Areas

- `scripts/rag/ingestion/http_fetcher.py` (`_request_with_retry`, `_body_within_limit`, `fetch_html`)
- `tests/rag/ingestion/test_crawler_retry_boundary.py`, `tests/rag/ingestion/test_crawler_network_policy.py`
- `docs/21_rag/rag_05_01-configuration-reference.md`

## Required Changes

- The body limit is enforced at or before the point the oversized bytes would be fully buffered.
- Tests cover: oversized `Content-Length`, lying/absent `Content-Length`, and a streamed oversized body.

## Constraints

- `max_body_bytes` stays a required config key (crawlrev003 landed).
- Retry posture and `FetchFailed` classification unchanged.
- Redirect-hop handling (which reads `response` headers) must keep working with the chosen request style.

## Acceptance Criteria

- An oversized-body test shows the fetch aborts without the crawler holding the full body in memory (observable via the stream-abort path or bounded read length).

## Testing Expectations

Targeted pytest on `tests/rag/ingestion/test_crawler_retry_boundary.py` and `test_crawler_network_policy.py` plus new body-bound tests. No full-suite run.

## Documentation Impact

`rag_05_01` wording for `max_body_bytes` must state the enforced guarantee after the change.

## Out of Scope

`max_body_bytes` value tuning; content-type policy; robots-body size handling unless it shares the same request helper.

## Dependencies

- `issues/done/20261125-093153_ragrem008_rag-crawler-security-policy.md` and `plans/done/20261207-023442_ragrem008_rag-crawler-security-policy.md` (landed) — the bound's origin, which this issue sharpens rather than reverses.
- `issues/done/20261214-221003_crawlrev003_crawler-config-parse-duplication.md` (landed) — the required-key contract to preserve.

## Unresolved Questions

- None for the mechanism; whether owners accept a streaming request rewrite (larger diff) versus the smaller Content-Length pre-close is a sizing choice (`Needs confirmation`, owner decision recorded by this issue).

## AI Implementation Instruction

Prefer the streaming route if it does not complicate the redirect-hop loop's header access; document the choice in `_body_within_limit`'s docstring.

## Traceability

- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-045558
- **Related target files**: `scripts/rag/ingestion/http_fetcher.py`
