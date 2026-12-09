## Goal
Add `generation_id` to `ChunkDocument` so `ChunkGeneration.from_document` can read it.

## Scope
**Release unit**: grouping key and continuity with the activation seam

## Assumptions
- Execution order: row 21 (`scripts/rag/models_data.py`) was appended to the Frozen Plan as a fallout row, so its `seq` is later than the rows that read the field it adds; implement it before rows 1 and 2 (the owner decides the order; the release unit allows the earlier members to be red until it lands).
- Added to the Plan as a fallout row (20261209): `from_document` reads only DTO attributes (`scripts/rag/ingestion/chunk_grouping.py:47-60`) and `ChunkDocument` had no such field (`scripts/rag/models_data.py:22-37`).
- A defaulted last field keeps every existing constructor valid (`scripts/rag/ingestion/pipeline_utils.py:200`, `scripts/rag/ingestion/chunk_splitter.py:50`, `tests/rag/ingestion/test_chunk_splitter.py:118`).

## Design decisions
- `generation_id: str = ""` as the last field; `CrawlDocument` is unchanged.

## Alternatives considered
A separate return value from `read_chunk_json` was rejected: it breaks the canonical reader signature used by five modules.

## Implementation
### Target file
`scripts/rag/models_data.py`
### Procedure
- Add `generation_id: str = ""` after `normalized_content` in `ChunkDocument`, with a one-line comment.
### Method
- Frozen dataclass; no behavior change.
### Details
- The strict reader (row 1) fills it from the validated envelope; the splitter's `_crawl_to_chunk_document` leaves it empty.

## Compatibility considerations
Additive, defaulted.

## Security considerations
N/A.

## Rollback considerations
Revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion/ -q`
- `uv run ruff format scripts/rag/models_data.py`; `uv run ruff check scripts/rag/models_data.py`; `uv run mypy scripts/rag/models_data.py`

## Completion criteria
- `ChunkDocument(...)` accepts and exposes `generation_id`; all existing constructors still work.

## Out of Scope
`CrawlDocument`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261209-104337 | 20261209-104337 |  |
| 2 | Tests: Covered by the row 9 document. | Completed | 20261209-104337 | 20261209-104337 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) for this file and its tests | Completed | 20261209-104337 | 20261209-104337 |  |
| 4 | Documentation: Documented by the row 18 document. | N/A | — | — | no documentation row matched this procedure's scope |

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
- **Requirement ID**: REQ-002 (generation id reaches the grouping key through the DTO)
- **Source issue**: `issues/20261125-093151_ragrem006_rag-artifact-generations.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261206-205030_ragrem006_rag-artifact-generations.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-101646
- **Related target files**: `scripts/rag/models_data.py`
