## Goal
- Make the page loop read the shared vocabulary from `crawler_utils.py` (`REQ-001`), keep its distinct failure outcome and logs (`REQ-005`), and use `same_host` for the two hostname comparisons of the hop decision point (`REQ-003`).

## Scope
**Release unit**: origin comparison alignment

- In scope: `_REDIRECT_STATUS`, `_MAX_REDIRECT_HOPS`, `_redirect_target`, and the two `url_host != origin_host` tests in `_hop_policy`. The Plan's phases 2 and 5 both touch this file; the origin part belongs to the release unit.

## Assumptions
- The Plan was re-verified at HEAD `5e8a0d425` after crawlrev001-004 landed; locate every site by content, not by line number (the Plan's line references predate those commits). The Plan's `Depends on` bullet (crawlrev001) is satisfied: its decision point `_hop_policy` is in `http_fetcher.py`.
- Step 3a correction recorded in the Plan: `origin_host = urlparse(origin).hostname` in `fetch_html` and `_hop_policy` is a lookup key for the judged-address map (`judged.get(origin_host)`, `_judge_hop_address`), not a comparison, so it stays; only the two `url_host != origin_host` comparisons become `same_host` calls.
- Depends on the symbols created by procedure 01 (`REDIRECT_STATUSES`, `MAX_REDIRECT_HOPS`, `resolve_redirect_target`, `same_host`); this procedure runs after it.
- Findings recorded at this run's HEAD (pre-implementation): the two `url_host != origin_host` comparisons are confirmed in `_hop_policy` (the cross-origin refusal and the `_load_hop_parser` guard), and `origin_host` is used only as a lookup key (`judged.get(origin_host)` in `fetch_html` and `_judge_hop_address`), so Step 3a's correction holds and it stays. No test reads this module's private hop names, so deleting `_REDIRECT_STATUS` and `_MAX_REDIRECT_HOPS` is safe; after the edit the `urllib.parse` import is `urlparse` only and the completion-criteria grep returns nothing. Both refusal logs and the `FetchFailed()` outcomes are unchanged, and the 49 pins pass unmodified.

## Design decisions
- The page loop keeps its own trailing-slash strip: `_redirect_target` returns `resolve_redirect_target(...)` with `.rstrip("/")` applied, so the hop string it produces is byte-identical to today.

## Alternatives considered
- N/A: the Plan records the alternatives.

## Implementation
### Target file
`scripts/rag/ingestion/http_fetcher.py`

### Procedure
1. Switch the constants and the resolver. 2. Replace the two comparisons in `_hop_policy`. 3. Remove imports that became unused.

### Method
- Import `MAX_REDIRECT_HOPS`, `REDIRECT_STATUSES`, `resolve_redirect_target`, `same_host` from `rag.ingestion.crawler_utils` (extend the existing import block); delete the module constants `_REDIRECT_STATUS` and `_MAX_REDIRECT_HOPS`.
- In `fetch_html` replace `range(_MAX_REDIRECT_HOPS)` and the log argument with `MAX_REDIRECT_HOPS`, and `response.status_code not in _REDIRECT_STATUS` with `not in REDIRECT_STATUSES`; update the docstring reference `:data:`_MAX_REDIRECT_HOPS``.
- In `_redirect_target` keep the missing-`Location` `None` return and replace the `urljoin`/`urldefrag` lines by `return resolve_redirect_target(current_url, location).rstrip("/")`.
- In `_hop_policy` replace `url_host != origin_host` (the cross-origin refusal test and the `_load_hop_parser` guard) by `not same_host(url, origin)`; guard the second use so it still requires `origin` to be set (it is inside the `robots_cache is not None` block with `origin_host` possibly `None`: keep the existing `client is not None` test and use `origin is None or not same_host(url, origin)`).
- Remove `urldefrag` and `urljoin` from the `urllib.parse` import if `ruff` reports them unused.

### Details
- Both refusal logs stay: `refused redirect hop: %s (%s)` and `redirect chain exceeds %d hops, refusing: %s`; both still return `FetchFailed()` (`REQ-005`).
- After the edit `rg -n "_REDIRECT_STATUS|_MAX_REDIRECT_HOPS|urldefrag" scripts/rag/ingestion/http_fetcher.py` returns nothing.

## Compatibility considerations
- No behavior change: same status set, same cap, same hop strings, same decisions; `same_host` equals the old `hostname` inequality.

## Security considerations
- N/A: the cross-host refusal, the address policy and the robots check are unchanged.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_crawler_redirects.py tests/rag/ingestion/test_crawler_network_policy.py -q` (unmodified, including `test_default_port_normalized`); `ruff`, `mypy`, gates.

## Completion criteria
- The page loop reads the shared symbols and no private hop constant remains (`REQ-001`); its failure outcome and logs are unchanged (`REQ-005`); the two comparisons use `same_host` (`REQ-003`).

## Out of Scope
- Unifying the two loops' outcomes; the cap value; the `origin_host` lookup-key derivation.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Switch the status set, hop cap and resolver to the shared vocabulary | Completed | 2026-12-17 | 2026-12-17 | shared vocabulary adopted; pins pass unmodified (49 passed), completion grep clean |
| 2 | Replace the two hostname comparisons in `_hop_policy` with `same_host` (release unit part) | Completed | 2026-12-17 | 2026-12-17 | shared vocabulary adopted; pins pass unmodified (49 passed), completion grep clean |
| 3 | Run the validation sequence (`rules/toolchain.md`) and the redirect and network-policy tests | Completed | 2026-12-17 | 2026-12-17 | shared vocabulary adopted; pins pass unmodified (49 passed), completion grep clean |
| 4 | N/A: documentation is covered by the separate procedure for the crawler doc | N/A | 2026-12-17 | — | documentation covered by the separate procedure for the crawler doc |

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
- **Requirement ID**: `REQ-001` (shared vocabulary), `REQ-003` (same_host), `REQ-005` (distinct outcomes)
- **Source issue**: issues/20261214-221010_crawlrev010_hop-constants-normalization-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-153328_crawlrev010_hop-constants-normalization-duplication.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-154343
- **Related target files**: `scripts/rag/ingestion/http_fetcher.py`
