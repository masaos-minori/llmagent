## Goal
Give the lifecycle test fixtures the validated envelope and `generation_id`, and make the crawl-shaped fixture a valid crawl artifact.

## Scope
**Release unit**: grouping key and continuity with the activation seam

## Assumptions
- Added to the Plan as a fallout row (20261209). Depends on rows 1, 3, 4, and 6.
- Another plan (the embedding validation plan) already changed vectors in this file's collaborators; do not alter them.

## Design decisions
- Reuse the helpers and fixtures already in the file; add no new fixture module.

## Alternatives considered
N/A: test row.

## Implementation
### Target file
`tests/rag/ingestion/test_rag_ingestion_pipeline.py`
### Procedure
- In `tests/rag/ingestion/test_rag_ingestion_pipeline.py`, change `_make_chunk_json` (`:95-115`) to a valid crawl payload (`artifact_type` `crawl`, `created_by` `crawler`, a `generation_id`) and `_make_chunk_output_json` (`:118-146`) to a valid chunk payload with the envelope; update the call sites that rely on the old shapes and any file-name assumptions; keep the embedding pins from the embedding plan (`get_embedding_dims()` vectors).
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
- `uv run pytest tests/rag/ingestion/test_rag_ingestion_pipeline.py tests/integration/test_ingestion_e2e.py`
- `uv run ruff format tests/rag/ingestion/test_rag_ingestion_pipeline.py`; `uv run ruff check tests/rag/ingestion/test_rag_ingestion_pipeline.py`

## Completion criteria
- The lifecycle tests pass under the strict reader and the generation-scoped layout.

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
- **Requirement ID**: REQ-005 (fixtures conform to the strict envelope)
- **Source issue**: `issues/20261125-093151_ragrem006_rag-artifact-generations.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261206-205030_ragrem006_rag-artifact-generations.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-101646
- **Related target files**: `tests/rag/ingestion/test_rag_ingestion_pipeline.py`
