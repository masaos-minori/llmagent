## Goal
- Give the four `LinkDiscovery` constructions the required value and send the bound only to the owner through the helper (REQ-004, REQ-006).

## Scope
**Release unit**: N/A: the plan declares no release unit

## Assumptions
- Each of the eight rows names its own document here; no row is treated as a companion, because the plan lists no companion relationship.
- The helper at `tests/rag/ingestion/test_robots.py:428-454` builds the owner with the value at `:429` and passes the same value to `CrawlOrchestrator` through the config dict at `:445-451`; the orchestrator stops taking that argument once crawlrev003's named-argument shape lands, so the value goes only to the owner here.
- Cross-plan overlaps on this file are compatible (plan Assumptions): crawlrev008 moves the robots patch seam and passes the cache as a constructor argument, crawlrev010 re-pins three value assertions, crawlrev013 re-points one cross-copy comparison; none touches the depth argument this row supplies. Recorded line numbers shift once those plans land, so sites are re-located by content.

## Design decisions
- Supply the value at each of the four constructions (`:323`, `:339`, `:353`, `:368`) with the value the removed default produced (0), and keep the helper's parametrized value as the single source for the cases that build through it.

## Alternatives considered
- N/A: no design decision of its own; the row is the call-shape half of row 1.

## Implementation
### Target file
`tests/rag/ingestion/test_robots.py`

### Procedure
- Add the depth value to the four `LinkDiscovery` constructions at `tests/rag/ingestion/test_robots.py:323`, `:339`, `:353`, `:368`.
- In the helper, keep passing the value to the owner and remove the copy that reaches `CrawlOrchestrator` once that argument no longer exists.

### Method
- No assertion changes; the mocked collaborators stay.

### Details
- The pins at `:382` and `:520` that record depth 0 keep their meaning because the supplied values are identical.

## Compatibility considerations
- The recorded baseline for this module (30 passed, as crawlrev013 records for its own assertion) stays green; no assertion style changes here.

## Security considerations
- N/A: test file only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_robots.py -q` after rows 1 and 3 land: green.
- `uv run python tools/check_test_taxonomy.py` for this module per `rules/tool-gates.md`.

## Completion criteria
- All eight sites in the two test files supply the value, the helper sends the bound only to the owner, and the module passes with identical values.

## Out of Scope
- The predicate (row 1); the robots patch seam and cache argument (crawlrev008); the value-contract re-pinning (crawlrev010); the orchestrator fixture shape crawlrev003 owns.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the required value at the four constructions and trim the helper's second copy | Completed | — | — | Verification findings: the four construction cites :323 :339 :353 :368 still match, at :324 :340 :356 :374; the helper cite :428-456 is :434-462. Finding beyond the procedure: a ninth site, the direct CrawlOrchestrator construction at :381, supplied max_depth=0 as the named argument crawlrev003 introduced, and it is removed together with the helper's second copy because row 2 deletes the parameter; the helper's call to the owner is now a named argument, not the config dict the procedure describes |
| 2 | Run the module tests and the test gate (`rules/tool-gates.md`) | Completed | — | — | 30 passed; the pins that record depth 0 keep their meaning because the supplied value is identical to the removed default; check_test_taxonomy reports no findings |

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
- **Requirement ID**: `REQ-004` (required depth argument), `REQ-006` (test call sites and fixtures move with identical values)
- **Source issue**: issues/done/20261214-221004_crawlrev004_max-depth-bound-owners.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-010030_crawlrev004_max-depth-bound-owners.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-220218
- **Related target files**: `tests/rag/ingestion/test_robots.py`
