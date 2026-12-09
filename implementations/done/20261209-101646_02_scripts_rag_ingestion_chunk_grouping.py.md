## Goal
Drop `chunk_type` from `ChunkGeneration`, add `generation_id`, and keep `chunk_type` per chunk so text and code chunks of one generation share one group.

## Scope
**Release unit**: grouping key and continuity with the activation seam

## Assumptions
- Depends on the row 21 document (`ChunkDocument.generation_id`) and the row 1 reader.
- Per Plan design decision D4, continuity is validated at pre-activation (row 1) and by the ingester's existing `set(range(len(files)))` check, not inside `group()`, so grouping stays a pure key operation. This reconciles the row text that mentions rejecting a non-contiguous group: the rejection happens in `ingest_url_group` once the key no longer splits text and code.

## Design decisions
- Key fields become url, title, lang, fetched_at, etag, last_modified, source_file, chunking_strategy, generation_id (nine, same count as today).
- `from_document` copies `data.generation_id`; the class docstring states the new field set.

## Alternatives considered
Keeping `chunk_type` in the key and merging groups afterwards was rejected: the key is what `ingest_url_group` compares.

## Implementation
### Target file
`scripts/rag/ingestion/chunk_grouping.py`
### Procedure
- In `scripts/rag/ingestion/chunk_grouping.py`, remove `chunk_type` and add `generation_id` to `ChunkGeneration` (`:30-60`) and to `from_document`; update the module and class docstrings.
### Method
- No change to `group()` logic: it already builds the key through `from_document`.
### Details
- Field order: replace `chunk_type` in place with `generation_id` as the last field.

## Compatibility considerations
Test constructors of `ChunkGeneration` (`tests/rag/ingestion/test_chunk_grouping.py:236`, `tests/rag/ingestion/test_rag_ingester.py:85`) change in rows 9 and 13.

## Security considerations
N/A: pure data class.

## Rollback considerations
Revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_chunk_grouping.py tests/rag/ingestion/test_rag_ingester.py`
- `uv run ruff format scripts/rag/ingestion/chunk_grouping.py`; `uv run ruff check scripts/rag/ingestion/chunk_grouping.py`; `uv run mypy scripts/rag/ingestion/chunk_grouping.py`

## Completion criteria
- A document with text and code chunks yields one group; chunks of two generations of one URL yield two groups.

## Out of Scope
Continuity validation logic in the splitter (row 1 and row 3).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261209-104337 | 20261209-104337 |  |
| 2 | Tests: Covered by the row 9 and 13 documents. | Completed | 20261209-104337 | 20261209-104337 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) for this file and its tests | Completed | 20261209-104337 | 20261209-104337 |  |
| 4 | Documentation: Documented by the row 16 document. | N/A | — | — | no documentation row matched this procedure's scope |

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
- **Requirement ID**: REQ-002 (grouping key without chunk_type, with generation_id)
- **Source issue**: `issues/20261125-093151_ragrem006_rag-artifact-generations.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261206-205030_ragrem006_rag-artifact-generations.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-101646
- **Related target files**: `scripts/rag/ingestion/chunk_grouping.py`
