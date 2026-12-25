## Goal
Modify `_final_result`; move the bounded read to a module function `read_body_within_limit`.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- None beyond the Plan.

## Design decisions
- See the Plan Design section.

## Alternatives considered
N/A: small single-module change.

## Implementation
### Target file
`scripts/rag/ingestion/http_fetcher.py`
### Procedure
Add read_body_within_limit(response, max_bytes); in `_final_result` catch `httpx.HTTPError`, log the URL, and close the response in `finally`.
### Method
Direct edit.
### Details
REQ-001, REQ-002: Read errors escape `fetch_html`; robots needs the same read.

### Companion test files
- `tests/rag/ingestion/test_crawler_network_policy.py`
  - Procedure: add or update cases for REQ-001, REQ-002.
  - Validation: `uv run pytest tests/rag/ingestion/test_crawler_network_policy.py -q`

## Compatibility considerations
N/A: small single-module change.

## Security considerations
N/A: no control is removed or weakened.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag -q`

## Completion criteria
- REQ-001, REQ-002 holds and the validation passes.

## Out of Scope
- Other files.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change | Completed | 20261225-215532 | 20261225-215532 | implemented and validated |
| 2 | Run the validation | Completed | 20261225-215532 | 20261225-215532 | implemented and validated |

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
- **Requirement ID**: REQ-001, REQ-002
- **Source issue**: issues/20261225-211413_crawlbody001_contain-crawler-body-reads.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-215357_crawlbody001_contain-crawler-body-reads.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-215404
- **Related target files**: `scripts/rag/ingestion/http_fetcher.py`, `tests/rag/ingestion/test_crawler_network_policy.py`
