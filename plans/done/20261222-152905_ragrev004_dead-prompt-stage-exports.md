## Goal
- Delete the dead `_REFINER_MAX_TOKENS` constant and its export, and drop the two unused re-exports from `rag.stage.__all__`, completing the dead-name sweep on the three surviving sites, with a guard test that stops them from returning.

## Priority
Low

## Scope
- **In-Scope**: `_REFINER_MAX_TOKENS` and its `__all__` entry in `scripts/rag/llm_prompts.py`; the `"SearchDiagnostics"` and `"StageStatus"` entries of `scripts/rag/stage.py` `__all__`; one guard test.
- **Out-of-Scope**: the `refiner_max_tokens` config key and its default (live); the definitions of `SearchDiagnostics` and `StageStatus` and the imports that `stage.py` itself uses; the export surfaces of `enums.py`, `exceptions.py`, `models_result.py`, and `models_data.py` (already swept); any other `__all__`.
- **Dependencies**: N/A: none. Same-file sequencing with the min-score plan and the pipeline-state plan, which also edit `scripts/rag/stage.py` (different lines), is judged under Assumptions by title.

## Background
Verified at current source (Step 2, 2026-12-22):
- `Explicit in code`: `_REFINER_MAX_TOKENS: int = 512` is declared at `scripts/rag/llm_prompts.py` `:83` and listed in `__all__` at `:317`; no other occurrence exists in `scripts`, `tests`, `tools`, `docs`, `config`, or `deploy` outside archived work items. The live value is the config key `refiner_max_tokens` read in `scripts/rag/augment.py` `:79` (checked in Step 2).
- `Explicit in code`: the sibling `_REFINER_TEMPERATURE` is live (`tests/rag/test_augment_refiner.py` `:19` imports it), so only the token constant is dead (checked in Step 2).
- `Explicit in code`: `scripts/rag/stage.py` `__all__` (`:20-27`) lists `SearchDiagnostics` and `StageStatus`, but no file imports either name from `rag.stage` and no `rag.stage.<name>` attribute use exists in `scripts`, `tests`, `tools`, or `docs` (checked in Step 2).
- `Explicit in code` (correction to the Issue): `scripts/rag/stage.py` uses both names itself (`StageStatus` at `:39` and `:69`, `SearchDiagnostics` at `:57-58` and `:85`), so the two import lines (`:17-18`) stay; only the `__all__` entries go. Because the names stay bound in the module, a `hasattr`-based guard cannot detect their return; the guard reads `__all__` (checked in Step 2).
- `Verified by test`: no test asserts `rag.stage.__all__` or `rag.llm_prompts.__all__`, so no existing test changes; `tests/rag/test_removed_rag_names.py` holds the established guard style for retired names (checked in Step 2).
- Coverage baseline at HEAD (targeted run, Step 5): `scripts/rag/llm_prompts.py` 92% (uncovered `:122`, `:127`, `:133`, `:198`, `:201-202`, `:204`, `:222`, `:247`; none in the deleted lines), `scripts/rag/stage.py` 100%.
- Path A: 3 target rows.

## Problem
The prompt module presents a tunable-looking refiner constant that nothing reads, and `rag.stage` advertises two public re-exports that nobody uses.

## Reason for Change
It completes the criterion of an already landed dead-name sweep on the three surviving sites, rather than opening new design work. Not time-sensitive.

## Implementation Intent
- Delete the constant and its `__all__` entry; remove the two entries from `stage.py.__all__` and keep the module's own imports and definitions.
- Pin the result with a small guard in the existing retired-names test module, reading `__all__` for the stage and `hasattr` for the constant, so a future change that reintroduces either fails a test.

