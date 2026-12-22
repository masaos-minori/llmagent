# Count scheduled fetches in a dedicated counter instead of the visited set

## Priority
Medium

## Summary

`_CrawlSession.visited` doubles as the URL dedup set and the scheduled-URL counter behind the `max_scheduled` bound. A redirect target is added a second time after a successful persist, so one scheduled page consumes two budget slots on any redirect hop, and the added value is un-normalized so it can also fail to dedup the same URL seen later as a link.

## Background

`scripts/rag/ingestion/orchestrator.py`: the bound checks are `if len(session.visited) >= session.budget.max_scheduled` (both crawl-loop sites); scheduling adds `session.visited.add(url)` (a `normalize_url(...)` result), and after a successful persist `_process_crawl_url_async` adds `session.visited.add(final_url)` again — the raw `Fetched.final_url` from `scripts/rag/ingestion/http_fetcher.py`, not a `normalize_url(...)` result. `max_scheduled` is `self._max_pages * SCHEDULED_BUDGET_MULTIPLIER`, and the docs (`rag_02_02`, `rag_05_01`) describe the headroom as `2 * max_pages` scheduled fetches. `raging009` (commit `f127f0a02`) fixed the persisted-vs-scheduled conflation for non-persisted fetches; `ragrev012` (commit `91a807739`) re-introduced a new channel into the same counter via the same-host-redirect follow path tested by `tests/rag/ingestion/test_crawler_redirects.py::test_same_host_upgrade_followed_and_persisted_under_final_url`.

## Problem

On redirect-heavy sites the scheduling headroom is consumed up to twice as fast: the crawl stops and drops the remaining queue while `persisted < max_pages`; the `BFS stop: scheduled=%d` line over-reports; and a redirect target can be fetched a second time because its dedup entry form differs from the normalized queue form.

## Reason for Change

raging009's settled decision is that scheduling budget counts schedule points; the redirect channel violates it. Separating dedup from counting restores the documented budget semantics.

## Implementation Intent

Add a dedicated `scheduled` counter incremented only at the schedule point and use it for the `max_scheduled` bound; keep `visited` purely for dedup and add `normalize_url(final_url)` (not the raw value) so the entry matches future queue entries.

## Target Files or Areas

- `scripts/rag/ingestion/orchestrator.py` (`_CrawlSession`, `_CrawlBudget`, `crawl_site`, `_drain_queue_to_tasks`, `_process_crawl_url_async`)
- `tests/rag/ingestion/test_crawler_integration.py`, `tests/rag/ingestion/test_crawler_redirects.py`

## Required Changes

- Budget bound reads the dedicated counter.
- `visited` receives only normalized URLs.
- A redirect-heavy budget test asserts both persisted count and reported scheduled count.

## Constraints

- The `SCHEDULED_BUDGET_MULTIPLIER` headroom decision (raging009) stays.
- Redirect-following and persist-under-final-url behavior (`test_same_host_upgrade_followed_and_persisted_under_final_url`) stays.

## Acceptance Criteria

- The new test shows `persisted == max_pages` is still reachable on a redirect-heavy site (no premature stop).
- The `BFS stop: scheduled` figure equals the number of schedule points.

## Testing Expectations

Targeted pytest on `tests/rag/ingestion/test_crawler_integration.py` and `test_crawler_redirects.py`. No full-suite run.

## Documentation Impact

`rag_02_02`/`rag_05_01` budget wording should match the schedule-point counter (expected to stay accurate as written).

## Out of Scope

Redirect trust policy (ragrev012 settled); crawler module internals owned by the crawler pass; `max_pages` value tuning.

## Dependencies

- `raging009` (landed, commit `f127f0a02`) — the budget semantics this restores.
- `issues/done/20261108-131127_ragrev012_crawler-redirect-trust-boundary.md` (landed) — the path that re-introduced the counter channel.

## Unresolved Questions

- Operational magnitude in this deployment (share of redirect chains in crawl logs) is unmeasured; mechanism confirmed (`Needs confirmation` only for frequency, not for the defect).

## AI Implementation Instruction

Counter field on `_CrawlSession` (or `_CrawlBudget`) is the whole mechanism; do not restructure the queue.

## Traceability

- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-043850
- **Related target files**: `scripts/rag/ingestion/orchestrator.py`, `scripts/rag/ingestion/http_fetcher.py`
