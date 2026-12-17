## Goal
- Pin the boundary as a decision of the owner rather than a side effect: the predicate cases and the both-sides enqueue case (REQ-001, REQ-006).

## Scope
**Release unit**: N/A: the plan declares no release unit

## Assumptions
- Each of the eight rows names its own document here; no row is treated as a companion, because the plan lists no companion relationship.
- The boundary is already pinned by `test_enqueue_links_respects_max_depth` at `tests/rag/ingestion/test_crawler_retry_boundary.py:300` (file 310 lines), which is the mutation check the plan asks for: flipping the predicate to exclusive makes that test fail.
- Cross-plan overlap on this module: crawlrev010 reads this file for the predicate's value contract but names `tests/rag/ingestion/test_crawler_integration.py` for its re-pinned assertions, so no assertion style here changes; this row adds cases only.

## Design decisions
- The added predicate cases read the boundary from both sides: at bound 2, a depth of 2 is within the bound and a depth of 3 is not.
- The enqueue case pins both sides in one crawl-like call: a depth-1 page contributes a link enqueued at depth 2, a depth-2 page contributes none.

## Alternatives considered
- N/A: no design decision of its own; the row is the test half of row 1.

## Implementation
### Target file
`tests/rag/ingestion/test_crawler_retry_boundary.py`

### Procedure
- Add the predicate cases at bound 2 (true for depth 2, false for depth 3).
- Add the both-sides enqueue case at bound 2 described in Design decisions.

### Method
- Keep the two existing constructions, which already supply the value; the new cases follow the shape at `tests/rag/ingestion/test_crawler_retry_boundary.py:287`.

### Details
- The existing boundary test at `:300` must pass unmodified (AC-2).

## Compatibility considerations
- No assertion is removed; the file's collected count moves only by the added cases.

## Security considerations
- N/A: test file only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_crawler_retry_boundary.py -q` after row 1 lands: green, and the mutation check (predicate flipped to exclusive) makes the existing boundary test fail.
- `uv run python tools/check_test_taxonomy.py` for this module per `rules/tool-gates.md`.

## Completion criteria
- The predicate cases and the both-sides case exist, the existing boundary test passes unmodified, and the mutation check confirms the boundary is pinned.

## Out of Scope
- The predicate definition (row 1); the boundary-as-decision crawl case in `tests/rag/ingestion/test_crawler_integration.py` (row 8).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the predicate cases and the both-sides enqueue case | Completed | — | — | Verification findings: the shape cite :287 is :284 at HEAD, the boundary test cite :300 still matches. Applied: the two predicate cases at bound 2 and the both-sides enqueue case, which reads the bound from both sides by calling the predicate with depth + 1, the reading row 1 uses at the guard |
| 2 | Run the module tests and the test gate (`rules/tool-gates.md`) | Completed | — | — | 13 passed. Mutation check in this cycle before implementation: flipping the enqueue guard comparison from inclusive to exclusive fails the pinned boundary test, then reverted; check_test_taxonomy reports no findings |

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
- **Requirement ID**: `REQ-001` (the owner's predicate as a decision), `REQ-006` (test call sites and cases keep the same values)
- **Source issue**: issues/done/20261214-221004_crawlrev004_max-depth-bound-owners.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-010030_crawlrev004_max-depth-bound-owners.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-220218
- **Related target files**: `tests/rag/ingestion/test_crawler_retry_boundary.py`