## Requirements
- `REQ-001`: `_REFINER_MAX_TOKENS` no longer exists in `scripts/rag/llm_prompts.py` (declaration and `__all__` entry), and `refiner_max_tokens` is unchanged.
- `REQ-002`: `rag.stage.__all__` lists exactly `PipelineContext`, `PipelineRunResult`, `PipelineStage`, and `StageResult`, and `SearchDiagnostics` and `StageStatus` remain defined and importable from their own modules.
- `REQ-003`: a guard test pins REQ-001 and REQ-002.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/llm_prompts.py` | Modify: delete the `_REFINER_MAX_TOKENS` declaration and its `__all__` entry | the constant has no consumer; the live value is the config key | REQ-001; AC-1 | `scripts/rag/llm_prompts.py` `_REFINER_MAX_TOKENS` `:83` and `__all__` `:317`; no other occurrence by `rg` (checked in Step 2) | `tests/rag/test_removed_rag_names.py` | Verified |
| `scripts/rag/stage.py` | Modify: remove `"SearchDiagnostics"` and `"StageStatus"` from `__all__`, keeping the imports and definitions | no consumer imports them from `rag.stage` | REQ-002; AC-2 | `scripts/rag/stage.py` `__all__` `:20-27`, imports `:17-18`, own uses `:39` `:57-58` `:69` `:85`; no importer by `rg` (checked in Step 2) | `tests/rag/test_removed_rag_names.py` | Verified |
| `tests/rag/test_removed_rag_names.py` | Modify: add one guard test for the retired constant and one for the `__all__` contents, and extend the module docstring's removed-names list | stops the three names from returning | REQ-003; AC-3 | `tests/rag/test_removed_rag_names.py` module docstring and the `hasattr` guard style, `test_dead_pipeline_type_not_reintroduced` (checked in Step 2) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/rag/augment.py` | Shows the live refiner token limit comes from `refiner_max_tokens` config, so the constant is dead | REQ-001 |
| `tests/rag/test_augment_refiner.py` | Imports the live `_REFINER_TEMPERATURE`, so the sibling constant is kept | REQ-001 (Out-of-Scope boundary) |

## Acceptance Criteria
- AC-1 (REQ-001): `rg "_REFINER_MAX_TOKENS" scripts tests` returns nothing, and `refiner_max_tokens` still resolves its default of 512.
- AC-2 (REQ-002): `rag.stage.__all__` equals the four consumed names; `from rag.enums import StageStatus` and `from rag.models_result import SearchDiagnostics` still work.
- AC-3 (REQ-003): the guard tests pass, and each fails when its name is temporarily restored.

## Tests
- Guard tests in `tests/rag/test_removed_rag_names.py` (REQ-003): the constant is absent from `rag.llm_prompts`; `rag.stage.__all__` equals the four consumed names.
- Import-break check: `tests/rag/test_stage_observability.py` and `tests/rag/test_augment_refiner.py` (the modules importing from the touched files) stay green.
- diff-cover: only deletions in `scripts/`, so no changed line needs coverage.

## Documentation Impact
N/A: no document mentions the constant or the re-exports (checked by `rg` over `docs`, Step 2).

