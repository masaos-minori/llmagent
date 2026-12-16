## Goal

- Part 2 half B in `scripts/rag/pipeline.py`: pass `self._cfg` and `self._llm` directly to the `RagPipelineStageLifecycle(` construction, deleting the two casts, and delete the now-unused `cast` and `RagConfigImpl` imports while keeping `Callable` and `RagLLM` (REQ-008, REQ-009).

## Scope

**Release unit**: pinned seam and typed hand-off

## Assumptions

- Verified at HEAD 146f02001: `:24` is `from collections.abc import Callable`; `:25` is `from typing import cast`; `:38` is `from rag.llm_client import RagLLM`; `:39` is `from rag.models_config import RagConfigImpl`; the construction at `:157-161` reads `lifecycle = RagPipelineStageLifecycle(` / `cast(RagConfigImpl, self._cfg),` / `cast(Callable[..., object], self._llm),` / `self._http,` / `self._embed_url,`; `rg -c "cast\("` reports 2 (only `:158,:159`); `RagConfigImpl` appears only at `:39` and `:158`; `Callable` is used at `:92,:93,:184` and `RagLLM` at `:116` (`self._llm = RagLLM(`); file size 11993 B.
- `resolve_rag_config` already returns `RagConfigImpl` (`scripts/rag/config_resolution.py:187-192`), so `:158`'s cast re-asserts a fact the value already carries (Plan Design decision 2).
- `Gated`: `plans/done/20261215-070915_piprev001_augment-stage-output-unread.md` phases 2, 3 - its phase 3 deletes the `from rag.stages.augment import (_format_chunks as _augment_format_chunks,)` statement at `:44-46`; `Gated`: `plans/done/20261215-075115_piprev003_refiner-concern-split.md` phases 2, 4, 5, 6 - removes the refiner's `search_diagnostics` collaborator and renames the policy-layer function and its call sites here; and `Gated`: `plans/done/20261215-101408_piprev008_unread-cross-run-counters.md` phase 1 - deletes cross-run counter fields and their writes here; all three move the lines this document cites, so re-locate by the content anchors they preserve - the `RagPipelineStageLifecycle(` construction, the import block, and the `self._llm = RagLLM(` construction (Plan Assumptions, Risks).

## Design decisions

- Delete `from typing import cast` and `from rag.models_config import RagConfigImpl` rather than leave them: after the two cast deletions the file has no `cast(` call and no `RagConfigImpl` reference, so both imports would be ruff F401 findings (REQ-008, AC-4).
- Keep `from collections.abc import Callable` and `from rag.llm_client import RagLLM`: still used at `:92,:93,:184` and `:116` (REQ-008, re-verified at HEAD).

## Alternatives considered

- Keeping the casts defensively at the construction site: rejected - the seq 03 annotation and the field types already carry them, and keeping the casts keeps two imports alive only to justify them (Plan Implementation Target Files row).
- Also re-annotating `RagPipeline`'s own `llm` handling: rejected - `RagPipeline` already holds a `RagLLM` instance (`:116`); the hand-off becomes typed at all three layers with no further edit (Plan Architecture analysis).

## Implementation

### Target file
`scripts/rag/pipeline.py`

### Procedure

1. Re-locate by content (after the closed `piprev001`, `piprev003`, and `piprev008` Plans land): the `RagPipelineStageLifecycle(` construction and the four import lines in the import block (Plan Phase 1).
2. Pass `self._cfg` and `self._llm` directly at the construction - deleting both `cast(...)` expressions - and delete `from typing import cast` and `from rag.models_config import RagConfigImpl`, keeping `Callable` and `RagLLM` (Plan Phase 4, REQ-008).
3. Land steps 1-2 in the same commit as seq 03 (its half A) and seq 03's docstring rewrite, then run the Plan Phase 4 gate set (Plan Phase 4, REQ-009).

### Method

- Two cast deletions and two import deletions in one commit; the whole batch is ruff-provable: "All checks passed!" is the counter-proof that no unused import survived (AC-4).

### Details

- The closed `piprev001` Plan's deletion of the `_augment_format_chunks` import at `:44-46` leaves this file's only `rag.stages.*` import gone before this row lands; nothing in this row depends on that import (Plan Background).
- `radon cc` ranks stay unchanged: `derive_outcome` B (9) and `RagPipeline.augment` B (8) are untouched and the file shrinks (Plan Validation quality baseline).

