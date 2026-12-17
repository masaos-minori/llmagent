## Goal
- Keep the single construction in this file meaningful after the fallbacks go, since the case exists to show that an empty allowlist refuses a private hop (REQ-004, a required setting supplied or the construction fails; REQ-006, value unchanged).

## Scope
**Release unit**: single parse point and its three component signatures

## Assumptions
- Companion row of row 3 in the plan's classification; it has its own procedure content here because the call must supply every value the empty dict produced, so this document was generated per row, matching the earlier cycles of this batch.
- Cross-plan overlap on this file is compatible (plan Assumptions): crawlrev012 deletes seven cases that call the address check and trims its import; the case at `tests/rag/ingestion/test_crawler_redirects.py:161` is the one that stays, so this row's call must not be deleted. Recorded line numbers shift once that plan lands, so the case is re-located by content.

## Design decisions
- Supply all seven values explicitly at this one site, with the values the empty-dict defaults produced, so the asserted outcome `(False, "non-public destination")` is unchanged; the site is not converted to use a shared fixture, because the point of the case is that no default is involved.
- Verification finding: the site supplies eight values, because row 3 records `skip_external` as an eighth required argument; the value taken is `True`, the one the fallback produced, so the case's outcome is unchanged. The procedure's "retry count 1 or the value the case intends" resolves to 3, the value the empty dict produced, since the procedure requires the values to stay identical.

## Alternatives considered
- Replacing the case with the negative construction case in row 10; rejected: this case pins the refusal through the fetch path, which row 10's case does not.

## Implementation
### Target file
`tests/rag/ingestion/test_crawler_redirects.py`

### Procedure
- Change the single `HttpFetcher({})` construction at `tests/rag/ingestion/test_crawler_redirects.py:162` into the named-argument form with: retry count 1 or the value the case intends, timeout 15, connection settings 30 and 30000, empty path, empty tuple allowlist, bound 2097152.

### Method
- Use the default values the fallbacks produced, except the retry count: read what the case depends on before choosing, since this case does not exercise retries.

### Details
- The assertion after the construction at `tests/rag/ingestion/test_crawler_redirects.py:164` stays unchanged; the monkeypatched resolver and the mocked transport are unaffected.

## Compatibility considerations
- No other construction exists in this file, so no fixture change is needed.

## Security considerations
- N/A: test file only; the refusal the case pins is unchanged.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_crawler_redirects.py -q` after row 3 lands: green.
- `uv run python tools/check_test_taxonomy.py` for this module per `rules/tool-gates.md`.

## Completion criteria
- The construction supplies every value explicitly, the asserted outcome is identical, and the case that crawlrev012 keeps still exists.

## Out of Scope
- The constructor change (row 3); the deletions crawlrev012 performs in this file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Move the single construction to the named-argument form | Completed | 20261217-122200 | 20261217-122200 | Files: tests/rag/ingestion/test_crawler_redirects.py; Step 2 checks clean (structure no findings, stale clean, freshness re-verified after the change). Line drift: procedure cites the site at :162, current file is :163, located by content. Applied the eight named arguments, the seven the procedure lists plus skip_external as recorded in the added Assumption, with the values the empty dict produced, so no default is involved at this site. Kept the case's asserted outcome, the case that crawlrev012 keeps was not deleted |
| 2 | Run the module tests and the test gate (`rules/tool-gates.md`) | Completed | 20261217-122200 | 20261217-124630 | check_test_taxonomy.py passes for this module. The run is 13 passed 12 failed at 20261217-122200. All 12 failures are the TypeError from the WebCrawler construction path, scripts/rag/ingestion/crawler.py:103, attributed to row 8 inside the release unit; the case whose construction this row changed is green, and the integration cases that build the fetcher through WebCrawler cannot pass until row 8 supplies the values. Recorded red state, not a blocker, resolved at the end-of-unit run Cleared at the end-of-unit run, 25 passed for this module at 20261217-124630 against the recorded baseline count of 25. The 12 failures attributed to row 8 are green now that the parse point supplies the eight values. check_test_taxonomy.py stays clean, no patch target moved |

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
- **Requirement ID**: `REQ-004` (a required setting supplied through no fallback), `REQ-006` (test call sites move with identical values)
- **Source issue**: issues/done/20261214-221003_crawlrev003_crawler-config-parse-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-235722_crawlrev003_crawler-config-parse-duplication.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-214858
- **Related target files**: `tests/rag/ingestion/test_crawler_redirects.py`