## Assumptions
- Overlap judgment (Step 8b): `scripts/rag/stage.py` is also a target of the min-score plan (adds a `PipelineContext` field) and the pipeline-state plan (may add a result type). This Plan edits only `__all__` lines, so it is compatible with both; it is planned first so those plans edit a settled `__all__`.
- Removing a name from `__all__` is not a behavior change for runtime code, because nothing star-imports `rag.stage` (`rg`, Step 2).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether an external consumer outside this repository imports `SearchDiagnostics` or `StageStatus` from `rag.stage` | Only the repository was searched | None needed: `rag` is an internal package; the names stay importable from their definition modules | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/llm_prompts.py` | Modify | Low: a constant with no reader | 3 | High (90% single author) | not applicable (rsynced) |
| `scripts/rag/stage.py` | Modify | Low: export list only, definitions kept | 4 | High (91% single author) | not applicable (rsynced) |
| `tests/rag/test_removed_rag_names.py` | Modify | Low | 9 | High (100% single author) | not applicable (rsynced) |

## Design
- Path A direct verification (3 rows): no new module, no public interface change beyond two unused re-exports, no schema change; `lint-imports` reports 10 contracts kept at HEAD.
- Consumer scan (`rg`, Step 2): no reader of `_REFINER_MAX_TOKENS`; no importer of `rag.stage.SearchDiagnostics` or `rag.stage.StageStatus`; no `__all__` assertion in `tests/` for either module.
- Predictable fallout: module sizes are far below the 32768 B gate and shrink; no `tools/` change; not a generated-reference domain; no pinned count depends on these lists.
- Guard design: the constant guard uses `hasattr` (the name is removed, not re-bound); the stage guard reads `__all__` because `hasattr(rag.stage, ...)` stays true for the imported names.

## Implementation steps
1. **Phase 1: Delete the dead names**
   - [ ] Remove `_REFINER_MAX_TOKENS` and its `__all__` entry (REQ-001; `scripts/rag/llm_prompts.py`).
   - [ ] Remove the two entries from `__all__` and keep the imports and definitions (REQ-002; `scripts/rag/stage.py`).
2. **Phase 2: Guard**
   - [ ] Add the two guard tests and extend the docstring (REQ-003; `tests/rag/test_removed_rag_names.py`).
3. **Phase 3: Deployment & Verification**
   - [ ] Hand-off to `skills/deploy/SKILL.md`: the change is committed and pushed first, and deploying is the user's decision (approval gate); then run the fast validation gates and the targeted suites (REQ-001; REQ-002; `scripts/rag/llm_prompts.py`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/rag/test_removed_rag_names.py` | Unit (contract) | `uv run pytest tests/rag/test_removed_rag_names.py tests/rag/test_stage_observability.py tests/rag/test_augment_refiner.py -q` | all pass |
| `scripts/rag/llm_prompts.py`, `scripts/rag/stage.py` | Static and import-graph | `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`; `PYTHONPATH=scripts uv run lint-imports`; `rg "_REFINER_MAX_TOKENS" scripts tests` | no finding; no match |
| changed files | Lint | `uv run ruff format --check` and `uv run ruff check` on the three files | no finding |
| whole diff | Gates | `uv run python tools/run_validation_gates.py` | no Fail |

## Risks
- **Risk**: a dynamic or external import of the removed `__all__` names breaks → **Mitigation**: `rg` over `scripts`, `tests`, `tools`, `docs` found none; the names stay importable from their definition modules.
- **Risk**: removing the stage entries but also the imports by mistake breaks `stage.py` → **Mitigation**: REQ-002 requires the imports to stay, and mypy plus the existing stage tests would fail immediately.
- **Risk**: the guard test pins an exact `__all__`, so a future legitimate export needs a test edit → **Mitigation**: intended friction; the guard's docstring says to update it with the new consumer.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete `_REFINER_MAX_TOKENS` and the two `rag.stage.__all__` entries | Completed | — | 20261222-162453 |  |
| 2 | Add the guard tests in `tests/rag/test_removed_rag_names.py` | Completed | — | 20261222-162453 |  |
| 3 | Deploy hand-off and verification gates | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261222-161312_1_scripts_rag_llm_prompts.py.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261222-161312_2_scripts_rag_stage.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261222-161312_3_tests_rag_test_removed_rag_names.py.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261221-041238_ragrev004_dead-prompt-stage-exports.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261222-152905
- **Evidence revision**: 1ce800106462dce4c7f1c05ee11d385612f37f9d
- **Related target files**: `scripts/rag/llm_prompts.py`, `scripts/rag/stage.py`, `tests/rag/test_removed_rag_names.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes; `_REFINER_MAX_TOKENS` has no reader (Step 2) | `scripts/rag/llm_prompts.py` | 1, 3 | AC-1 | `tests/rag/test_removed_rag_names.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes; re-exports unused, `stage.py` uses both names itself (Step 2) | `scripts/rag/stage.py` | 1 | AC-2 | `tests/rag/test_removed_rag_names.py` | Confirmed by repository evidence |
| REQ-003 | Testing Expectations (extended after verification: a guard pins both) | `tests/rag/test_removed_rag_names.py` | 2 | AC-3 | `tests/rag/test_removed_rag_names.py` | Derived from confirmed evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261222-161312 -->