## Compatibility considerations

- The Part 2 regression set covers this file's consumers: `tests/rag/test_rag_pipeline.py`, `tests/rag/test_rag_pipeline_stage.py`, `tests/agent/test_rag_get_cfg.py` all pass unchanged (146 collected across the six Part 2 files at HEAD; re-captured in Plan Phase 1).
- `PYTHONPATH=scripts uv run lint-imports` must stay "Contracts: 10 kept, 0 broken" after four imports disappear across the two files (Plan Architecture analysis; AC-6).

## Security considerations

- No new input handling; the change removes type-restating expressions only.

## Rollback considerations

- Reverting the Part 2 commit restores this file's two casts and two imports together with seq 03's annotation and docstring (REQ-009 atomicity).

## Validation plan

- `rg -c "cast\(" scripts/rag/pipeline.py` reports no match and `rg -n "RagConfigImpl" scripts/rag/pipeline.py` returns no match; `from collections.abc import Callable` and `from rag.llm_client import RagLLM` remain in the file (AC-4).
- `uv run ruff check .` reports "All checks passed!" against the combined commit (AC-4).
- `uv run mypy scripts` clean; `PYTHONPATH=scripts uv run lint-imports` at 10 kept; `uv run pytest tests/rag tests/agent/test_rag_get_cfg.py -q` at the step 1 baseline plus exactly one test (Plan Phase 4, AC-6).

## Completion criteria

- The construction passes `self._cfg` and `self._llm` directly, the file contains no `cast(` call and no `RagConfigImpl` reference, the `Callable` and `RagLLM` imports remain, and the combined-commit ruff, mypy, lint-imports, and pytest runs are green (REQ-008, REQ-009; AC-4, AC-6).

## Out of Scope

- The `scripts/rag/stage_lifecycle.py` half of the same commit (seq 03); `scripts/rag/llm_client.py` (Part 3 record-only, REQ-010); any behaviour change in the pipeline.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-locate the lifecycle construction and the four import lines by content (Plan Phase 1) | Completed | 2026-12-16 | 2026-12-16 | executed in piprev011 commits 6b7d13d6c fe5cdc25f 36dd5e692 7ec5c2eb6 |
| 2 | Pass `self._cfg` / `self._llm` directly and delete the two casts plus the two unused imports (Plan Phase 4) | Completed | 2026-12-16 | 2026-12-16 | executed in piprev011 commits 6b7d13d6c fe5cdc25f 36dd5e692 7ec5c2eb6 |
| 3 | Run mypy, ruff, lint-imports, and the `tests/rag` plus `test_rag_get_cfg` suites (Plan Phase 4) | Completed | 2026-12-16 | 2026-12-16 | executed in piprev011 commits 6b7d13d6c fe5cdc25f 36dd5e692 7ec5c2eb6 |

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
- **Requirement ID**: REQ-008, REQ-009
- **Source issue**: issues/done/20261214-204011_piprev011_false-lazy-import-claims.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-120829_piprev011_false-lazy-import-claims.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-022710
- **Related target files**: `scripts/rag/pipeline.py`

## Execution Result (2026-12-16)
- Verification at HEAD fe5cdc25f: the gated `piprev001` phase 3, `piprev003`, and `piprev008` phase 1 edits had landed and moved the cited lines - the `RagPipelineStageLifecycle(` construction with `cast(RagConfigImpl, self._cfg)` and `cast(Callable[..., object], self._llm)` sat at `:151-152`, `from typing import cast` at `:25`, `from rag.models_config import RagConfigImpl` at `:39`; `rg -c "cast\("` reported 2 as recorded, and `Callable` had moved to uses at `:87,:88,:173` (the plan cites `:92,:93,:184`).
- Executed in Commit 3 (36dd5e692, atomic with seq 03 per REQ-009): `self._cfg` and `self._llm` are passed directly at the construction, both `cast(...)` expressions deleted, and `from typing import cast` and `from rag.models_config import RagConfigImpl` deleted while `Callable` and `RagLLM` were kept - `rg -c "cast\(" scripts/rag/pipeline.py` no match and `rg -n "RagConfigImpl" scripts/rag/pipeline.py` no match after the commit (AC-4). `self._cfg` already carries `RagConfigImpl` from `resolve_rag_config()` and `self._llm` already carries `RagLLM` from the `RagLLM(` construction, so the hand-off is typed at all three layers with no further edit.
