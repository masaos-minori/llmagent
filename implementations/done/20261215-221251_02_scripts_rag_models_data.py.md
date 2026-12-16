## Goal
- Delete `EmbeddingResponse` and `ChunkRecord` from `scripts/rag/models_data.py`, keeping the `TYPE_CHECKING` `RagHit` import that the surviving `TwoStageFetchResult` still needs (REQ-003).

## Scope
**Release unit**: dead data-DTO removal with the mdq homonym

## Assumptions
- Verified at HEAD 146f02001: `:16-21` is `EmbeddingResponse`, `:59-68` is `ChunkRecord`, the live DTOs sit at `:24-56` and `:71-108`, `dataclass`/`field` stay used at `:37,54`, and the `if TYPE_CHECKING: from shared.types import RagHit` block at `:12-13` is still needed by `TwoStageFetchResult.hits` at `:107`. All match the Plan's recorded evidence exactly.
- Re-verified dead at HEAD 146f02001: `rg -n "\bEmbeddingResponse\b" scripts tests` and `rg -n "\bChunkRecord\b" scripts tests` match only the two declarations plus the mdq homonym `scripts/mcp_servers/mdq/mdq_models.py:60` (seq 03 deletes it in this same commit); docs matches are the two sections seq 08 deletes.
- The coupling the Issue does not record: `tests/mcp_servers/mdq/test_mdq_model_usage.py` (the `test_every_defined_model_has_a_consumer_in_scripts` guard at `:41-56`) reads the rag `ChunkRecord` declaration as the mdq TypedDict's only consumer, so deleting this DTO without seq 03 turns that `contract` test red (Plan Problem bullet; Plan Design decision 2).
- `tools/_contract_manifests.py:134-140` maps `ChunkSettings` only, not these two names (Plan target-files row evidence).

## Design decisions
- Land this deletion together with the mdq homonym deletion in one commit (Plan Design decision 2 and Release unit 2 reason): the two deletions make each other safe - the rag deletion alone fails the mdq guard, the mdq deletion alone leaves the guard passing on a rag consumer this Plan deletes.
- Keep the `TYPE_CHECKING` `RagHit` import (REQ-003): `TwoStageFetchResult.hits` (`:107`) annotates with it, so over-deleting it would break mypy.

## Alternatives considered
- Leaving the rag `ChunkRecord` undeleted for a later coordinated change - rejected by the Plan: it preserves the false "used by query pipeline" docs claim AC-5 deletes.
- Weakening the mdq guard's consumer scan to exclude `scripts/rag/` - rejected by the Plan: the guard is a `contract` test the mdq domain owns, and its masking weakness is recorded as a separate finding (Plan Assumptions).

## Implementation
### Target file
`scripts/rag/models_data.py`

### Procedure
1. Delete `EmbeddingResponse` (`:16-21`) and `ChunkRecord` (`:59-68`) in the same commit as seq 03's mdq TypedDict deletion and the `test_dead_data_dtos_not_reintroduced` (new) guard function (REQ-003, REQ-004, REQ-008).
2. Keep `ChunkDocument`, `CrawlDocument`, `PreparedChunk`, `ChunkSettings`, `TwoStageFetchResult`, the `dataclass`/`field` import, and the `TYPE_CHECKING` `RagHit` block byte-identical (REQ-003, REQ-011).

### Method
- Straight deletion; `uv run pytest tests/mcp_servers/mdq -q` in the same commit is the coupling's acceptance step (Plan Phase 3).

### Details
- `ChunkRecord` was never a row type: indexed chunks reach SQLite as `PreparedChunk` (`:71-81`), which this document does not touch (Plan Persisted schema check).
- `tools/check_docstrings_baseline.txt:204` is this file's file-level row and must not be edited (REQ-011).

## Compatibility considerations
- After the commit, `rg -n "class ChunkRecord" scripts` returns no match (AC-3), and the mdq guard passes on the reduced model set with its assertion unchanged (Plan Validation plan).
- No import edge changes in this module: the surviving `TYPE_CHECKING` edge to `shared.types` stays (Plan Architecture analysis).

## Security considerations
- N/A: unconsumed declarations only; no live DTO field or persistence path changes (REQ-011).

## Rollback considerations
- One commit restores both this module's DTOs and the mdq TypedDict together with the guard function (Plan Design decision 2 reversibility).

## Validation plan
- `uv run pytest tests/rag tests/mcp_servers/mdq -q`: green with 731 mdq tests including the consumer guard (Plan Phase 3; AC-3).
- `rg -n "class ChunkRecord" scripts`: no match (AC-3).
- `uv run ruff check scripts/rag/models_data.py` and `uv run mypy scripts`: no new violation (AC-7).
- Executed 2026-12-16 (commit a5f303ad5): `tests/rag tests/mcp_servers/mdq` green with 1800 passed (1069 rag incl. the new guard + 731 mdq); `field` stays used in the surviving DTOs (`:29`, `:46`); `rg -n "class ChunkRecord" scripts` no match.

## Completion criteria
- The module defines the five live data DTOs and nothing else, keeps its `RagHit` type-checking import, and its guard function exists from the same commit as seq 03's deletion (REQ-003, REQ-008, REQ-011; AC-1, AC-2, AC-3).

## Out of Scope
- The mdq `ChunkRecord` TypedDict deletion itself (seq 03), the docs sections (seq 08), the guard module (seq 07), and rewriting the mdq guard's consumer scan (Plan Out-of-Scope: separate finding).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the two data DTOs with the mdq co-deletion and the guard function (Plan Phase 3) | Completed | 2026-12-16 | 2026-12-16 | REQ-003, REQ-004, REQ-008; one commit with seq 03/07 |
| 2 | Run the rag and mdq suites, the class scan, and the static checks (Plan Phase 3, 9) | Completed | 2026-12-16 | 2026-12-16 | AC-1, AC-3, AC-7 |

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
- **Requirement ID**: REQ-003, REQ-011
- **Source issue**: issues/20261214-204004_piprev004_drop-unused-rag-vocabulary.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-082930_piprev004_drop-unused-rag-vocabulary.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-221251
- **Related target files**: `scripts/rag/models_data.py`
