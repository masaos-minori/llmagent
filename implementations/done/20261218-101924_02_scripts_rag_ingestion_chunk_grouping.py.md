## Goal

Give `ChunkGroupingStrategy` the optional injected chunk reader and route its one grouping read through it (REQ-002, REQ-003, REQ-006 grouping sites).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-verified 20261218: `chunk_grouping.py` is unchanged since the evidence revision `632771286` (`check_evidence_freshness.py` reports no entry for it); the class today has no `__init__` and `group`'s read is the module-level `read_chunk_json(path)` call at `chunk_grouping.py:83`.
- Overlap judgment: `ingestrev008` deletes lines in this file's failure branches after this Plan (declared `after`); no shared lines with `chunkrev` plans (they do not target this file).

## Design decisions
- Corrected 20261218 (adversarial verification): the default argument binds `read_chunk_json` at module import, not at call time, and `test_rag_ingester.py:60` is not a monkeypatch site. The run-scoped contract still holds: `RagIngester` injects the `ChunkReadCache` into this constructor (seq 05) and the cache calls `read_chunk_json` by module-global name (seq 01), so a patch of `rag.ingestion.pipeline_utils.read_chunk_json` — the pattern the seq 06 counting test uses — observes every parse in a run.
- The parameter type is the callable shape `Callable[[Path], ChunkDocument]`; `ChunkReadCache` satisfies it structurally (no Protocol per the Plan's minimal contract).

## Alternatives considered
- Keep the module-level call and pass the cache through `group()` instead of the constructor: rejected — the Plan's contract injects at construction (one injection per component).

## Implementation
### Target file
`scripts/rag/ingestion/chunk_grouping.py`

### Procedure
- Add `__init__(self, read_chunk: Callable[[Path], ChunkDocument] = read_chunk_json) -> None` storing `self._read_chunk`; import `Callable` from `collections.abc` (repo convention: every existing `Callable` import in `scripts/` uses `collections.abc`) and keep the existing `read_chunk_json` import.
- Replace the `read_chunk_json(path)` call inside `group` (`chunk_grouping.py:83`) with `self._read_chunk(path)`.
- Add one sentence to `group`'s docstring stating the contiguity ownership per `REQ-004`: chunk-index contiguity is owned writer-side by `validate_generation` and ingestion-side by `RagIngester.ingest_url_group`, not by grouping (the `ingest_url_group` twin sentence belongs to seq 05).
- Change nothing else: the rejection branches, WARNING texts, `ChunkGeneration`, and the return shape stay byte-identical.

### Method
- The class currently has no constructor, so all `ChunkGroupingStrategy()` constructions keep working (REQ-002 compatibility); `RagIngester` passes the cache (seq 05).

### Details
- Module is small (4.5 KB, gate 32768 B); the `__init__` adds ~200 bytes.
- `ChunkGeneration.from_document` is untouched.

## Compatibility considerations
- The existing construction sites — `RagIngester.__init__` (`ingester.py:184`) and the grouping tests in `tests/rag/ingestion/test_chunk_grouping.py` (e.g. `test_malformed_payload_reports_parse_failed` at `:180`) — keep working with the default argument (REQ-002, REQ-006).
- `chunk_grouping.py` remains a leaf in the import graph (only stdlib + `rag.*` shared imports; no new edge).

## Security considerations
N/A: no new input surface.

## Rollback considerations
N/A: revert the commit; the module's behavior is identical when the default argument is used.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/chunk_grouping.py` | existing grouping tests + counting tests (seq 06/07) | `uv run pytest tests/rag/ingestion/test_rag_ingester.py -q` | Green unchanged; count==len(files) |
| Module gates | Static | `uv run ruff check`; `uv run mypy scripts`; `uv run python tools/check_module_size.py` | Green |

## Completion criteria
- `group()` reads through `self._read_chunk`; the default argument reproduces today's behavior exactly (AC-2, AC-3 grouping site).

## Out of Scope
- Owning and clearing the cache (`ingester.py`, seq 05); the unreachable defensive branches (ingestrev008); `ChunkGeneration` semantics.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261218-131616 | 20261218-131616 | Files: scripts/rag/ingestion/chunk_grouping.py |
| 2 | Verify grouping tests stay green (owned by seq 05-07) | Completed | — | 20261218-131616 | test_chunk_grouping.py + test_rag_ingester.py green (32 passed); count tests land in seq 06/07 |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261218-131616 | 20261218-134631 | gates + mypy scripts green; row 3 closes with the end-of-batch full run |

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
- **Requirement ID**: `REQ-002` (constructor injection); `REQ-003` (route the grouping read); `REQ-006` (grouping count test site)
- **Source issue**: issues/20261214-215045_ingestrev001_duplicate-chunk-artifact-parsing.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-175223_ingestrev001_duplicate-chunk-artifact-parsing.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-101924
- **Related target files**: `scripts/rag/ingestion/chunk_grouping.py`
