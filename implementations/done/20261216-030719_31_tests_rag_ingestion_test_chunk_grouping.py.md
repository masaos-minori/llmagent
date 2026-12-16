## Goal

- Re-point `tests/rag/ingestion/test_chunk_grouping.py:18` from `rag.exceptions` to `rag.enums`, with no assertion change, so the grouping test asserts against the enum's new home (REQ-007).

## Scope

**Release unit**: ingestion enum moved to the enum module

## Assumptions

- Verified at HEAD 146f02001: `:18` is `from rag.exceptions import IngestionFailureReason`, above `from rag.ingestion.chunk_grouping import ChunkGroupingStrategy` at `:19`; `:18` is the file's only `rag.exceptions` reference.
- The file's group-validation cases compare failure reasons against `IngestionFailureReason.GROUP_VALIDATION_FAILED`, whose member and value are unchanged by the move (Plan row evidence, seq 23).
- `rag.enums` sorts before `rag.ingestion`, so the re-pointed line keeps its position in the import block (Plan row evidence, `pyproject.toml:110`).

## Design decisions

- Change the module name only, keeping every assertion literal and comparison identical: the test's meaning is that a specific reason is recorded, not which module declares it (Plan row responsibility, AC-8).
- Land it in commit 3 with the enum move, the deletion, and the production rewires, because commit 3 removes the name from `rag.exceptions` (Plan Release unit 3 reason).

## Alternatives considered

- Inline the reason strings in the assertions instead of importing the enum: rejected - it weakens the test and changes expectations, which `AC-8` forbids.
- Import the enum from `rag.exceptions` through a re-export: rejected already at seq 23.

## Implementation

### Target file
`tests/rag/ingestion/test_chunk_grouping.py`

### Procedure

1. Re-locate the import pair by content (Plan Phase 1).
2. Rewrite `:18` as `from rag.enums import IngestionFailureReason` (Plan Phase 4, REQ-007).
3. Confirm every assertion, fixture, and monkeypatch target is byte-identical (Plan row responsibility).
4. Run `uv run pytest tests/rag/ingestion/test_chunk_grouping.py -q` and `uv run ruff check tests/rag/ingestion` (Plan Phase 4 gate list).

### Method

- One import-line module change; no body edits.

### Details

- The file's patch targets are `rag.` strings validated by `tools/check_mock_patch_targets.py`; `AC-8` requires that set to be identical before and after the batch (Plan AC-8).
- `ChunkGroupingStrategy` and `ChunkGeneration` come from `scripts/rag/ingestion/chunk_grouping.py` (seq 27), which this Plan rewires in the same commit without changing its public names.

## Compatibility considerations

- No closed Plan targets this file, so its state at execution time is the HEAD state apart from commit 3 itself (Plan row evidence).

## Security considerations

- The reasons the test asserts are the recorded failure vocabulary; they are unchanged (Plan REQ-007, AC-4).

## Rollback considerations

- Reverting commit 3 restores the import line together with the enum's old home (Plan Release unit 3 reason).

## Validation plan

- `rg -n "rag\.exceptions" tests/rag/ingestion/test_chunk_grouping.py` returns no match, and `rg -n "^from rag\.enums import IngestionFailureReason" tests/rag/ingestion/test_chunk_grouping.py` returns one match (AC-4).
- `uv run pytest tests/rag/ingestion/test_chunk_grouping.py -q` is green with unchanged expectations, and `git diff` shows only the import line (AC-4).

## Completion criteria

- The grouping test imports `IngestionFailureReason` from `rag.enums` and its assertions are unchanged (REQ-007; AC-4).

## Out of Scope

- the grouping assertions; the production grouping module (seq 27); the enum declaration (seq 23).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-locate the import pair | Completed | 2026-12-16 | 2026-12-16 | REQ-007 evidence executed in piprev013 commits d583ba334 |
| 2 | Re-point the import to `rag.enums` | Completed | 2026-12-16 | 2026-12-16 | REQ-007, AC-4 executed in piprev013 commits d583ba334 |
| 3 | Run the grouping tests and ruff | Completed | 2026-12-16 | 2026-12-16 | REQ-008, AC-4 executed in piprev013 commits d583ba334 |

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
- **Related target files**: `tests/rag/ingestion/test_chunk_grouping.py`

## Execution Result (2026-12-16)
- Verified at `:18` as cited and executed in Commit 3 (d583ba334) in place; the module's tests pass with unchanged expectations.
