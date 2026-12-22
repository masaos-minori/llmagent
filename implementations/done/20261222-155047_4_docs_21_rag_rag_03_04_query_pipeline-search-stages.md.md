## Goal
Record the vec0 query-shape constraint and the orphan-row property in the `SearchStage` KNN statement, so a future reshaping of the vector query does not reintroduce the failure (REQ-004: the constraint is documented as intent and failure behavior).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: the KNN bullet of `### 5.2 SearchStage` in `docs/21_rag/rag_03_04_query_pipeline-search-stages.md`. Not in scope: any other bullet of that document (the MQE bullet belongs to another Plan), code, or tests.

## Assumptions
- Overlap judgment (Plan Step 8b): the MQE-context Plan also targets this file but edits the MQE description, a different region, so the two are compatible; whichever lands second re-reads the file before editing.
- The documented behavior is that of the code change in the previous procedure of this Plan; this edit is made after that change so the text matches the code.

## Design decisions
- State intent and failure behavior, not SQL text (`skills/DESIGN.md` Avoid implementation-reference duplication): what must hold, and what the caller sees when a row set is short.
- Keep it inside the existing KNN bullet or a short sub-bullet; no new section.

## Alternatives considered
N/A: a single-bullet documentation edit.

## Implementation
### Target file
`docs/21_rag/rag_03_04_query_pipeline-search-stages.md`

### Procedure
1. Locate the KNN bullet under `### 5.2 SearchStage` (it currently reads that KNN uses `RagRepository.vector_search(embedding, top_k)` via `sqlite-vec`).
2. Extend it, or add one sub-bullet directly under it, with the following content in the document's existing English style.

### Method
- The vec0 scan must be the only row source of the KNN query: `sqlite-vec` rejects a query that joins the vec0 table and applies an outer limit, so the scan is a subquery with its own neighbor count and the content and document columns are joined outside it.
- The neighbor count passed to the scan is the requested `top_k` capped at the extension maximum (4096); a larger `top_k` returns at most that many rows instead of failing.
- The neighbor bound applies before the joins, so a vector row whose chunk no longer exists shortens the result below `top_k`; this is not an error.

### Details
- Do not quote the SQL text and do not add a code block; refer to `RagRepository.vector_search` as the owner.
- Keep the existing statement that the vector leg degrades on a search error and does not suppress the BM25 hits.

## Compatibility considerations
N/A: documentation only.

## Security considerations
N/A: documentation only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_consistency.py --domain rag` exits 0.
- `uv run python tools/run_validation_gates.py` reports no Fail.

## Completion criteria
- The KNN statement records the subquery requirement, the 4096 cap, and the orphan-row shortfall, in intent form without SQL text.
- The documentation checker reports no finding.

## Out of Scope
- Any other statement of `docs/21_rag/rag_03_04_query_pipeline-search-stages.md`, notably the MQE description edited by another Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the KNN statement of `### 5.2 SearchStage` | Completed | 20261222-160617 | 20261222-160637 | Files: docs/21_rag/rag_03_04_query_pipeline-search-stages.md |
| 2 | Run `uv run python tools/check_docs_consistency.py --domain rag` and the validation gates | Completed | 20261222-160637 | 20261222-160637 | check_docs_consistency --domain rag: No issues found; run_validation_gates: no Fail |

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
- **Requirement ID**: `REQ-004` (document the vec0 query-shape constraint)
- **Source issue**: `issues/20261221-215452_ragvec002_vec0-knn-join-limit.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261222-152543_ragvec002_vec0-knn-join-limit.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-155047
- **Related target files**: `docs/21_rag/rag_03_04_query_pipeline-search-stages.md`
