## Goal
- Split the import at `scripts/rag/stages/rerank.py:12` so `RagHit` comes from `shared.types` while `deduplicate_chunks` stays imported from `rag.repository` (REQ-002).

## Scope
**Release unit**: retrieval-vocabulary import hygiene

## Assumptions
- Verified at HEAD 146f02001: `:12` is exactly `from rag.repository import RagHit, deduplicate_chunks`, and the live `deduplicate_chunks(result, cfg.max_chunks_per_doc)` calls sit at `:34` and `:41`. Matches the Plan's recorded evidence exactly.
- Only the vocabulary half of the import moves: `deduplicate_chunks` (`scripts/rag/repository.py:309-316`) is a live retrieval-layer function REQ-008 keeps, so the file keeps one `rag.repository` import (Plan target row).
- No gate from the closed piprev003 Plan: its done-plan "not affected" record and its target rows leave `rerank.py` untouched (verified against `plans/done/20261215-075115_piprev003_refiner-concern-split.md`); its concern split does not change this import.
- No gate from piprev001/piprev002: piprev002 phase 7 converts `augment.py`, not this file (Plan Depends-on).

## Design decisions
- N/A (mechanical row): the Plan fixes the split (REQ-002); the kept `rag.repository` import is the Plan's boundary between vocabulary (moves to `shared`) and retrieval behavior (stays).

## Alternatives considered
- N/A: the Plan fixes the outcome (REQ-002); moving the `deduplicate_chunks` import too is rejected because REQ-008 keeps the function exactly where the calls expect it.

## Implementation
### Target file
`scripts/rag/stages/rerank.py`

### Procedure
1. In the Plan Phase 2 commit, replace `:12` with `from rag.repository import deduplicate_chunks` plus `from shared.types import RagHit` (REQ-002; AC-2).
2. Keep the `:34` and `:41` `deduplicate_chunks` calls and the rest of the file byte-identical (REQ-008).

### Method
- Import-line split only; import ordering follows the file's existing `isort` grouping so `ruff check .` passes without further edits.

### Details
- After the commit the file no longer names `rag.repository` as a source of `RagHit`, closing the second of the two vocabulary dependencies the Issue records (Plan Problem).

## Compatibility considerations
- `tests/rag/test_rag_stages.py` runs unchanged (Plan target row Related Tests).
- `lint-imports` stays at 10 kept contracts: `rag -> shared` is a downward import (Plan Architecture analysis).

## Security considerations
- N/A: import-location change only.

## Rollback considerations
- One commit restores the single old import line (Plan Release units: the unit is independently revertable).

## Validation plan
- `uv run ruff check .` and `uv run mypy scripts` pass on the import-hygiene commit (Plan Phase 2).
- `uv run pytest tests/rag/test_rag_stages.py -q` passes unchanged (Plan target row).
- `rg -n "RagHit" scripts/rag/stages/` shows only `shared.types` imports (AC-2).
- Executed 2026-12-16 (commit caf023054): `RagConfig, RagHit` merged into the file's existing `shared.types` import at `:7`; `from rag.repository import deduplicate_chunks` kept, and the `:34`/`:41` calls untouched. `ruff check .`, `mypy scripts`, `lint-imports` 10 kept, and `tests/rag/test_rag_stages.py` green on this commit.

## Completion criteria
- `rerank.py` imports `RagHit` from `shared.types` and `deduplicate_chunks` from `rag.repository`, its two call sites are untouched, and the import-hygiene commit is green on `ruff`, `mypy`, `lint-imports`, and the stage suites (REQ-002, REQ-008; AC-2).

## Out of Scope
- `deduplicate_chunks` itself (kept, REQ-008), the other import-hygiene edits (seq 01, 02, 04), and any rerank behavior change.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Split the `:12` import in the import-hygiene commit (Plan Phase 2) | Completed | 2026-12-16 | 2026-12-16 | REQ-002, REQ-008 |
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
- **Requirement ID**: REQ-002, REQ-008
- **Source issue**: issues/20261214-204005_piprev005_unconsumed-repository-api.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-085053_piprev005_unconsumed-repository-api.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-223314
- **Related target files**: `scripts/rag/stages/rerank.py`
