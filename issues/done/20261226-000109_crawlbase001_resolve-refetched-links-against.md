# Resolve links of a re-fetched unchanged page against its final URL

## Priority
Medium

## Summary
For a not-modified page the crawler re-fetches the body and resolves its links against the requested URL, not the URL the redirect chain ended at. Use the final URL.

## Background
The re-fetch was added so that an unchanged page does not drop its subtree. The changed-page path already persists and discovers under `final_url`, and the `_process_crawl_url_async()` docstring says so.

## Problem
`Explicit in code`: `CrawlOrchestrator._discover_links_of_unchanged_page()` calls `enqueue_links(result.html, url, ...)` although `result` is a `Fetched` that carries `final_url`. `LinkDiscovery.enqueue_links()` uses that argument as the base of `urljoin()`. `HttpFetcher.get_conditional_headers()` looks validators up per redirect hop, so a 304 can come from a redirect target, for example `/docs` redirected to `/docs/`. Relative links then resolve against the wrong directory.

## Reason for Change
A recrawl of an unchanged redirected page silently queues wrong URLs and misses its children.

## Implementation Intent
Pass the final URL as the link base and mark it visited, as the changed-page path does.

## Target Files or Areas
- `scripts/rag/ingestion/orchestrator.py`
- `tests/rag/ingestion/test_crawler_integration.py`

## Required Changes
- Use `result.final_url` as the base in `_discover_links_of_unchanged_page()` and add its normalized form to `visited`.

## Constraints
Origin, robots and depth rules stay as they are.

## Acceptance Criteria
- A not-modified page behind a redirect queues the same child URLs as the changed page does.

## Testing Expectations
Regression test with a redirect, a 304 at the target and a relative link.

## Documentation Impact
Not required.

## Out of Scope
Redirect policy, conditional-header lookup, persistence.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Minimal change in the orchestrator plus one test.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261226-000109
- **Related target files**: `scripts/rag/ingestion/orchestrator.py`, `tests/rag/ingestion/test_crawler_integration.py`
