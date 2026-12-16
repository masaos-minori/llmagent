## Goal
- Delete `ExpandedQuerySet`, `RagSearchRequest`, `RagSearchResult`, `PipelineExecutionResult`, and `SearchDocsResult` from `scripts/rag/models_result.py` together with the `MqeStatus` import, the `TYPE_CHECKING` import, and the `RankedHit` import block those deletions strand, after recording the per-name consumer baseline (REQ-001, REQ-002).

## Scope
**Release unit**: dead result-DTO removal

## Assumptions
- Verified at HEAD 146f02001: `:18-23` is `ExpandedQuerySet` (the `status: MqeStatus` annotation at `:22`), `:34-39` `RagSearchRequest`, `:42-48` `RagSearchResult` (the `hits: list[RankedHit]` field at `:47`), `:51-58` `PipelineExecutionResult`, `:61-67` `SearchDocsResult`; the imports are `:10` `from typing import TYPE_CHECKING`, `:12` `from rag.enums import MqeStatus`, `:14-15` the `if TYPE_CHECKING:` block importing `RankedHit`; the live DTOs are `SkipInfo` (`:26-31`), `SanitizeResult` (`:70-81`), `SearchDiagnostics` (`:84-122`). All match the Plan's recorded evidence exactly.
- Re-verified dead at HEAD 146f02001: per-name `rg` matches for the five DTOs are only their own declarations plus `docs/21_rag/rag_04_dto-models-types.md:89` (seq 08 rewrites it) and the absence-guard text in `tests/mcp_servers/rag_pipeline/test_mcp_rag_pipeline.py:11-20`, which guards a different module and stays untouched (AC-4). `MqeStatus`'s only readers are this module (`:12`, `:22`) and its own declaration.
- `field` stays used after the deletions: the surviving `SanitizeResult` uses `field(default_factory=...)` at `:80-81`, so the `dataclass`/`field` import at `:9` stays (REQ-002, Plan "Predictable fallout check").
- The baseline recording (Plan Phase 1, REQ-001) runs before any deletion: `rg -l -F` and `rg -n` per name plus the four baseline commands (1050 rag tests, 731 mdq tests, 258 grandfathered docstring rows, checks passed) whose counts go into the commit message.

## Design decisions
- Delete all five DTOs and their stranded imports in one commit (Plan Design decision 1 and Release unit 1 reason): after the deletions `MqeStatus` and `RankedHit` have no reader in this module and `ruff` reports F401, so splitting strands a failing commit.
- Reserve none of the names (Plan Design decision 1): no document in `docs/`, `config/`, `registry/`, `tools/`, or a baseline reserves them, and the only test evidence argues for absence.

## Alternatives considered
- Wiring `SearchQueryError` or `EmbeddingSchemaError` into the retrieval legs instead of pure deletion - rejected by the Plan (Design decision 1): the legs already classify and count failures in `SearchDiagnostics`, and the taxonomy is piprev012's (Plan Assumptions).
- Keeping a DTO as a reservation for a planned feature - rejected: a reservation requires a document that says so, and none exists.

## Implementation
### Target file
`scripts/rag/models_result.py`

### Procedure
1. Run the REQ-001 scans (`rg -l -F <Name> scripts tests docs`, `rg -n "\b<Name>\b" scripts tests docs` for all 14 names) and the baseline gate commands, recording counts before any edit (Plan Phase 1).
2. Delete the five class declarations (`:18-23`, `:34-39`, `:42-48`, `:51-58`, `:61-67`) and the three stranded import lines or blocks (`:10`, `:12`, `:14-15`) in one commit, creating the guard file's `test_dead_result_dtos_not_reintroduced` (new) in the same commit (REQ-002, REQ-008; seq 07 owns the file).
3. Keep `SkipInfo`, `SanitizeResult`, `SearchDiagnostics`, and the `dataclass`/`field` import byte-identical (REQ-002, REQ-011; AC-6 gates via unchanged `tests/rag/test_diagnostics.py` assertions).

### Method
- Straight deletion plus import cleanup; `ruff check` is the tool that proves the stranded imports are gone and none of the survivors was over-deleted.

### Details
- After the deletions the module imports only `dataclass`/`field` from `dataclasses`; the module docstring "Result DTOs for the RAG and ingestion layers." stays accurate for the three survivors.
- `MqeStatus` itself is deleted from `scripts/rag/enums.py` only in Plan Phase 5 (seq 05), after this commit removed its last reader (REQ-006 ordering edge).

## Compatibility considerations
- No runtime behavior change: nothing imports these five DTOs (HEAD re-verification above), and the module keeps its three live exports.
- `.importlinter`: the `rag.models_result -> rag.enums` and `rag.models_result -> shared.types` edges disappear; all 10 contracts are `type = forbidden`, so removal cannot break one (Plan Architecture analysis; AC-7 keeps 10).
- `tools/check_docstrings_baseline.txt:203` is this file's file-level row and must not be edited (REQ-011; AC-7: still 258 grandfathered rows).

## Security considerations
- N/A: pure removal of unconsumed declarations; no live data flow, catch site, or counter is touched (REQ-011).

## Rollback considerations
- One commit restores the five DTOs and three imports with no data, config, or schema migration; the guard function created in the same commit is edited in the same restore commit (Plan Design decision 1 reversibility).

## Validation plan
- `uv run ruff check scripts/rag/models_result.py`: no F401 for `MqeStatus`, `TYPE_CHECKING`, or `RankedHit` (Plan Validation plan).
- `uv run mypy scripts` and `uv run pytest tests/rag -q`: green after the deletion (Plan Validation plan; AC-7).
- `rg -n "\bExpandedQuerySet\b" scripts`: no match (AC-1).
- Executed 2026-12-16 (commit 140ae54f7): all anchors re-verified unchanged at HEAD 7565e6f03; baseline drift against the Plan's recorded numbers - `tests/rag` 1067 passed at execution (1050 at the 146f02001 baseline; piprev001-003 added tests) and `check_docstrings.py` reports 255 grandfathered rows (258 in the Plan). REQ-001 per-name counts went into the commit message.

## Completion criteria
- The module defines exactly `SkipInfo`, `SanitizeResult`, `SearchDiagnostics`, carries no `rag.enums`, `TYPE_CHECKING`, or `RankedHit` reference, and its guard function exists in `tests/rag/test_removed_rag_names.py` from the same commit (REQ-002, REQ-008, REQ-011; AC-1, AC-2).

## Out of Scope
- Deleting `MqeStatus` itself (seq 05, Plan Phase 5), the docs enumeration rewrite (seq 08), the other module deletions (seq 02-06), and any edit to `tests/mcp_servers/rag_pipeline/test_mcp_rag_pipeline.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Record the per-name consumer counts and gate baselines (Plan Phase 1) | Completed | 2026-12-16 | 2026-12-16 | REQ-001; counts go into the commit messages |
| 2 | Delete the five DTOs and the three stranded imports with the guard function (Plan Phase 2) | Completed | 2026-12-16 | 2026-12-16 | REQ-002, REQ-008; one commit with the seq 07 guard creation |
| 3 | Run ruff, mypy, the rag suite, and the AC-1 scan (Plan Phase 2, 9) | Completed | 2026-12-16 | 2026-12-16 | AC-1, AC-2, AC-7 |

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
- **Requirement ID**: REQ-001, REQ-002, REQ-011
- **Source issue**: issues/20261214-204004_piprev004_drop-unused-rag-vocabulary.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-082930_piprev004_drop-unused-rag-vocabulary.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-221251
- **Related target files**: `scripts/rag/models_result.py`
