# Refuse a redirect hop that resolves back to the current URL

## Priority
High

## Summary

`normalize_url` strips the trailing slash for queue entries, and `_redirect_target` re-strips every hop target, so a server that redirects to its canonical trailing-slash form creates a self-redirect: the hop loop re-requests the identical URL until `MAX_REDIRECT_HOPS` is exhausted and the page fails with `FetchFailed`. No guard compares the hop target to the current URL.

## Background

`scripts/rag/ingestion/crawler_utils.py` `normalize_url` documents "stripping the fragment and trailing slash" as canonical for queue entries and persisted URLs; `resolve_redirect_target` deliberately does not strip it, because on the robots path a slash change alters the `robotparser` prefix-rule match. `scripts/rag/ingestion/http_fetcher.py` `_redirect_target` then applies `.rstrip("/")` to every page-loop hop, and the loop `for _hop in range(MAX_REDIRECT_HOPS): ... current_url = target` has no `target == current_url` check. A reproduction with httpx `MockTransport` and the real `HttpFetcher` (script `/tmp/opencode/repro_trailing_slash.py`): queued `http://example.com/dir`, server 301 `Location: /dir/` — 8 requests, 1 unique URL, then `FetchFailed` with the log line "redirect chain exceeds 8 hops, refusing". `tests/rag/ingestion/test_crawler_utils_hops.py` pins the page-loop/robots-loop normalization asymmetry, but no test hands the page loop a `Location` whose canonical form equals the normalized queue URL. Servers that canonicalize trailing slashes (Apache `mod_autoindex`, Django `APPEND_SLASH`, most CMSes) therefore cannot be fetched at all.

## Problem

Any page behind a canonical-trailing-slash redirect is permanently unfetchable: the subtree under it goes undiscovered, and each such URL wastes the full hop budget in identical requests.

## Reason for Change

A redirect chain that returns to the request URL is a cycle, not progress; failing fast on a cycle is the posture the hop-policy work (crawlrev001, ragrev012) already applies to origin and scheme refusals.

## Implementation Intent

Either detect `target == current_url` inside the `fetch_html` hop loop and return `FetchFailed` with a distinct self-redirect log line, or stop re-stripping when the raw `Location` carried a trailing slash (preserving the documented robots-path asymmetry). Add a regression test queuing the slashless form against a `Location: /dir/`.

## Target Files or Areas

- `scripts/rag/ingestion/http_fetcher.py` (`fetch_html` hop loop, `_redirect_target`)
- `scripts/rag/ingestion/crawler_utils.py` (`normalize_url`, `resolve_redirect_target`, reference)
- `tests/rag/ingestion/test_crawler_redirects.py`, `tests/rag/ingestion/test_crawler_utils_hops.py`

## Required Changes

- A hop whose resolved target equals the current URL fails immediately with a named reason instead of burning hops.
- A regression test pins the queued-slashless / `Location`-with-slash case end to end.

## Constraints

- The documented page-loop versus robots-loop normalization asymmetry (crawlrev010 landed) stays as documented behavior of `resolve_redirect_target`.
- Hop-policy origin and scheme refusals (crawlrev001, ragrev012 landed) unchanged.
- `visited`/budget counter semantics belong to `issues/20261221-043850_ingestrev001_redirect-budget-inflation.md`; do not change the counter here.

## Acceptance Criteria

- The reproduction case produces either a one-hop success or a distinct self-redirect failure — never hop exhaustion.
- `tests/rag/ingestion/test_crawler_redirects.py` and `test_crawler_utils_hops.py` stay green.

## Testing Expectations

Targeted pytest on `tests/rag/ingestion/test_crawler_redirects.py` and `test_crawler_utils_hops.py`. No full-suite run.

## Documentation Impact

`docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` should state the self-redirect refusal in one sentence alongside the existing hop rules.

## Out of Scope

The conditional-header lookup-key mismatch (`issues/20261221-045556_crawlrev002_conditional-lookup-final-url.md`); the scheduling-budget counter (open ingestrev001 issue); `MAX_REDIRECT_HOPS` value tuning.

## Dependencies

- `issues/done/20261214-221010_crawlrev010_hop-constants-normalization-duplication.md` and `plans/done/20261216-153328_crawlrev010_hop-constants-normalization-duplication.md` (landed) — the shared hop vocabulary this finding is a consequence of.
- `issues/done/20261108-131127_ragrev012_crawler-redirect-trust-boundary.md` (landed) — the hop-policy contract to preserve.

## Unresolved Questions

- Guard-vs-preserve-slash route choice: the review recommends the cycle guard (fails fast and keeps the documented normalization); the preserve-slash route changes which URL is requested on the page loop (`Needs confirmation`, owner decision recorded by this issue).

## AI Implementation Instruction

Cycle guard inside the hop loop is the default route; a distinct failure reason must appear in the log line so operators can tell a cycle apart from hop exhaustion.

## Traceability

- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-045555
- **Related target files**: `scripts/rag/ingestion/http_fetcher.py`, `scripts/rag/ingestion/crawler_utils.py`
