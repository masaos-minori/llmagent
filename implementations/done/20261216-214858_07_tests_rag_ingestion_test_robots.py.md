## Goal
- Keep the two orchestrator fixtures passing the same values after the constructor changes, including the three settings the fixture dicts do not name today (REQ-006, test values unchanged).

## Scope
**Release unit**: single parse point and its three component signatures

## Assumptions
- Companion row of row 6 in the plan's classification; it has its own procedure content here because each fixture gains three values, so this document was generated per row, matching the earlier cycles of this batch.
- Cross-plan overlaps on this file are compatible (plan Assumptions): crawlrev004 gives the four `LinkDiscovery` constructions the bound, crawlrev008 passes the cache as a constructor argument, crawlrev010 re-pins three value assertions, crawlrev013 re-points one cross-copy comparison; none of them touches the orchestrator fixture contents this row changes. Recorded line numbers shift once those plans land, so the fixtures are re-located by content.

## Design decisions
- Pass the values as keyword arguments at both fixtures, with the values the component-side defaults produced (empty path, 30, 30000), so the assertions about bounds and delays keep the same meaning.

## Alternatives considered
- N/A: no design decision of its own; the row is the call-shape half of row 6.

## Implementation
### Target file
`tests/rag/ingestion/test_robots.py`

### Procedure
- Change the two `CrawlOrchestrator` constructions at `tests/rag/ingestion/test_robots.py:371` and `:439` so the five named values in their dicts (`:377-384`, `:445-451`) are passed as arguments, and add the three connection values the defaults produced.

### Method
- No assertion changes; the mocked collaborators stay.

### Details
- The first fixture is a helper method used by several cases, so the added values apply to every case that builds through it.

## Compatibility considerations
- Both fixtures feed cases that assert bounds and fetch order; since the values are identical, no case's meaning shifts.

## Security considerations
- N/A: test file only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_robots.py -q` after row 6 lands: green.
- `uv run python tools/check_test_taxonomy.py` for this module per `rules/tool-gates.md`.

## Completion criteria
- Both fixtures use the named-argument form, the eight values they pass are identical to the values the defaults produced, and the file passes unchanged otherwise.

## Out of Scope
- The constructor change (row 6); the `LinkDiscovery` constructions and the value re-pinning other plans add to this file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Move both fixtures to the named-argument form and add the three connection values | Completed | 20261217-122430 | 20261217-122430 | Files: tests/rag/ingestion/test_robots.py; Step 2 checks clean (structure no findings, stale clean, freshness re-verified after the change). Line drift: procedure cites the constructions at :371 and :439 and the dicts at :377-384 and :445-451; the current sites are the two helper methods at :371 and :440 after crawlrev002 and crawlrev007 added cases, located by content. Both fixtures pass the eight values as keyword arguments with the values the defaults produced for the three connection settings, empty path, 30, and 30000. No assertion and no mocked collaborator changed |
| 2 | Run the module tests and the test gate (`rules/tool-gates.md`) | Completed | 20261217-122430 | 20261217-124630 | check_test_taxonomy.py passes for this module. The run is 27 passed 3 failed at 20261217-122400; the three failures are the TypeError from the WebCrawler construction path, scripts/rag/ingestion/crawler.py:103, attributed to row 8 inside the release unit. The cases that build through these two fixtures are green, which shows the added values keep the same meaning. Recorded red state, not a blocker Cleared at the end-of-unit run, 30 passed for this module at 20261217-124630 against the recorded baseline count. The 3 failures attributed to row 8 are green. check_test_taxonomy.py stays clean |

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
- **Requirement ID**: `REQ-006` (test call sites and fixtures move to the new form with identical values)
- **Source issue**: issues/done/20261214-221003_crawlrev003_crawler-config-parse-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-235722_crawlrev003_crawler-config-parse-duplication.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-214858
- **Related target files**: `tests/rag/ingestion/test_robots.py`
