## Goal
- Confirm by reading that this module reaches the changed signature nowhere, so the required argument cannot change any of its assertions (REQ-005).

## Scope
**Release unit**: the required db argument and its test fixtures

## Assumptions
- Measured at HEAD in this cycle: `grep -c get_conditional_headers tests/rag/ingestion/test_crawler_network_policy.py` is 0, while the module constructs `HttpFetcher` 13 times. The plan's earlier claim of two call sites on a shared fixture was invalid, so this row is verification only and no test change belongs here.
- The module's assertions cover the address-policy decision and the content-type gate on `fetch_html()`, which this plan does not change.
- The file is 458 lines, below the 32768 B module-size gate; `tests/rag/ingestion/` is outside `check_test_taxonomy.py`'s classified areas, so no baseline entry is involved.

## Design decisions
- N/A: verification row, no design choice.

## Alternatives considered
- N/A: the row cannot be executed as a modification, because nothing in it calls the changed method.

## Implementation
### Target file
`tests/rag/ingestion/test_crawler_network_policy.py`

### Procedure
- No modification. Read the 13 `HttpFetcher` constructions and confirm none of them is followed by a call to `get_conditional_headers()`; record the result.

### Method
- N/A: read-only verification.

### Details
- If a later plan adds a call site here, the required argument becomes an assertion target at that time; this plan does not pre-empt it.

## Compatibility considerations
- The constructions pass a partial config dict, which is this module's existing shape; this plan changes no constructor signature, so the module is unaffected.

## Security considerations
- N/A: no policy decision changes.

## Rollback considerations
- N/A: revert the commit; nothing is changed here.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_crawler_network_policy.py -q` is green with no change (AC-5).

## Completion criteria
- The read-back confirms zero references to `get_conditional_headers()` in this file and the module stays green unmodified (AC-5).

## Out of Scope
- The call sites in `tests/rag/ingestion/test_crawler_integration.py` (row 4); the assertions in `tests/rag/ingestion/test_robots.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Read-only confirmation that no call site reaches the changed signature, and run this module's suite | Pending | — | — | Document generated this cycle (row 5); read-only row |
| 2 | Run the test gates named in the Validation plan | Pending | — | — | |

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
- **Requirement ID**: `REQ-005` (read-only verification of this module)
- **Source issue**: issues/done/20261214-221006_crawlrev006_conditional-header-dead-fallback.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-074923_crawlrev006_conditional-header-dead-fallback.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-234635
- **Related target files**: `tests/rag/ingestion/test_crawler_network_policy.py`
