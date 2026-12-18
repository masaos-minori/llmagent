## Goal

Give `FileRouter` the optional injected chunk reader and route both of its read sites — the move-failure url lookup and the error-metadata sidecar writer — through it (REQ-002, REQ-005).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Corrected 20261218: `file_routing.py` is no longer byte-identical to the evidence revision `632771286` — the landed `ingestrev008` batch changed 13 lines (strict payload-field accesses); all cited anchors (`:107`, `:149`, `:151`, `:268`, `:279`) were re-verified against the current file and are unchanged.
- Overlap judgment: `ingestrev009` pairs with this Plan on `FileRouter` (declared in the plan's Dependencies; build-versus-write is settled there) and `ingestrev010` targets the journal growth later (declared `after`); neither shares lines with these two read statements.

## Design decisions
- The reader is injected as an optional trailing constructor parameter `read_chunk: Callable[[Path], ChunkDocument] = read_chunk_json` (plan Design contract); the default binds `read_chunk_json` at module import, and `RagIngester` injects the cache instead (seq 05). `Callable` comes from `collections.abc` (repo convention).
- Both sites keep their existing `except ChunkFormatError` handling; a cache-memoized error re-raises the same exception object, so the `pass` fallback at `:151` and the sidecar fallback in `write_error_metadata` behave exactly as today (REQ-005: the unreadable-payload sidecar fallback survives).

## Alternatives considered
- Route only the sidecar read and leave `:149` direct: rejected — `REQ-002` says "at every read site, including `FileRouter.route`'s move-failure branch", and an uncached `:149` read would break the one-parse-per-file goal for a move-failed file.

## Implementation
### Target file
`scripts/rag/ingestion/file_routing.py`

### Procedure
- Extend `__init__(self, registered_dir: Path, chunk_dir: Path)` (`file_routing.py:107`) with the trailing optional `read_chunk` (new) parameter; store `self._read_chunk`.
- Replace `read_chunk_json(path)` at `:149` and at `:279` with `self._read_chunk(path)`; change nothing else in `route` or `write_error_metadata`.

### Method
- All existing `FileRouter(...)` constructions — `ingester.py:184` and the keyword-argument sites in `test_rag_ingester.py` and `test_file_routing.py` — keep working unchanged (REQ-002).

### Details
- Journal, sidecar content (`write_error_metadata`'s dict fields), WARNING/ERROR log texts, and the routing status set stay byte-identical.
- Module size stays well under the 32768 B gate.

## Compatibility considerations
- `test_file_routing.py` and `test_ingestion_summary.py` assertions on sidecar content and counters pass unmodified (REQ-005).
- `ingestrev009` (paired on this class, later plan) builds on the final constructor shape; the trailing optional parameter keeps its constructions source-compatible.

## Security considerations
N/A: no new input surface; sidecar writing semantics unchanged.

## Rollback considerations
N/A: revert the commit; default-argument behavior is identical to today.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/file_routing.py` | existing routing/sidecar tests + rejected-file count test (seq 06) | `uv run pytest tests/rag/ingestion/test_file_routing.py tests/rag/ingestion/test_ingestion_summary.py tests/rag/ingestion/test_chunk_read_once.py -q` | Green unchanged; rejected file parsed once although grouping and the sidecar both need its result |
| Module gates | Static | `uv run ruff check`; `uv run mypy scripts`; `uv run python tools/check_module_size.py` | Green |

## Completion criteria
- Both `file_routing.py` read sites go through `self._read_chunk`; the move-failure `pass` fallback and the sidecar fallback are unchanged (AC-3, AC-5).

## Out of Scope
- Sidecar content schema and the build-versus-write question (ingestrev009); journal growth handling (ingestrev010); the cache itself (seq 01).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261218-131707 | 20261218-131748 | Files: scripts/rag/ingestion/file_routing.py |
| 2 | Verify routing/sidecar tests stay green (owned by seq 05-07) | Completed | — | 20261218-131748 | test_file_routing.py + test_ingestion_summary.py green (19 passed) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261218-131748 | 20261218-134631 | gates + mypy scripts green; row 3 closes with the end-of-batch full run |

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
- **Requirement ID**: `REQ-002` (constructor injection, every read site); `REQ-005` (fallback and sidecar behavior unchanged)
- **Source issue**: issues/20261214-215045_ingestrev001_duplicate-chunk-artifact-parsing.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-175223_ingestrev001_duplicate-chunk-artifact-parsing.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-101924
- **Related target files**: `scripts/rag/ingestion/file_routing.py`
