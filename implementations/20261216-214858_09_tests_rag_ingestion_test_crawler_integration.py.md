## Goal
- Move the fetcher constructions in this file to the named-argument form and replace the dead-attribute assertion with the effective-value assertion for the values this file's fixtures supply (REQ-006, test values unchanged; REQ-007, effective values asserted).

## Scope
**Release unit**: single parse point and its three component signatures

## Assumptions
- Companion row of row 3 in the plan's classification; it has its own procedure content here because the assertion replacement and ten call-site moves are its work, so this document was generated per row, matching the earlier cycles of this batch.
- Verification finding recorded in the plan: the fixture already supplies the two connection settings, so it gains nothing; only the call shapes and one assertion change.
- Cross-plan overlaps on this file are compatible (plan Assumptions): crawlrev004 adds a boundary case and gives four constructions the bound, crawlrev006 passes a connection at each site, crawlrev009 adds one budget-sharing test, crawlrev010 re-pins four value assertions. Recorded line numbers shift once those plans land, so sites are re-located by content.

## Design decisions
- Keep the fifteen `WebCrawler` constructions unchanged, because that class keeps its config parameter; only the ten `HttpFetcher` sites move.
- Rewrite the assertion at `tests/rag/ingestion/test_crawler_integration.py:443` as the effective value the parse point supplied for the omitted key, so the case asserts what the component actually uses.

## Alternatives considered
- Deleting the case; rejected, `REQ-007` requires the effective-value assertion, and the surviving half at `tests/rag/ingestion/test_crawler_integration.py:444` already reads through the component.

## Implementation
### Target file
`tests/rag/ingestion/test_crawler_integration.py`

### Procedure
- Change the ten `HttpFetcher` constructions that pass `mock_config` to the named-argument form with the same values (`tests/rag/ingestion/test_crawler_integration.py:27-46`).
- Replace the assertion at `tests/rag/ingestion/test_crawler_integration.py:443` with the effective-value assertion, and rename the test so it states the default is applied at the parse point.

### Method
- Keep the fixture contents identical; the case's premise (a config without the key) stays, so the default value 200 is still what the case proves.

### Details
- The module is 1014 lines at HEAD and above the scripts-gate size, but the gate applies to `scripts/**/*.py` only, so the assertion stays in this file.

## Compatibility considerations
- The collected count for this file changes only by the replaced case, per the plan's Validation plan; no assertion is removed without replacement.
- `mock_config` is the single source of values for both the crawler and the fetcher constructions, so the effective-value assertions in row 10 can read the same fixture.

## Security considerations
- N/A: test file only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_crawler_integration.py -q` after rows 3 and 8 land: green, with the replaced assertion failing if the parse point's default changes.
- `uv run python tools/check_test_taxonomy.py` for this module per `rules/tool-gates.md`.

## Completion criteria
- The ten sites use the named-argument form, no assertion reads a facade attribute, the effective-value assertion passes, and the file's collected count moves only by the replaced case.

## Out of Scope
- The constructor changes (rows 1, 3, 6); the `WebCrawler` construction shape; the tests other plans add to this file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Move the ten fetcher constructions to the named-argument form | Pending | — | — | |
| 2 | Replace the dead-attribute assertion with the effective-value assertion | Pending | — | — | |
| 3 | Run the module tests and the test gate (`rules/tool-gates.md`) | Pending | — | — | |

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
- **Requirement ID**: `REQ-006` (test call sites move with identical values), `REQ-007` (effective value asserted per component)
- **Source issue**: issues/done/20261214-221003_crawlrev003_crawler-config-parse-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-235722_crawlrev003_crawler-config-parse-duplication.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-214858
- **Related target files**: `tests/rag/ingestion/test_crawler_integration.py`
