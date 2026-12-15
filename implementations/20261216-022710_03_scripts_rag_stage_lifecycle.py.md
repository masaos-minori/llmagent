## Goal

- Part 2 half A in `scripts/rag/stage_lifecycle.py`: annotate `llm: RagLLM`, rewrite the class docstring to state the accepted types, pass `self._cfg` and `self._llm` directly at the `MqeStage(`, `SearchStage(`, and `RerankStage(` construction lines, and delete the now-unused `Callable` and `cast` imports (REQ-006, REQ-007, REQ-009).

## Scope

**Release unit**: pinned seam and typed hand-off

## Assumptions

- Verified at HEAD 146f02001: `:9` is `from collections.abc import Callable`; `:10` is `from typing import cast`; `:16` is `from rag.llm_client import RagLLM`; `:17` is `from rag.models_config import RagConfigImpl`; the class docstring at `:34-35` reads "Accepts RagConfigImpl (not RagConfig) since resolve_rag_config() returns the concrete type."; `:40` is `cfg: RagConfigImpl,`; `:41` is `llm: Callable[..., object],`; the stage list at `:119-127` constructs `MqeStage(cast(RagConfigImpl, self._cfg), cast(RagLLM, self._llm))` at `:120`, `SearchStage(cast(RagConfigImpl, self._cfg), self._http, self._embed_url or "")` at `:121-123`, `FusionStage(use_rrf=..., rrf_k=...)` at `:124`, and `RerankStage(cast(RagConfigImpl, self._cfg), cast(RagLLM, self._llm))` at `:125`; `rg -c "cast\("` reports 5 in this file; file size 6289 B.
- `RagLLM` has no `__call__` (`rg -n "__call__" scripts/rag/llm_client.py` re-confirmed empty at HEAD), so the current `Callable[..., object]` widening is unsound in both directions and `llm: RagLLM` is the sound replacement (Plan Design decision 2).
- The consumer scan holds: `rg -n "RagPipelineStageLifecycle\(" scripts` matches only `scripts/rag/pipeline.py:157`; the test fixtures pass `MagicMock` as `llm` (`tests/rag/test_stage_lifecycle.py:61-63,75-80`, `tests/rag/test_rag_pipeline_stage.py:98-100`), which satisfies any annotation at runtime (verified at HEAD); `tests/rag` is outside mypy's scope (`pyproject.toml:127`).
- `Gated`: `plans/done/20261215-070915_piprev001_augment-stage-output-unread.md` phase 2 - that Plan edits the `PipelineRunResult` construction in this file; and `Gated`: `plans/done/20261215-101408_piprev008_unread-cross-run-counters.md` phase 2 - that Plan deletes the cross-run counter fields and their writes from this file, including the `# Save search diagnostics and accumulate cumulative counters` comment verified at `:150`; both move the line numbers this document cites, so re-locate by the content anchors the Plans preserve - the `llm:` parameter line, the class docstring's `Accepts RagConfigImpl` sentence, and the `MqeStage(`/`SearchStage(`/`RerankStage(` construction lines (Plan Assumptions, Risks).

## Design decisions

- Type the middle instead of widening the ends: the stage constructors are the constraint (`scripts/rag/stages/mqe.py:32` and `scripts/rag/stages/rerank.py:48` both declare `llm: RagLLM` and call its methods), so accepting an arbitrary callable would accept values that cannot satisfy those calls (Plan Design decision 2).
- Rewrite the class docstring in the same commit: its current justification - explaining why `cfg` is concrete while `llm` is a generic callable - no longer describes the signature after the annotation (Plan Design decision 2, REQ-009).

## Alternatives considered

- Relaxing the stage constructors to `Callable[..., object]`: rejected - unsound in both directions, disproved by `RagLLM` having no `__call__` and by the two stages' method calls (Plan Design decision 2).
- Splitting the annotation commit from an import-cleanup commit: rejected - either mypy fails or ruff reports four F401 findings in the intermediate state; REQ-009 names one commit (Plan Risks).

## Implementation

### Target file
`scripts/rag/stage_lifecycle.py`

### Procedure

1. Re-locate by content (after the closed `piprev001` and `piprev008` Plans land): the `llm:` parameter line in `__init__`, the class docstring's `Accepts RagConfigImpl` sentence, and the `MqeStage(`, `SearchStage(`, and `RerankStage(` construction lines (Plan Phase 1).
2. Annotate `llm: RagLLM`, rewrite the class docstring to state the accepted types (concrete `RagConfigImpl` for `cfg`, `RagLLM` for `llm`), and pass `self._cfg` and `self._llm` directly at the three construction lines - deleting all five `cast(...)` expressions (Plan Phase 4, REQ-006, REQ-007).
3. Delete `from collections.abc import Callable` and `from typing import cast`; keep `from rag.llm_client import RagLLM` (the annotation now uses it) and `from rag.models_config import RagConfigImpl` (the `cfg` parameter still uses it) (Plan Phase 4, REQ-006).
4. Land steps 2-3 in the same commit as seq 04 (its half B), then run `uv run mypy scripts`, `uv run ruff check .`, `PYTHONPATH=scripts uv run lint-imports`, and `uv run pytest tests/rag tests/agent/test_rag_get_cfg.py -q` (Plan Phase 4, REQ-009).

