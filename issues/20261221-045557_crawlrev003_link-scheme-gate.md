# Gate link discovery to http and https schemes

## Priority
Medium

## Summary

`should_enqueue_link` joins and normalizes hrefs without checking the scheme, so with `skip_external=False` the pseudo-schemes `javascript:`, `mailto:`, and `data:` are enqueued, consume queue slots and scheduling budget, and only later fail in `fetch_html` at the missing-host check with a misleading "non-public destination" log line.

## Background

`scripts/rag/ingestion/link_discovery.py` `should_enqueue_link` filters non-string hrefs, nofollow, and (when configured) external hosts, then returns `normalize_url(urljoin(current_url, href))` — no scheme test. A reproduction with the real `LinkDiscovery` and `skip_external=False` enqueued `javascript:void(0)`, `mailto:a@b.com`, and `data:text/html,x`. `scripts/rag/ingestion/http_fetcher.py` `fetch_html` rejects each later at the `host is None` check ("refused destination: ... (non-public destination)") — after `_drain_queue_to_tasks` has already recorded the entry in `visited` and charged the scheduling budget.

## Problem

A plain operator-facing config (`skip_external = false`) makes crawls waste queue and budget slots on unfetchable pseudo-URLs and fills crawl logs with "non-public destination" entries that look like network-policy refusals but are malformed links.

## Reason for Change

The crawler's network policy (ragrev012, crawlrev001, ragrem008) is expressed as scheme/host refusals at fetch time; rejecting at discovery keeps budget accounting and logs honest without changing any fetch decision.

## Implementation Intent

Filter to the http/https schemes in `should_enqueue_link` — either via `scripts/rag/utils.py` `validate_url` (which already encodes the accepted-scheme contract) or an explicit scheme set local to link discovery — before returning the joined URL. Add one test per pseudo-scheme.

## Target Files or Areas

- `scripts/rag/ingestion/link_discovery.py` (`should_enqueue_link`)
- `scripts/rag/utils.py` (`validate_url`, reference under the shared-helper route)
- `tests/rag/ingestion/test_crawler_integration.py` (or a dedicated link-discovery test)

## Required Changes

- `javascript:`, `mailto:`, and `data:` hrefs never enter the queue under either `skip_external` setting.
- Tests pin each pseudo-scheme's exclusion.

## Constraints

- `skip_external` semantics unchanged.
- `validate_url`'s behavior stays out of scope (settled by the ingestrev004 work).
- Budget/visited counter semantics belong to `issues/20261221-043850_ingestrev001_redirect-budget-inflation.md`; this issue only stops pseudo-URLs from reaching the counter.

## Acceptance Criteria

- The reproduction HTML yields only http/https queue entries.

## Testing Expectations

Targeted pytest on `tests/rag/ingestion/test_crawler_integration.py` plus the new pseudo-scheme tests. No full-suite run.

## Documentation Impact

None expected; confirm `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` link-handling wording stays accurate.

## Out of Scope

Relative-URL joining edge cases beyond scheme filtering; robots handling; the visited/budget counter fix.

## Dependencies

- `issues/done/20261108-131127_ragrev012_crawler-redirect-trust-boundary.md` (landed) — the fetch-side refusal this issue moves earlier for malformed links.

## Unresolved Questions

- Whether deployed crawler configs ever set `skip_external = false` (`Needs confirmation`; config values were not read per the review skill's no-config-values rule — decides real-world exposure, not the defect).

## AI Implementation Instruction

Scheme gate inside `should_enqueue_link`, not in the orchestrator; keep the single-join invariant the docstring states.

## Traceability

- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-045557
- **Related target files**: `scripts/rag/ingestion/link_discovery.py`
