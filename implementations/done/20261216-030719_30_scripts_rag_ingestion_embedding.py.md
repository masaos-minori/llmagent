## Goal

- Split `scripts/rag/ingestion/embedding.py:19` so `IngestionFailureReason` comes from `rag.enums` and `ChunkFormatError` stays on the `rag.exceptions` line (REQ-007).

## Scope

**Release unit**: ingestion enum moved to the enum module

## Assumptions

- Verified at HEAD 146f02001: `:19` is `from rag.exceptions import ChunkFormatError, IngestionFailureReason`, the first line of the rag import block, above `from rag.ingestion.pipeline_utils import read_chunk_json` at `:20` and `from rag.models_data import PreparedChunk` at `:21`.
- the split rule for this unit: `rag.enums` sorts before `rag.exceptions` under isort (`pyproject.toml:110`), so the new line is the first rag import in the block
- The Frozen `piprev009` Plan's `REQ-007` deleted the `embed_retry` and `embed_workers` config fields, so the retry behavior this module reads is already that Plan's shape when commit 3 lands; this Plan changes only the import (Plan row evidence, `piprev009` `REQ-007`).

## Design decisions

- Apply the same split shape as the other four split files, and change nothing about embedding, batching, or validation - the Plan's embedding-related work was `piprev009`'s (Plan row responsibility).
- Land it in commit 3 with the enum move and the deletion (Plan Release unit 3 reason).

## Alternatives considered

- Re-point the whole line to `rag.enums` and drop `ChunkFormatError` from it: rejected - `ChunkFormatError` is still declared in `rag.exceptions` and is raised by this module's validation paths (Plan row evidence).
- Treat embedding failure reasons as strings now that the enum moves: rejected - member and value changes are outside `AC-8`.

## Implementation

### Target file
`scripts/rag/ingestion/embedding.py`

### Procedure

1. Re-locate the rag import block by content, after `piprev009` landed (Plan Phase 1).
2. Insert `from rag.enums import IngestionFailureReason` above `:19` and rewrite `:19` as `from rag.exceptions import ChunkFormatError` (Plan Phase 4, REQ-007).
3. Leave `first_element_violation`, `read_chunk_json`, and `floats_to_blob` imports and every embedding statement unchanged (Plan row responsibility).
4. Run `uv run ruff check scripts/rag/ingestion`, `uv run mypy scripts`, and `uv run pytest tests/rag/ingestion -q` (Plan Phase 4 gate list).

### Method

- One line added and one two-name line reduced to one name; no body edits.

### Details

- This module's failure reasons are the `EMBEDDING_FAILED` member the enum declares; the member name and value move unchanged in seq 23 (Plan row evidence).
- `PreparedChunk` remains imported from `rag.models_data`, the module this Plan's commit 2 appends `RagConfigImpl` to - a shared module path that needs no further change here (seq 06).

## Compatibility considerations

- `EmbeddingService` is imported by `scripts/rag/ingestion/chunk_preparation.py` (seq 26); its signature is unchanged, so that import line is not touched.

## Security considerations

- Embedding failure reasons recorded by this module keep their values, so the failure audit trail is stable (Plan REQ-007, AC-4).

## Rollback considerations

- Reverting commit 3 restores the two-name import line (Plan Release unit 3 reason).

## Validation plan

- `rg -n "^from rag\.enums import IngestionFailureReason" scripts/rag/ingestion/embedding.py` returns one match, and `git diff -- scripts/rag/ingestion/embedding.py` touches only the import region (AC-4).
- `uv run pytest tests/rag/ingestion -q` is green with the collected count recorded in Plan Phase 1 (514 tests at HEAD 146f02001, Plan Phase 1 baselines).

## Completion criteria

- The embedding module imports the enum from `rag.enums` and keeps `ChunkFormatError` on the `rag.exceptions` line, with unchanged embedding behavior (REQ-007; AC-4).

## Out of Scope

- the embedding retry and worker vocabulary `piprev009` owns; vector-validation helpers in `scripts/shared/`; the enum declaration (seq 23).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-locate the rag import block after `piprev009` landed | Completed | 2026-12-16 | 2026-12-16 | REQ-007 evidence executed in piprev013 commits d583ba334 |
| 2 | Split the import so the enum comes from `rag.enums` | Completed | 2026-12-16 | 2026-12-16 | REQ-007, AC-4 executed in piprev013 commits d583ba334 |
| 3 | Run ruff, mypy, and the ingestion suite | Completed | 2026-12-16 | 2026-12-16 | REQ-008, AC-4 executed in piprev013 commits d583ba334 |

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
- **Related target files**: `scripts/rag/ingestion/embedding.py`

## Execution Result (2026-12-16)
- Verified at `:19` as cited and executed in Commit 3 (d583ba334) with the same pair split; tests pass unchanged.