### Method

- One annotation, five cast-expression deletions, two import deletions, and one docstring rewrite; the annotation makes the five casts redundant, and their removal makes the two imports unused - a closure only ruff can prove (AC-4: keeping the imports would produce exactly the four F401 findings the Issue records, shared with seq 04).

### Details

- `FusionStage(` at the list is untouched: it takes no `cfg`/`llm` arguments; its `rrf_k=` requirement is the closed `piprev007` Plan's change (Plan Assumptions step 8b).
- `AugmentStage()` in the same list takes no arguments and is untouched.
- `radon cc` ranks stay unchanged: `RagPipelineStageLifecycle.run` is rank B (9) at HEAD and no body logic changes here (Plan Validation quality baseline).

## Compatibility considerations

- The five stage classes are constructed only inside this file, and the only production construction of this class is `scripts/rag/pipeline.py` (consumer scan re-verified at HEAD), so the annotation has exactly one caller and two test-fixture consumers (Affected areas: Medium blast radius, bounded).
- `tests/rag/test_stage_lifecycle.py:439,486` construct with a real `RagLLM` and keep passing; the `MagicMock` fixtures keep passing because annotations are not enforced at runtime (Plan Tests).

## Security considerations

- No new input handling; the change is type vocabulary only.

## Rollback considerations

- Reverting the Part 2 commit restores the widening annotation, the five casts, the two imports, and the old docstring together; the commit is atomic per REQ-009, so no half-state exists to reason about.

## Validation plan

- `rg -c "cast\(" scripts/rag/stage_lifecycle.py` reports no match; `scripts/rag/stage_lifecycle.py` still imports `RagLLM` and `RagConfigImpl`; the class docstring names the accepted LLM type (AC-4).
- `uv run mypy scripts` is clean at 513 source files and `uv run ruff check .` reports "All checks passed!" against the combined commit (AC-4, Plan Phase 4).
- `uv run pytest tests/rag/test_stage_lifecycle.py tests/rag/test_rag_pipeline_stage.py tests/rag/test_rag_pipeline.py tests/rag/test_stage_observability.py tests/rag/test_pipeline_outcomes.py tests/agent/test_rag_get_cfg.py -q` passes with assertions unchanged (146 collected across the six files at HEAD; re-captured in Plan Phase 1) (Validation plan).

## Completion criteria

- `llm` is annotated `RagLLM`, the docstring states the accepted types, the file contains no `cast(` call, the two unused imports are deleted with the two used imports kept, mypy and ruff are green, and the Part 2 regression set passes unchanged (REQ-006, REQ-007, REQ-009; AC-4).

## Out of Scope

- The `scripts/rag/pipeline.py` half of the same commit (seq 04); the `RagConfig | dict[str, object]` union in `scripts/rag/llm_client.py` (Part 3, `UNK-03`); the `FusionStage` `rrf_k` argument (closed `piprev007`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-locate the `llm:` line, docstring, and three construction lines by content (Plan Phase 1) | Pending | — | — | Gated: plans/done/20261215-070915_piprev001_augment-stage-output-unread.md phase 2 - edits the `PipelineRunResult` construction in this file; Gated: plans/done/20261215-101408_piprev008_unread-cross-run-counters.md phase 2 - deletes cross-run counter fields and writes from this file |
| 2 | Annotate `llm: RagLLM`, rewrite the docstring, and pass `self._cfg` / `self._llm` directly at the three construction lines (Plan Phase 4) | Pending | — | — | REQ-006, REQ-007, AC-4; Gated: plans/done/20261215-070915_piprev001_augment-stage-output-unread.md phase 2 - edits the `PipelineRunResult` construction in this file; Gated: plans/done/20261215-101408_piprev008_unread-cross-run-counters.md phase 2 - deletes cross-run counter fields and writes from this file |
| 3 | Delete the `Callable` and `cast` imports, keeping the `RagLLM` and `RagConfigImpl` imports (Plan Phase 4) | Pending | — | — | REQ-006, REQ-009, AC-4; land with seq 04 in one commit |
| 4 | Run mypy, ruff, lint-imports, and the `tests/rag` plus `test_rag_get_cfg` suites (Plan Phase 4) | Pending | — | — | AC-4, AC-6 |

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
- **Requirement ID**: REQ-006, REQ-007, REQ-009
- **Source issue**: issues/done/20261214-204011_piprev011_false-lazy-import-claims.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-120829_piprev011_false-lazy-import-claims.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-022710
- **Related target files**: `scripts/rag/stage_lifecycle.py`
