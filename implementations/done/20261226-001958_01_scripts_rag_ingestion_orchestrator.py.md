## Goal
Modify `_discover_links_of_unchanged_page`.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `scripts/rag/ingestion/orchestrator.py`.

## Assumptions
- None beyond the Plan.

## Design decisions
- Two statements in the orchestrator; origin, robots and depth rules unchanged.

## Alternatives considered
N/A: decided in the Plan's Design section.

## Implementation
### Target file
`scripts/rag/ingestion/orchestrator.py`
### Procedure
Pass `result.final_url` to `enqueue_links` and add its normalized form to `visited`.
### Method
Direct edit.
### Details
REQ-001: A not-modified page behind a redirect queues the same child URLs as a changed page.

### Companion test files
- `tests/rag/ingestion/test_crawler_integration.py`
  - Procedure: Add the redirect, 304 and relative-link case.
  - Validation: `uv run pytest tests/rag/ingestion/test_crawler_integration.py -q`

## Compatibility considerations
N/A: no signature, schema or setting changes.

## Security considerations
The base is a URL the fetcher already accepted; link filtering is unchanged.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion -q`

## Completion criteria
- The requirements hold and the validation passes.

## Out of Scope
- Redirect policy, conditional-header lookup, persistence.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change | Completed | 20261226-002007 | 20261226-002007 | Implemented and validated |
| 2 | Run the validation | Completed | 20261226-002007 | 20261226-002007 | Implemented and validated |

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
- **Requirement ID**: REQ-001
- **Source issue**: issues/20261226-000109_crawlbase001_resolve-refetched-links-against.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-001952_crawlbase001_resolve-refetched-links-against.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-001958
- **Related target files**: `scripts/rag/ingestion/orchestrator.py`, `tests/rag/ingestion/test_crawler_integration.py`
