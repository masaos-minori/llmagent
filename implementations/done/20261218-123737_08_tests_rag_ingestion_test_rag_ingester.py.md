# Implementation procedure: tests/rag/ingestion/test_rag_ingester.py

## Goal

Point the two module imports in `tests/rag/ingestion/test_rag_ingester.py` at the surviving modules after the two merges, touching only import lines (REQ-001, REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Verification 20261218 at HEAD `09c92f60d`: superseded on anchors only — the landed dependency batches edited other statements of this file; anchors re-measured live: `from rag.ingestion.chunk_preparation import ChunkFactory` at `:15` and `from rag.ingestion.document_persistence import DocumentStore` at `:17`, inside an isort block that already carries `from rag.ingestion.document_manager import DocumentManager` at `:16` and has no `rag.ingestion.embedding` line yet (plan Target Files row: imports both modules). The six bare `ChunkFactory,` name references at `:181-526` (patch/isinstance positions) keep resolving unchanged through the retargeted import; `DocumentStore` constructions in this file are unchanged.
- Cross-batch: satisfied — the ingestrev004 batch `20261218-110544` and later batches have touched other statements of this file and all dependency batches landed before this verification (plan Dependencies); anchors re-measured by import-line text.
- Landing order: the `ChunkFactory` line lands in the candidate A phase (seq 01, 02, 05, 07), the `DocumentStore` line in the candidate B phase (seq 03, 04, 06, 09).

## Design decisions
- Phase 1: replace the `chunk_preparation` line with `from rag.ingestion.embedding import ChunkFactory` at the isort-sorted position (the block has no `rag.ingestion.embedding` line yet).
- Phase 2: merge `DocumentStore` into the `document_manager` import: `from rag.ingestion.document_manager import DocumentManager, DocumentStore`.
- No test body changes: this file exercises `ChunkFactory` by name (patch positions), not via the deleted wrapper (wrapper calls live in `test_ingester.py`, seq 07).

## Alternatives considered
N/A: single obvious import retarget.

## Implementation
### Target file
`tests/rag/ingestion/test_rag_ingester.py`

### Procedure
- Phase 1: retarget the `ChunkFactory` import. Phase 2: merge the `DocumentStore` import into the `document_manager` line.

### Method
- One import-block edit per phase; run `uv run pytest tests/rag/ingestion -q` after each before the phase's module deletion.

### Details
- After Phase 1 the file is the test-side carrier of the `ChunkFactory` import requirement (REQ-001); `rg -n "from rag.ingestion.embedding import ChunkFactory" tests` must hit.

## Compatibility considerations
- `tests/rag/ingestion/test_rag_ingester.py` is the plan's related test for the `ingester.py` import rows; behavior assertions are unchanged (REQ-004).

## Security considerations
N/A: import lines only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `tests/rag/ingestion/test_rag_ingester.py` | import read-back | `rg -n "chunk_preparation|document_persistence" tests/rag/ingestion/test_rag_ingester.py` | No hits after Phase 2 |
| Behavior | regression | `uv run pytest tests/rag/ingestion -q` | Green, count unchanged (AC-6) |
| Imports | static gate | `PYTHONPATH=scripts uv run lint-imports`; `uv run ruff check` | Clean (AC-5) |

## Completion criteria
- Both classes import from their surviving modules and no test body changed (REQ-001, REQ-003, AC-1, AC-3).

## Out of Scope
- The class moves (seq 01, 03), the module deletions (seq 02, 04), the wrapper retargets (seq 07).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details (both phases) | Completed | — | — |  |
| 2 | N/A: import-only row, no tests added | Completed | — | — |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Docs handled by seq 10, 11 |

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
- **Requirement ID**: `REQ-001` (ChunkFactory import retargeted); `REQ-003` (DocumentStore import retargeted)
- **Source issue**: issues/20261214-215056_ingestrev012_merge-small-ingestion-modules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-181311_ingestrev012_merge-small-ingestion-modules.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-123737
- **Related target files**: `tests/rag/ingestion/test_rag_ingester.py`
