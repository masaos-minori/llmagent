## Goal
Add the crawl-envelope shape test on the written payload of both writers.

## Scope
**Release unit**: grouping key and continuity with the activation seam

## Assumptions
- Depends on rows 1 and 4.

## Design decisions
- Reuse the helpers and fixtures already in the file; add no new fixture module.

## Alternatives considered
N/A: test row.

## Implementation
### Target file
`tests/rag/ingestion/test_crawl_persister_lang.py`
### Procedure
- In `tests/rag/ingestion/test_crawl_persister_lang.py`, add tests that the payload written by `crawl_file` (and `save_http` if the file exercises it, otherwise a direct call) has `schema_version` `"1"`, `artifact_type` `crawl`, `created_by` `crawler`, a 16-hex `generation_id`, and passes `read_crawl_json`.
### Method
- Build artifacts with the real writers or the shared fixture helper so the strict reader sees valid envelopes.
### Details
- Keep every pre-existing pin that is unrelated to the envelope or key change unchanged.

## Compatibility considerations
N/A: tests only.

## Security considerations
N/A: tests only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_crawl_persister_lang.py`
- `uv run ruff format tests/rag/ingestion/test_crawl_persister_lang.py`; `uv run ruff check tests/rag/ingestion/test_crawl_persister_lang.py`

## Completion criteria
- The envelope shape is pinned for the written payload.

## Out of Scope
Source changes; sibling plan test changes in the same file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add or update the tests described in Implementation > Procedure | Completed | 20261209-104337 | 20261209-104337 |  |
| 2 | Run the validation sequence (`rules/toolchain.md`) for this test file | Completed | 20261209-104337 | 20261209-104337 |  |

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
- **Requirement ID**: REQ-001, REQ-005 (crawl envelope shape)
- **Source issue**: `issues/20261125-093151_ragrem006_rag-artifact-generations.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261206-205030_ragrem006_rag-artifact-generations.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-101646
- **Related target files**: `tests/rag/ingestion/test_crawl_persister_lang.py`
