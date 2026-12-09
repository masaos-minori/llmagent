## Goal
Update the writer-output and prune pins for generation-scoped names, the manifest, and the pointer; add pre-activation validation cases.

## Scope
**Release unit**: grouping key and continuity with the activation seam

## Assumptions
- Depends on row 3. This file has high churn (15 in 30 days); keep edits local to the affected tests.

## Design decisions
- Reuse the helpers and fixtures already in the file; add no new fixture module.

## Alternatives considered
N/A: test row.

## Implementation
### Target file
`tests/rag/ingestion/test_chunk_splitter.py`
### Procedure
- In `tests/rag/ingestion/test_chunk_splitter.py`, update the key-contract test (`:967-1005`: `_EXPECTED_KEYS` gains `generation_id`, file lookup by the generation-scoped pattern), the sentinel and name pins that rely on `{stem}-{idx:04d}.json`, and the prune pins (`:1255-1365`) to the post-activation cleanup; keep the publish-order pins; add: manifest content, pointer value, skip when active, forced rebuild replaces the generation.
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
- `uv run pytest tests/rag/ingestion/test_chunk_splitter.py`
- `uv run ruff format tests/rag/ingestion/test_chunk_splitter.py`; `uv run ruff check tests/rag/ingestion/test_chunk_splitter.py`

## Completion criteria
- All pins match the new layout; publish-order and temp-file cleanup pins still hold.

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
- **Requirement ID**: REQ-003, REQ-005 (writer and manifest pins)
- **Source issue**: `issues/20261125-093151_ragrem006_rag-artifact-generations.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261206-205030_ragrem006_rag-artifact-generations.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-101646
- **Related target files**: `tests/rag/ingestion/test_chunk_splitter.py`
