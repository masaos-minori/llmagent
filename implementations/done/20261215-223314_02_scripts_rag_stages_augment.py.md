## Goal
- Repoint the `RagHit` import at `scripts/rag/stages/augment.py:6` from `rag.repository` to `shared.types` and change nothing else in the file (REQ-002).

## Scope
**Release unit**: retrieval-vocabulary import hygiene

## Assumptions
- Verified at HEAD 146f02001: `:6` is exactly `from rag.repository import RagHit`; the file imports no other name from `rag.repository`. Matches the Plan's recorded evidence exactly.
- `scripts/shared/types.py` is the `RagHit` definition site (Plan target row); `.importlinter:23-33` (`shared-is-leaf`, `type = forbidden`) makes `shared` importable by `rag`, so the repointing is a downward import and none of the 10 contracts covers intra-`rag` imports (Plan Architecture analysis).
- `Gated`: `plans/done/20261215-072405_piprev002_dedupe-chunk-formatting-sites.md` phase 7 ("Convert the augment site") converts the block builder in this same file first; that Plan is Frozen and archived but its phases are unexecuted, so this import line must be located by content in the tree after that conversion lands, because the recorded line number `:6` can shift (Plan Depends-on and Assumptions).
- The repointing is behavior-preserving: the re-export at `scripts/rag/repository.py:11-14` is deleted in the same commit by seq 01 (marker) and seq 04 (`stage.py`), and `RagHit` stays defined once in `shared.types`.

## Design decisions
- N/A (mechanical row): the Plan fixes the repointing target; the vocabulary-dependency rationale is the Plan's Reason for Change (a stage needs a shared type name, not a data-access import).

## Alternatives considered
- N/A: the Plan fixes the outcome (REQ-002); keeping the repository import while piprev013 merges modules is rejected by the Plan's release-unit reason (the repointing must be independently revertable precisely because of piprev013's possible merge).

## Implementation
### Target file
`scripts/rag/stages/augment.py`

### Procedure
1. In the Plan Phase 2 commit, change `:6` to `from shared.types import RagHit` and make no other edit to the file (REQ-002; AC-2).
2. Land in the same commit as seq 01's `:13` marker removal, seq 03's `rerank.py` split, and seq 04's `stage.py` edit (one behavior-preserving import-hygiene commit, Plan Phase 2).

### Method
- One-line import replacement; no call-site changes because no call in the file depends on where the name is imported from.

### Details
- After the commit, no file under `scripts/rag/stages/` imports `RagHit` from `rag.repository` (AC-2), which is exactly the check that closes the vocabulary coupling the Issue records.

## Compatibility considerations
- `PYTHONPATH=scripts uv run lint-imports` keeps 10 contracts: `rag -> shared` is a downward import (Plan Architecture analysis).
- The file's stage tests (`tests/rag/test_rag_stages.py`, `tests/rag/test_rag_pipeline_stage.py`) run unchanged (Plan target row Related Tests).

## Security considerations
- N/A: import-location change only.

## Rollback considerations
- One commit restores the old import line; it is deliberately the first unit so a surprise re-export dependency stays independently revertable (Plan Release units).

## Validation plan
- `uv run ruff check .`, `uv run mypy scripts`, and `PYTHONPATH=scripts uv run lint-imports` pass on the import-hygiene commit alone (Plan Phase 2).
- `uv run pytest tests/mcp_servers/rag_pipeline tests/rag/test_rag_stages.py -q` passes (Plan Phase 2).
- `rg -n "RagHit" scripts/rag/stages/` shows only `shared.types` imports (AC-2).
- Executed 2026-12-16 (commit caf023054): the line sat at `:6` unchanged after the landed piprev002 phase 7 conversion; the repointed import landed as its own block above the `rag.*` block because ruff's isort rule (I001) sorted it there - the gate, not the procedure, fixed the placement. ruff/mypy/lint-imports (10 kept) and the 419-test stage/mcp/diagnostics run green on this commit alone.

## Completion criteria
- `augment.py` imports `RagHit` from `shared.types` and nothing else changes in the file, and the import-hygiene commit passes `ruff`, `mypy`, `lint-imports`, and the stage suites on its own (REQ-002; AC-2).

## Out of Scope
- The `repository.py` and `stage.py` marker edits (seq 01, 04), the `rerank.py` split (seq 03), and any block-builder change (piprev002 phase 7, which lands before this document).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Repoint the `RagHit` import in the import-hygiene commit (Plan Phase 2) | Completed | 2026-12-16 | 2026-12-16 | REQ-002; Gated: plans/done/20261215-072405_piprev002_dedupe-chunk-formatting-sites.md phase 7 - that Plan converts the block builder in this file first, so the import line is content-located after it lands |
| 2 | Run `ruff`, `mypy`, `lint-imports`, and the stage suites for the import-hygiene commit (Plan Phase 2) | Completed | 2026-12-16 | 2026-12-16 | AC-2, AC-7 |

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
- **Requirement ID**: REQ-002
- **Source issue**: issues/20261214-204005_piprev005_unconsumed-repository-api.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-085053_piprev005_unconsumed-repository-api.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-223314
- **Related target files**: `scripts/rag/stages/augment.py`
