## Goal
Update the grouping-key construction in `tests/rag/ingestion/test_rag_ingester.py` for the new key shape and give its chunk files the envelope.

## Scope
**Release unit**: grouping key and continuity with the activation seam

## Assumptions
- Depends on rows 1, 2, and 21.

## Design decisions
- Reuse the helpers and fixtures already in the file; add no new fixture module.

## Alternatives considered
N/A: test row.

## Implementation
### Target file
`tests/rag/ingestion/test_rag_ingester.py`
### Procedure
- Change `_group_key` (`:83-95`) to build `ChunkGeneration` without `chunk_type` and with `generation_id`; update the chunk JSON builders in the file to carry the envelope and a `generation_id`.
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
- `uv run pytest tests/rag/ingestion/test_rag_ingester.py`
- `uv run ruff format tests/rag/ingestion/test_rag_ingester.py`; `uv run ruff check tests/rag/ingestion/test_rag_ingester.py`

## Completion criteria
- The file passes with the new key and strict reader.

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
- **Requirement ID**: REQ-002, REQ-005 (grouping-key construction pins)
- **Source issue**: `issues/20261125-093151_ragrem006_rag-artifact-generations.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261206-205030_ragrem006_rag-artifact-generations.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-101646
- **Related target files**: `tests/rag/ingestion/test_rag_ingester.py`
