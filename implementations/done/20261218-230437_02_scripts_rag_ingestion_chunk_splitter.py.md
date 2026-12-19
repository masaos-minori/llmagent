## Goal

Remove the local `ChunkMetadata` TypedDict from `scripts/rag/ingestion/chunk_splitter.py` and import it from `rag.ingestion.pipeline_utils` (REQ-001), completing the single-definition move owned by the sibling procedure (seq 01).

## Scope
**Release unit**: N/A: not part of a release unit

- Modify: `scripts/rag/ingestion/chunk_splitter.py` — delete the local `ChunkMetadata` definition (`:118-132`) and add the import.

## Assumptions

- Adversarial verification (20261218) against HEAD `09c92f60d` confirmed the Plan claims: `ChunkMetadata` is defined at `chunk_splitter.py:118-132` and used only inside this module (`_extract_chunk_metadata`, `_build_chunk_payload`); the module already has a `from rag.ingestion.pipeline_utils import (...)` block at `:36-48`, so the import edge exists and no new layer permission is needed.
- The module is 29708 B; deleting the 15-line definition shrinks it (well inside the 32768 B gate).
- Landing order: this edit lands in the same batch as seq 01 (which defines the type in `pipeline_utils.py`); the Plan's Scope Dependency places the whole Plan after the chunkrev002 procedure (`implementations/20261218-224659_01_...`) that edits this module's import block and payload builder. `tools/compute_plan_dependency_order.py` reports this Plan `Ready` at position 7. Sequencing dependency, not a conflict.

## Design decisions

- Import rather than keep-and-assert (Plan UNK-01 recommendation taken by seq 01): this file consumes the single definition; the eight names no longer appear as a definition here (AC-1).

## Alternatives considered

N/A: recorded and rejected in the Plan (UNK-01).

## Implementation
### Target file
`scripts/rag/ingestion/chunk_splitter.py`

### Procedure
1. Delete the `ChunkMetadata` class definition at `:118-132` including its docstring.
2. Add `ChunkMetadata` to the existing `from rag.ingestion.pipeline_utils import (...)` block at `:36-48` (alphabetical position per ruff isort rules).

### Method
Definition deletion plus one import name; no use-site changes — `_extract_chunk_metadata` and `_build_chunk_payload` keep working against the imported type (REQ-001).

### Details
The seq 01 docstring (now in `pipeline_utils.py`) carries the guarantee wording; no docstring text needs porting beyond deletion. `TypedDict` stays imported only if other constructs in the module still use it; the executor must let ruff F401 settle unused imports.

## Compatibility considerations

The type is structurally identical, so mypy sees no change and written bytes are unchanged (no generation retirement). `TestChunkPayloadKeyContract` and the chunk tests pass unmodified (AC-3, via seq 01's companion pins).

## Security considerations

N/A: type relocation only.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run pytest tests/rag/ingestion/test_chunk_splitter.py -q` — green, unmodified assertions (Plan Validation plan).
- `uv run mypy scripts`, `uv run ruff check`, `uv run python tools/check_module_size.py`, `PYTHONPATH=scripts uv run lint-imports` — clean (AC-6).

## Completion criteria

AC-1: the module defines no copy of the eight names and imports `ChunkMetadata`; mypy and ruff are clean.

## Out of Scope

The digest function and key tuple (seq 01), `ChunkJsonRaw` and `is_already_processed` (chunkrev012), the envelope import names (chunkrev002), and the docs page (seq 04).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261219-093841 | 20261219-093841 | Local `ChunkMetadata` definition deleted and the name added to the existing `pipeline_utils` import block (alphabetical position, `:40`). `TypedDict` was dropped from the typing import because nothing else in the module used it (`Literal` is still used by `FileOutcome.status`). The module defines no copy of the eight names; use sites unchanged. Module 29906 B (grew by the chunkrev008 skip-branch edit in the same batch, still inside the gate). |
| 2 | Add or update tests per Validation plan | Completed | 20261219-093841 | 20261219-093841 | No tests added on this row; `test_chunk_splitter.py` assertions pass unmodified, pinned by seq 01's companion class (`TestChunkPayloadKeyContract` and `TestGenerationScopedLayout` untouched). |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261219-093841 | 20261219-093841 | mypy and ruff clean on the file, `check_module_size` and `PYTHONPATH=scripts uv run lint-imports` clean (no new layer edge: the import already existed), full gate run green once for the run unit. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261219-093841 | 20261219-093841 | N/A: documentation is seq 04's row, not this one. |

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
- **Requirement ID**: `REQ-001` (single definition; import it here)
- **Source issue**: issues/20261215-004507_chunkrev007_chunk-metadata-key-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-185816_chunkrev007_chunk-metadata-key-duplication.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-230437
- **Related target files**: `scripts/rag/ingestion/chunk_splitter.py`
