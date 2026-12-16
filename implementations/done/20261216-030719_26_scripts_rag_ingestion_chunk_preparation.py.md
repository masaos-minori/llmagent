## Goal

- Re-point `scripts/rag/ingestion/chunk_preparation.py:16` to `rag.enums`, the one importer in this unit whose `rag.exceptions` import holds no other name (REQ-007).

## Scope

**Release unit**: ingestion enum moved to the enum module

## Assumptions

- Verified at HEAD 146f02001: `:16` is `from rag.exceptions import IngestionFailureReason`, the first line of the rag import block, above `from rag.ingestion.embedding import EmbeddingService` at `:17` and `from rag.models_data import PreparedChunk` at `:18`.
- Verified at HEAD 146f02001: the file imports nothing else from `rag.exceptions`, so this rewire is a module-name change on one line rather than a split (Plan row evidence).
- the shared-batch landing rule in the Plan's Assumptions applies to this file even though no closed Plan owns a target row on it: `piprev006` names its `extra={...}` call sites in its reference table (`:39`, `:107`) without editing it, and `piprev007` and `piprev009` also name it, so its state must be re-read at execution time rather than assumed from HEAD

## Design decisions

- Change the module in place and keep the line position: `rag.enums` is the first rag import alphabetically in this block, so the line does not move (Plan row responsibility, `pyproject.toml:110`).
- Land it in commit 3 with the enum move and the other nine rewires, because the deletion in seq 24 strands this import in the same commit (Plan Release unit 3 reason).

## Alternatives considered

- Import `rag.exceptions` and reference `exceptions.IngestionFailureReason`: rejected - the repository's ingestion modules use from-imports for these names, and a module import would sort and read differently from its eight siblings (Plan row evidence).
- Leave the file for a later cleanup Plan: rejected - commit 3 deletes the name from `rag.exceptions`, which makes the file unimportable and fails commit 3's own gate run.

## Implementation

### Target file
`scripts/rag/ingestion/chunk_preparation.py`

### Procedure

1. Re-locate the rag import block by content (Plan Phase 1).
2. Rewrite `:16` as `from rag.enums import IngestionFailureReason` (Plan Phase 4, REQ-007).
3. Confirm no other line of the file changes (Plan row responsibility).
4. Run `uv run mypy scripts` and `uv run ruff check scripts/rag/ingestion` (Plan Phase 4 gate list).

### Method

- One import-line module change; no body edits.

### Details

- The module builds `PreparedChunk` objects and raises `ChunkFormatError`-adjacent failures through its callees, so its only direct enum reference is the reason value it attaches (Plan row evidence).
- This file has no dedicated test module in the Plan's rows; its coverage arrives through `tests/rag/ingestion/test_ingester.py` and `tests/rag/ingestion/test_rag_ingester.py` (seq 33, seq 34).

## Compatibility considerations

- `EmbeddingService` (seq 30) and `ChunkGroupingStrategy` (seq 27) are rewired in the same commit, so the ingestion subpackage's import graph stays consistent at every commit boundary (Plan rows 25 to 30).

## Security considerations

- No behavior change; the enum values this module attaches to failures are unchanged.

## Rollback considerations

- Reverting commit 3 restores the import line together with the enum's old home (Plan Release unit 3 reason).

## Validation plan

- `rg -n "rag\.exceptions" scripts/rag/ingestion/chunk_preparation.py` returns no match, and `rg -n "^from rag\.enums import IngestionFailureReason" scripts/rag/ingestion/chunk_preparation.py` returns one match (AC-4).
- `uv run mypy scripts` reports the Plan Phase 1 baseline error state, and `uv run ruff check scripts/rag/ingestion` reports no finding (Plan Phase 1 baselines, AC-4).

## Completion criteria

- `scripts/rag/ingestion/chunk_preparation.py` imports `IngestionFailureReason` from `rag.enums` and imports nothing from `rag.exceptions` (REQ-007; AC-4).

## Out of Scope

- the chunk preparation logic; `scripts/rag/ingestion/embedding.py` (seq 30); the enum declaration and deletion (seq 23, seq 24).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-locate the rag import block | Completed | 2026-12-16 | 2026-12-16 | REQ-007 evidence executed in piprev013 commits d583ba334 |
| 2 | Rewrite the import as `from rag.enums import IngestionFailureReason` | Completed | 2026-12-16 | 2026-12-16 | REQ-007, AC-4 executed in piprev013 commits d583ba334 |
| 3 | Run mypy and ruff for commit 3 | Completed | 2026-12-16 | 2026-12-16 | REQ-008, AC-4 executed in piprev013 commits d583ba334 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | —

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-007
- **Source issue**: issues/done/20261214-204013_piprev013_merge-small-rag-modules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-140156_piprev013_merge-small-rag-modules.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-030719
- **Related target files**: `scripts/rag/ingestion/chunk_preparation.py`

## Execution Result (2026-12-16)
- Verified at `:16` as cited and executed in Commit 3 (d583ba334) by renaming the module in place; usage sites unchanged.
