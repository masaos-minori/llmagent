## Goal

- Split `scripts/rag/ingestion/chunk_grouping.py:19` so `IngestionFailureReason` comes from `rag.enums` and `ChunkFormatError` stays on the `rag.exceptions` line (REQ-007).

## Scope

**Release unit**: ingestion enum moved to the enum module

## Assumptions

- Verified at HEAD 146f02001: `:19` is `from rag.exceptions import ChunkFormatError, IngestionFailureReason`, the first line of the rag import block, above `from rag.ingestion.pipeline_utils import read_chunk_json` at `:20` and `from rag.models_data import ChunkDocument` at `:21`.
- the split rule for this unit: `rag.enums` sorts before `rag.exceptions` under isort (`pyproject.toml:110`), so the new line is the first rag import in the block
- The file's `ChunkFormatError` raises and its grouping thresholds are untouched: only the enum's module of origin changes (Plan row responsibility).

## Design decisions

- Split into two single-name lines rather than reordering one multi-name line: the two names now have different homes, and `rag.enums` sorts first (Plan row responsibility).
- Land it in commit 3 with the enum move, the deletion, and the other rewires (Plan Release unit 3 reason).

## Alternatives considered

- Write `from rag.enums import IngestionFailureReason` below the `rag.exceptions` line to minimize the diff: rejected - isort would report the ordering, and `uv run ruff check .` runs in the same commit.
- Re-export the enum from `rag.exceptions`: rejected already at seq 23.

## Implementation

### Target file
`scripts/rag/ingestion/chunk_grouping.py`

### Procedure

1. Re-locate the rag import block by content (Plan Phase 1).
2. Insert `from rag.enums import IngestionFailureReason` above `:19` and rewrite `:19` as `from rag.exceptions import ChunkFormatError` (Plan Phase 4, REQ-007).
3. Confirm the file's failure-reason values and raise sites are unchanged (Plan row responsibility).
4. Run `uv run pytest tests/rag/ingestion/test_chunk_grouping.py -q`, `uv run ruff check scripts/rag/ingestion`, and `uv run mypy scripts` (Plan Phase 4 gate list).

### Method

- One line added and one two-name line reduced to one name; no body edits.

### Details

- `ChunkGeneration` and `ChunkGroupingStrategy` are the names `tests/rag/ingestion/test_chunk_grouping.py` and `scripts/rag/ingestion/ingester.py` import from this module; none of them is affected by the enum's move (Plan rows 29, 31).
- The group-validation reason `GROUP_VALIDATION_FAILED` is one of the six members this unit moves unchanged, and this module is the one that raises the group-validation failures (Plan row evidence, seq 23).

## Compatibility considerations

- The module's public names and signatures are unchanged, so its importers - `ingester.py` (seq 29) and the grouping test (seq 31) - need no edit beyond their own enum rewires.

## Security considerations

- Group-validation failure reasons keep their recorded values (Plan REQ-007, AC-4).

## Rollback considerations

- Reverting commit 3 restores the single two-name import line (Plan Release unit 3 reason).

## Validation plan

- `rg -n "^from rag\.enums import IngestionFailureReason" scripts/rag/ingestion/chunk_grouping.py` returns one match, and `rg -n "^from rag\.exceptions import ChunkFormatError$" scripts/rag/ingestion/chunk_grouping.py` returns one match (AC-4).
- `uv run pytest tests/rag/ingestion/test_chunk_grouping.py -q` is green with unchanged expectations (seq 31, AC-4).

## Completion criteria

- The grouping module imports the enum from `rag.enums` and `ChunkFormatError` from `rag.exceptions`, with no change to its grouping or failure logic (REQ-007; AC-4).

## Out of Scope

- the grouping strategy and its thresholds; `GROUP_VALIDATION_FAILED`'s member definition (seq 23); the ingestion docs sentence (seq 35).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-locate the rag import block | Completed | 2026-12-16 | 2026-12-16 | REQ-007 evidence executed in piprev013 commits d583ba334 |
| 2 | Split the import so the enum comes from `rag.enums` | Completed | 2026-12-16 | 2026-12-16 | REQ-007, AC-4 executed in piprev013 commits d583ba334 |
| 3 | Run the grouping tests, ruff, and mypy | Completed | 2026-12-16 | 2026-12-16 | REQ-008, AC-4 executed in piprev013 commits d583ba334 |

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
- **Related target files**: `scripts/rag/ingestion/chunk_grouping.py`

## Execution Result (2026-12-16)
- Verified at `:19` as cited and executed in Commit 3 (d583ba334): the pair import splits so `ChunkFormatError` still comes from `rag.exceptions`; the module's tests pass unchanged (769-passed run).
