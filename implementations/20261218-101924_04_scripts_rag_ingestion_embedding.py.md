## Goal

Give `EmbeddingService` the optional injected chunk reader and route `embed_and_store`'s single read through it (REQ-002, REQ-005).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-verified 20261218: `embedding.py` is unchanged since the evidence revision `632771286` (`check_evidence_freshness.py`); the single read is `read_chunk_json(path)` at `embedding.py:90` inside `embed_and_store` (`:85`), which the plan cites correctly.
- Overlap judgment: `ingestrev005` (dead workers) states either implementation order is safe on this constructor; `ingestrev008` deletes the `:91-92`-adjacent defensive branch only if unreachable after this Plan's cache (declared `after`); `ingestrev011`/`012` read the final file shape (sequencing only).

## Design decisions
- Optional trailing constructor parameter `read_chunk: Callable[[Path], ChunkDocument] = read_chunk_json` (plan Design contract), evaluated at call time.
- The `except ChunkFormatError: return IngestionFailureReason.PARSE_FAILED` branch (`:91-92`) is kept: a cache-memoized error re-raises the same exception object, so the failure reason is identical (REQ-005).

## Alternatives considered
- Passing the parsed document into `embed_and_store` from the caller: rejected — `ChunkFactory`'s thread pool calls `embed_and_store(path)` (the `PreparedChunk` contract, `pipeline_utils.py:433`); changing it is the Option A shape the Plan rejected in UNK-01.

## Implementation
### Target file
`scripts/rag/ingestion/embedding.py`

### Procedure
- Extend `__init__(self, embed_url: str, retry_count: int, workers: int, http_client: httpx.Client)` (`embedding.py:31`) with the trailing optional `read_chunk` (new) parameter; store `self._read_chunk`; import `Callable` from `typing`.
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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | |
| 2 | Verify embedding tests stay green (owned by seq 05-07) | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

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
