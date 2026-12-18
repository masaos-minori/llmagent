## Goal

Supply the worker count to exactly one collaborator: construct `EmbeddingService` without it in `scripts/rag/ingestion/ingester.py` (REQ-002).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-verified 20261218 (implementation pass): the file changed since the evidence revision `632771286` — remote commit `c16f60dca` added `read_chunk=self._chunk_read_cache` to the `EmbeddingService(...)` construction, which now spans `:184-189`; `ChunkFactory(self._embedding_service, self._embed_workers)` sits at `:424` and the `embed_workers` code default `4` is read at `:172` (file 27468 B). The deletion keeps the `read_chunk` keyword argument: the call becomes `EmbeddingService(self._embed_url, self._embed_retry, self._client, read_chunk=self._chunk_read_cache)` — the plan Assumptions record this adaptation ("the second implementer updates the call").
- Superseded record — Re-verified 20261218 at the planning pass: the file was unchanged since the evidence revision `632771286`; anchors held: the `EmbeddingService(self._embed_url, self._embed_retry, self._embed_workers, self._client)` construction at `:181-183`, the `ChunkFactory(self._embedding_service, self._embed_workers)` construction at `:404`, and the `embed_workers` code default `4` read at `:171` (not changed by this plan; file 26691 B).
- Landing order: same phase as seq 01 (plan Phase 2) — the constructor arity change and its only call-site update land together so every commit boundary builds.
- Cross-batch: the ingestrev001 batch `20261218-101924` edits `__init__` (config reads) and the `ChunkFactory` construction (trailing reader argument of its chunk-read-cache change), and the ingestrev003 batch `20261218-104852` seq 05 edits the `get_or_create` call at `:386`-`:395`; this row edits only the `:181-183` argument list — different statements, any landing order (recorded in the plan's Assumptions; re-anchor by the constructor call text if lines shift).

## Design decisions
- Delete the `self._embed_workers` argument from the `EmbeddingService(...)` call, keeping the remaining positional order `(embed_url, retry_count, http_client)`; `ChunkFactory(self._embedding_service, self._embed_workers)` at `:404` stays byte-identical (REQ-002: the value reaches exactly one collaborator).
- The code default `4` at `:171` is not touched: the value decision (`embed_workers = 1` configured vs `4` default) is out of scope by the Issue's constraint (`UNK-05`, recorded in `rag_05_01`, seq 06).

## Alternatives considered
- Keeping the argument for symmetry: rejected — the field is inert (read nowhere) and the plan names the deletion (plan Implementation Intent, `UNK-01`).

## Implementation
### Target file
`scripts/rag/ingestion/ingester.py`

### Procedure
- Delete the `self._embed_workers` argument from the construction at `:184-189`, keeping the remaining positional order and the `read_chunk=self._chunk_read_cache` keyword (per Assumptions, re-verified live).
- No other statement changes: `:171`, `:404` and every other `__init__` line are untouched.

### Method
- Plan Phase 2; committed with seq 01 (constructor and call-site arity change together).

### Details
- After the change `rg -n "_embed_workers" scripts/rag/ingestion/ingester.py` shows only the definition/read at `:171` and the `ChunkFactory` constructor use at `:404` (AC-3).

## Compatibility considerations
- Mock-based pipeline tests (`tests/rag/ingestion/test_rag_ingester.py`, `tests/rag/ingestion/test_ingester.py`) construct the ingester through the ingestion dict and patch at method level, so a constructor arity change is transparent to them (plan target row's test column).
- `RagIngester.__init__` is the only production construction site of `EmbeddingService` (plan Design consumer scan).

## Security considerations
N/A: argument removal.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/ingester.py` | pipeline suites | `uv run pytest tests/rag/ingestion -q` | Green (AC-3) |
| Readback | rg | `rg -n "_embed_workers" scripts/rag/ingestion/ingester.py` | Definition plus the single `ChunkFactory` use (AC-3) |
| Types | Static | `uv run mypy scripts`; `uv run ruff check` | Green |

## Completion criteria
- `EmbeddingService` is constructed without the worker count and `ChunkFactory` still receives it; `_embed_workers` has exactly one consumer besides its definition (AC-3).

## Out of Scope
- The constructor deletion in `embedding.py` (seq 01); the tests (seq 03); the docs (seq 04-06); the `embed_workers` value decision (`UNK-05`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | implemented and validated 20261218 |
| 2 | N/A: covered by existing pipeline suites | N/A | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | implemented and validated 20261218 |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation owned by seq 04-06 |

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
- **Requirement ID**: `REQ-002` (one collaborator receives the worker count)
- **Source issue**: issues/20261214-215049_ingestrev005_embedding-service-dead-workers.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-180140_ingestrev005_embedding-service-dead-workers.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-111732
- **Related target files**: `scripts/rag/ingestion/ingester.py`
