## Goal
- Add the boundary-as-decision crawl case and give the four constructions that omit the depth argument the value they now require (REQ-003, REQ-004, REQ-006).

## Scope
**Release unit**: N/A: the plan declares no release unit

## Assumptions
- Each of the eight rows names its own document here; no row is treated as a companion, because the plan lists no companion relationship.
- The four constructions at `tests/rag/ingestion/test_crawler_integration.py:504`, `:522`, `:539`, `:556` call only `should_enqueue_link`, which reads no depth, so the supplied value is a fixture value only and no assertion changes.
- Cross-plan overlaps on this file are compatible (plan Assumptions): crawlrev003 owns `mock_config`'s two SQLite keys and the fetcher call shapes, crawlrev006 passes a connection at each call site, crawlrev009 adds one budget-sharing test, crawlrev010 re-pins four assertion-style pins in the enqueue-filter class; this row adds cases and supplies the depth value at the eight sites. Recorded line numbers shift once those plans land, so sites are re-located by content.
- `test_bfs_processes_shallower_depths_first` at `:450` and `test_visited_prevents_duplicate_processing` at `:473` construct no crawler object, so the deleted clause cannot affect them.

## Design decisions
- The added case asserts the boundary as a decision: with bound 1 the depth-1 page is fetched, persisted, and contributes no links; with bound 0 only the start page is fetched.
- The negative construction case asserting `TypeError` from the required argument lives in this file or in `tests/rag/ingestion/test_crawler_config_validation.py`; the plan records it for this row, so the case is written here against the construction that omits the value.

## Alternatives considered
- Keeping the supplied depth values implicit through the removed default; rejected, the argument is required and the values must be written at each site.

## Implementation
### Target file
`tests/rag/ingestion/test_crawler_integration.py`

### Procedure
- Give the four `LinkDiscovery` constructions at `tests/rag/ingestion/test_crawler_integration.py:504`, `:522`, `:539`, `:556` the depth value they now require, with the same values the default produced (0), so behavior is identical.
- Add the boundary-as-decision case for bound 1 and bound 0 (REQ-003 / AC-2).
- Add the negative construction case asserting `TypeError` from the missing argument (REQ-004 / AC-3).

### Method
- No existing assertion changes; `test_304_at_depth_limit_makes_no_extra_request` at `:936` and the bound-1 crawls at `:900` and `:975` pass unmodified.

### Details
- The file is 1014 lines at HEAD and above the scripts-gate size, but the gate applies to `scripts/**/*.py` only, so the added cases stay in this file.

## Compatibility considerations
- The collected count moves only by the two added cases; `mock_config` remains the single source of values for the crawl path, and every value it supplies is in range, so the added validator call changes no assertion.
- The negative construction case asserts the shape crawlrev003's own negative case asserts, for a different component, so it does not duplicate it.

## Security considerations
- N/A: test file only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_crawler_integration.py -q` after rows 1 and 3 land: green at or above the recorded baseline 514 passed for the ingestion suite.
- `uv run python tools/check_test_taxonomy.py` for this module per `rules/tool-gates.md`.

## Completion criteria
- The eight sites supply the value, the two new cases exist and pass, and the pinned cases pass unmodified (AC-2, AC-3).

## Out of Scope
- The predicate (row 1), the clause deletion (row 2), the validator call (row 3); the assertion-style re-pinning crawlrev010 performs; the fetcher call shapes crawlrev003 owns.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Give the four constructions the required value | Completed | — | — | Verification findings: the four construction cites :504 :522 :539 :556 are :541 :559 :576 :593 at HEAD; the supplied values are 0, identical to the removed default. The file is 1105 lines at HEAD, not the recorded 1014, and the size gate applies to scripts only |
| 2 | Add the boundary-as-decision case and the negative construction case | Completed | — | — | Applied: the bound-as-decision pair, bound 1 fetches the depth-1 page and persists it while contributing no links, and bound 0 fetches only the start page; plus the negative construction case asserting TypeError naming max_depth. The pinned depth-0 case cite :936 is :1027 at HEAD and the bound-1 crawl cites :900 and :975 are :1001 and :1070; all pass unmodified. The added cases live in TestNotModifiedLinkDiscovery because that class owns the depth-aware config helper and the saved-URL reader |
| 3 | Run the module tests and the test gate (`rules/tool-gates.md`) | Completed | — | — | 33 passed in this module, 530 in the ingestion suite against the recorded 514; check_test_taxonomy reports no findings |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Requirement ID**: `REQ-003` (behavior unchanged for non-negative values), `REQ-004` (required argument, construction fails), `REQ-006` (test call sites move with identical values)
- **Workflow phase**: plan-to-implementation-procedure
- **Source issue**: issues/done/20261214-221004_crawlrev004_max-depth-bound-owners.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-010030_crawlrev004_max-depth-bound-owners.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-220218
- **Related target files**: `tests/rag/ingestion/test_crawler_integration.py`
