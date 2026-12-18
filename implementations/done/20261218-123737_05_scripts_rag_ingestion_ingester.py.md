# Implementation procedure: scripts/rag/ingestion/ingester.py

## Goal

Point the `ChunkFactory` and `DocumentStore` imports in `scripts/rag/ingestion/ingester.py` at their surviving modules after the two merges, touching only import lines (REQ-001, REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Verification 20261218 at HEAD `09c92f60d`: superseded on anchors and size — the landed ingestrev009/010/011 batches (commits `245cb75a4`, `9eb36c169`, `09c92f60d`) edited this file after the evidence revision `632771286`; anchors re-measured live: `from rag.ingestion.chunk_preparation import ChunkFactory` at `:36` and `from rag.ingestion.document_persistence import DocumentStore` at `:38`, inside an isort-ordered block that already carries `from rag.ingestion.document_manager import DocumentManager` at `:37` and `from rag.ingestion.embedding import EmbeddingService` at `:39`. Construction sites (`DocumentManager(db)`, `DocumentStore(db, doc_manager)`, `ChunkFactory(...)`) stay exactly as they are. File is 28432 B (unchanged by this row beyond the import block).
- Cross-batch: satisfied — the ingestrev004/006/007/008/009/010 batches edited `ingester.py` bodies and its module docstring, and the module docstring landed final via the ingestrev011 batch `20261218-122911` before this verification (plan Dependencies). This row touches the import block only: compatible with all of them.
- Landing order: candidate A part (the `ChunkFactory` line) lands with seq 01, 02, 07, 08 in Phase 1; candidate B part (the `DocumentStore` line) lands with seq 03, 04, 06, 09 in Phase 2; either one commit per phase, so this file appears in both phases.
- `.importlinter` has no `rag.ingestion` module-level contract (re-confirmed), so the new import edges need no contract edit; lint-imports keeps package-level contracts green because the edges stay inside `rag.ingestion`.

## Design decisions
- Phase 1: replace the `chunk_preparation` import line by merging `ChunkFactory` into the `embedding` import: `from rag.ingestion.embedding import ChunkFactory, EmbeddingService` (alphabetical, ruff isort).
- Phase 2: replace the `document_persistence` import line by merging `DocumentStore` into the `document_manager` import: `from rag.ingestion.document_manager import DocumentManager, DocumentStore`.
- Nothing else in the file changes: no name, call or docstring edit (plan Target Files row: "Import lines").

## Alternatives considered
- Importing both classes from `rag.ingestion` package re-exports: rejected — `scripts/rag/ingestion/__init__.py` is a 90 B docstring-only module and adding re-exports would be a new public surface (plan Out-of-Scope: the `__init__.py` candidate is rejected).

## Implementation
### Target file
`scripts/rag/ingestion/ingester.py`

### Procedure
- Phase 1: merge the `ChunkFactory` import into the `embedding` import line and delete the `chunk_preparation` line. Phase 2: merge the `DocumentStore` import into the `document_manager` import line and delete the `document_persistence` line.

### Method
- One import-block edit per phase, each followed by `uv run pytest tests/rag/ingestion -q` before the phase's module deletion (seq 02, seq 04).

### Details
- After Phase 1: `rg -n "chunk_preparation" scripts` is empty; after Phase 2: `rg -n "document_persistence" scripts` is empty (AC-1, AC-3).

## Compatibility considerations
- `tests/rag/ingestion/test_rag_ingester.py` exercises this module (plan Target Files row); patch target `rag.ingestion.ingester.SQLiteHelper` is untouched and keeps resolving.
- `python -m rag.ingestion.ingester` still resolves (plan Design, operational dependency inspection).

## Security considerations
N/A: import-line change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/ingester.py` | import read-back | `rg -n "from rag.ingestion.(embedding|document_manager) import" scripts/rag/ingestion/ingester.py` | Both merged import lines present |
| Old names gone | read-back | `rg -n "chunk_preparation|document_persistence" scripts` | No hits after Phase 2 (AC-1, AC-3) |
| Behavior | regression | `uv run pytest tests/rag/ingestion -q` | Green, count unchanged (AC-6) |
| Imports | static gate | `PYTHONPATH=scripts uv run lint-imports`; `uv run ruff check` | Clean (AC-5) |

## Completion criteria
- Both classes import from their surviving modules, the two old import lines are gone, and no other line of the file changed (REQ-001, REQ-003, AC-1, AC-3).

## Out of Scope
- The class moves (seq 01, 03), the module deletions (seq 02, 04), the test retargets (seq 07, 08, 09), the docs (seq 10, 11), the module docstring (ingestrev011 batch), body statements (ingestrev004/006/007/008/009/010 batches).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details (both phases) | Completed | — | — |  |
| 2 | N/A: import-only row, no tests added | N/A | — | — | |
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
- **Related target files**: `scripts/rag/ingestion/ingester.py`
