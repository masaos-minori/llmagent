## Goal

Give `EmbeddingService` the optional injected chunk reader and route `embed_and_store`'s single read through it (REQ-002, REQ-005).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Corrected 20261218: `embedding.py` is no longer unchanged since the evidence revision `632771286` — the landed `ingestrev008` batch changed 9 lines; the cited anchors (`__init__` `:31`, `embed_and_store` `:85`, the read `:90`, the except branch `:91-92`) were re-verified against the current file and are unchanged.
- Overlap judgment: `ingestrev005` (dead workers) states either implementation order is safe on this constructor; `ingestrev008` deletes the `:91-92`-adjacent defensive branch only if unreachable after this Plan's cache (declared `after`); `ingestrev011`/`012` read the final file shape (sequencing only).

## Design decisions
- Optional trailing constructor parameter `read_chunk: Callable[[Path], ChunkDocument] = read_chunk_json` (plan Design contract); the default binds `read_chunk_json` at module import, and `RagIngester` injects the cache instead (seq 05). `Callable` comes from `collections.abc` (repo convention).
- The `except ChunkFormatError: return IngestionFailureReason.PARSE_FAILED` branch (`:91-92`) is kept: a cache-memoized error re-raises the same exception object, so the failure reason is identical (REQ-005).

## Alternatives considered
- Corrected 20261218: `PreparedChunk` now lives in `scripts/rag/models_data.py:52` (moved by the landed chunkrev005 batch), not in `pipeline_utils.py`; `ChunkFactory`'s thread pool still calls `embed_and_store(path)` (the `PreparedChunk` contract), so changing it would be the Option A shape the Plan rejected in UNK-01.

## Implementation
### Target file
`scripts/rag/ingestion/embedding.py`

### Procedure
- Extend `__init__(self, embed_url: str, retry_count: int, workers: int, http_client: httpx.Client)` (`embedding.py:31`) with the trailing optional `read_chunk` (new) parameter; store `self._read_chunk`; import `Callable` from `collections.abc` and `ChunkDocument` alongside the existing `PreparedChunk` import.
- Replace `read_chunk_json(path)` at `:90` with `self._read_chunk(path)`; change nothing else.

### Method
- `embed_and_store` runs inside `ChunkFactory`'s thread pool: the injected `ChunkReadCache` is the thread-safe component (seq 01 lock), so no locking is added here (plan Design, concurrency bullet).

### Details
- `RagIngester` builds `EmbeddingService` once (`ingester.py:181`); the construction update belongs to seq 05.

## Compatibility considerations
- The existing four-argument construction keeps working for every caller and test that omits `read_chunk` (new) (REQ-002).
- `ingestrev005` later removes `retry_count`/`workers` dead parameters; the trailing `read_chunk` (new) parameter is independent of that change (mutual compatibility recorded in both plans).

## Security considerations
N/A: no new input surface; HTTP behavior untouched.

## Rollback considerations
N/A: revert the commit; default-argument behavior is identical.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/embedding.py` | existing embedding tests + group count test (seq 06) | `uv run pytest tests/rag/ingestion/test_rag_ingester.py tests/rag/ingestion/test_chunk_read_once.py -q` | Green unchanged; group files parsed once end to end |
| Module gates | Static | `uv run ruff check`; `uv run mypy scripts`; `uv run python tools/check_module_size.py` | Green |

## Completion criteria
- `embed_and_store` reads through `self._read_chunk`; the `PARSE_FAILED` reason for a malformed file is unchanged (AC-3, AC-5).

## Out of Scope
- The dead `retry_count`/`workers` parameters (ingestrev005); the cache and its wiring (seq 01, seq 05); the HTTP retry loop semantics.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261218-131847 | 20261218-131924 | Files: scripts/rag/ingestion/embedding.py |
| 2 | Verify embedding tests stay green (owned by seq 05-07) | Completed | — | 20261218-131924 | test_rag_ingester.py + test_ingester.py green (67 passed) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261218-131924 | 20261218-134631 | gates + mypy scripts green; row 3 closes with the end-of-batch full run |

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
- **Requirement ID**: `REQ-002` (constructor injection); `REQ-005` (failure reason unchanged)
- **Source issue**: issues/20261214-215045_ingestrev001_duplicate-chunk-artifact-parsing.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-175223_ingestrev001_duplicate-chunk-artifact-parsing.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-101924
- **Related target files**: `scripts/rag/ingestion/embedding.py`
