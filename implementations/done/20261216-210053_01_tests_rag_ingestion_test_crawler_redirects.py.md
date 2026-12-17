## Goal
- Pin the hop rule chosen by the Plan (REQ-005, tests the chosen hop outcome): a public cross-host hop is refused under `skip_external = true`, and the hop host's robots parser is loaded before `is_allowed` on the flag-off path.

## Scope
**Release unit**: cross-origin hop policy pin

## Assumptions
- Red-first: these assertions fail against the current implementation until the row 3 procedure (`scripts/rag/ingestion/http_fetcher.py`) lands; that is the Plan's intended order.
- The two tests files' cross-plan overlaps are compatible (plan Assumptions): crawlrev003 changes only `HttpFetcher({})` at `tests/rag/ingestion/test_crawler_redirects.py:162`, crawlrev012 deletes the `host_is_public` tests only; this document appends cases and does not contradict them.
- `stub_dns` and the path-based `respx` routing helper (`_path` at `tests/rag/ingestion/test_crawler_redirects.py:180`) stay reusable as-is.

## Design decisions
- Assert the crawl outcome (refusal, no request, no persist), not the function level, so the test pins the rule at the boundary the Plan defines (REQ-005 / AC-2).
- Path-based `respx` routing is required, not host-bound routing, because the connection is pinned to the judged address.

## Alternatives considered
- Assert `redirect_allowed` at the function level only; rejected because `test_cross_host_refused_by_origin` at `tests/rag/ingestion/test_crawler_redirects.py:106` already does that, and the Plan needs the loop outcome pinned.

## Implementation
### Target file
`tests/rag/ingestion/test_crawler_redirects.py`

### Procedure
- Extend the parametrized refusal table (`tests/rag/ingestion/test_crawler_redirects.py:194-240`, `test_refused_hop_persists_nothing`) with one `pytest.param` case: start `https://example.com/start`, public cross-host target `https://other.example/page` (stubbed to a public address), asserting `FetchFailed()`, that the hop route was never called, and that nothing was persisted.
- Add a robots case (`test_hop_host_parser_loaded_before_robots_check` (new)): seed `RobotsCache` so the hop host has no parser, force a cross-host hop with `skip_external = false`, and assert `ensure_host` ran for the hop host before `is_allowed`.

### Method
- Reuse the existing `crawl_config`, `stub_dns`, and `respx` fixtures and the `_path`/`redirect` helpers already in the file; the new param needs `stub_dns` entries for both hosts resolving publicly so the refusal comes from the origin rule, not the address policy.
- The robots case must construct the crawler with `respect_robots = true` and `skip_external = false` so the flag-off path reaches the other host.

### Details
- The refusal assertion shape follows the existing table body (`tests/rag/ingestion/test_crawler_redirects.py:238-240`).
- The same-host characterization guard `test_same_host_upgrade_followed_and_persisted_under_final_url` (`tests/rag/ingestion/test_crawler_redirects.py:242`) must stay untouched and green.

## Compatibility considerations
- The new param makes the file fail before Phase 2; the recorded `tests/rag` baseline (1050 passed) is not reduced after Phase 2.

## Security considerations
- N/A: test file only; the test asserts the fail-closed policy, it does not change it.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_crawler_redirects.py -q` before Phase 2: the new case fails against the pre-change implementation.
- After Phase 2 the same file passes; then `uv run pytest tests/rag -q` stays green.

## Completion criteria
- The new cross-host param and the hop-host load case exist in the file, failed before Phase 2, and pass after Phase 2; the characterization guard is unchanged.

## Out of Scope
- Any change to the production hop decision (row 3); the enqueue-time robots filter; changes to the existing params.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the cross-host param case and the hop-host load test | Completed | 20261217-102100 | 20261217-102500 | Files: tests/rag/ingestion/test_crawler_redirects.py; Step 2 stale check clean; freshness re-verify signal: no cited file changed; baseline 23 passed |
| 2 | Confirm red-before-Phase-2, then green after row 3 lands | Completed | 20261217-102500 | 20261217-110900 | testmon selection run executing (red-first expected for new cases) red confirmed 20261217: cross-host param and hop-host load order both fail pre-Phase-2 (allowed red state, attributable to row 3); green pending end-of-unit run green after row 3 landed: targeted rerun 49 passed both flipped; end-of-unit full suite 19842 passed 1 skipped |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261217-110300 | 20261217-110900 | fast gates pass; targeted run: 2 failed 19840 passed — both failures are the recorded red-first cases (Failure Log below), awaiting end-of-unit run fast gates pass; end-of-unit batch run per release-unit rule: full suite green, diff-cover 100% (>=90) on http_fetcher.py changed lines |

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
- **Requirement ID**: `REQ-005` (pins the chosen hop outcome by test)
- **Source issue**: issues/done/20261214-221001_crawlrev001_cross-host-hop-policy.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-231242_crawlrev001_cross-host-hop-policy.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-210053
- **Related target files**: `tests/rag/ingestion/test_crawler_redirects.py`
