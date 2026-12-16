## Goal
- Pass `rrf_k=` at the nine default-omitting `FusionStage(` sites in `tests/rag/test_rag_stages.py` and add `test_fusion_stage_requires_rrf_k` (new) with `pytest.raises(TypeError)`, so the deleted default cannot return silently (REQ-003, REQ-007).

## Scope
**Release unit**: single-owner declarations

## Assumptions
- Verified at HEAD 146f02001: the fusion block spans `:960-1075`; the no-argument sites `stage = FusionStage()` sit at `:964,998,1009,1023,1038,1046`; the `use_rrf`-only sites `FusionStage(use_rrf=True)` sit at `:1050,1060,1073`; the two sites at `:969,986` already pass `rrf_k=20` and stay as they are. Matches the Plan's recorded evidence (no source change since the freeze, so the recorded numbers still measure).
- The new guard test's bare `FusionStage()` inside `pytest.raises(TypeError)` is the single match AC-3 expects when it counts 15 `FusionStage(` test sites - the text AC-3 otherwise excludes by design (Plan Assumptions, AC scoping).
- No gate on this row: none of the five gated Frozen Plans edits this file.
- Adversarial verification 2026-12-16 at HEAD f00ed6e33: all five gated Plans have landed; the file is unchanged since 146f02001 - the fusion block spans `:960-1075`, the six no-argument sites sit at `:964,998,1009,1023,1038,1046`, the three `use_rrf`-only sites at `:1050,1060,1073`, and the two `rrf_k=20` sites at `:969,986`, all re-confirmed byte-identical. Correction: the sites at `:1050` and `:1060` read `FusionStage(use_rrf=False)`; only `:1073` is `use_rrf=True` (the recorded bullet mislabels the first two; the edit procedure - add the `rrf_k` keyword, keep `use_rrf` as written - is unaffected). Baseline: 76 cases collected.

## Design decisions
- `test_fusion_stage_requires_rrf_k` (new) asserts construction-time `TypeError`, not a runtime failure: with the keyword-only required parameter, omission fails at `FusionStage()` (Plan Design decision 3).
- The nine updated sites pass explicit `rrf_k` values that keep each block's assertions true; the existing `rrf_k=20` sites show explicit values are the established style of this block (REQ-007).

## Alternatives considered
- Omitting the guard test - rejected: the guard is what keeps the deleted default from returning silently (Plan target-file row).
- Parametrizing over the two default-omitting forms (`FusionStage()` and `FusionStage(use_rrf=True)`) - the single bare-`FusionStage()` guard is what AC-3's 15-site count pins; `use_rrf`-only omission raises the same `TypeError` but the Plan names one guard test.

## Implementation
### Target file
`tests/rag/test_rag_stages.py`

### Procedure
1. Plan Phase 3 (commit 2): locate the fusion block by content and rewrite each of the nine sites - `stage = FusionStage()` becomes `stage = FusionStage(rrf_k=<value>)`, `stage = FusionStage(use_rrf=True)` becomes `stage = FusionStage(rrf_k=<value>, use_rrf=True)` - choosing values that keep every existing assertion in the block valid (REQ-003, REQ-007; AC-3).
2. Add `test_fusion_stage_requires_rrf_k` (new) in the same block: `with pytest.raises(TypeError): FusionStage()` (REQ-007; AC-3).
3. Leave the two `FusionStage(rrf_k=20)` sites and every other test in the file byte-identical (REQ-009).

### Method
- New symbol (guard test, new): `test_fusion_stage_requires_rrf_k` (new).
- After the commit run `uv run ruff check .`, `uv run mypy scripts`, and `uv run pytest tests/rag/test_rag_stages.py -q`; then the four-suite acceptance set (Plan Phase 3).

### Details
- The file's other stage blocks (MQE, rerank, refiner tests) are untouched (REQ-009).
- `rg -n "FusionStage\(" tests` must report 15 matches after the commit: 14 carrying `rrf_k` (the nine updated sites, the two `rrf_k=20` sites, the seq 09 site, and the `test_rag_pipeline_stage.py:249,259` pair) plus the guard (AC-3).

## Compatibility considerations
- `tests/rag/test_rag_pipeline_stage.py:249,259` already pass `rrf_k=60` and stay untouched; they run in the same acceptance set as a regression check (REQ-007).
- AC-3's count intentionally includes the guard's forbidden-text call; counting it is the Plan's correction of the Issue's "no match" form (Plan Assumptions).

## Security considerations
- N/A for behavior: the tests exercise construction only (REQ-003).

## Rollback considerations
- The nine site edits and the guard revert with the seq 02/03 commit unit; the guard must be removed together with any restored default (seq 02 Rollback).

## Validation plan
- `uv run pytest tests/rag/test_rag_stages.py -q` green with the nine explicit sites and the new guard (Plan Phase 3).
- `rg -n "FusionStage\(" tests` reports 15 matches with exactly one bare `FusionStage()` inside the guard (AC-3).
- `uv run pytest tests/rag/test_rag_repository.py tests/rag/test_rag_stages.py tests/rag/test_rag_pipeline_stage.py tests/rag/test_fusion_mode_diagnostics.py -q` green after the signature commit (Plan Tests regression sets).

## Completion criteria
- All nine sites carry `rrf_k`, `test_fusion_stage_requires_rrf_k` (new) passes, the two `rrf_k=20` sites are untouched, and the AC-3 site count holds (REQ-003, REQ-007; AC-3).

## Out of Scope
- `FusionStage`'s signature and the `_DEFAULT_RRF_K` deletion (seq 02); the diagnostics-file site (seq 09); the `rrf_merge` test calls (seq 10); the rerank, refiner, and MQE blocks of this file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Pass `rrf_k=` at the nine default-omitting fusion sites in the commit-2 commit (Plan Phase 3) | Completed | 2026-12-16 | 2026-12-16 | REQ-003, REQ-007; AC-3 executed in commit 0e57129b3; gates green at Plan Phase 6 |
| 2 | Add `test_fusion_stage_requires_rrf_k` (new) with `pytest.raises(TypeError)` (Plan Phase 3) | Completed | 2026-12-16 | 2026-12-16 | REQ-007; AC-3 executed in commit 0e57129b3; gates green at Plan Phase 6 |
| 3 | Run ruff, mypy, the stages suite, and the four-suite acceptance set (Plan Phases 3, 6) | Completed | 2026-12-16 | 2026-12-16 | AC-3 executed in commit 0e57129b3; gates green at Plan Phase 6 |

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
- **Requirement ID**: REQ-003, REQ-007
- **Source issue**: issues/20261214-204007_piprev007_single-source-rrf-k.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-094805_piprev007_single-source-rrf-k.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-233030
- **Related target files**: `tests/rag/test_rag_stages.py`
