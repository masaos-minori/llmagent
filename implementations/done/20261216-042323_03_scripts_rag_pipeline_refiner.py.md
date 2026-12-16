## Goal

- State `Imported by rag/augment.py` in the module docstring instead of `Imported by rag/pipeline.py during orchestrator construction`, keeping exactly one em dash in the module docstring (REQ-006, REQ-008).

## Scope

**Release unit**: code surface states the real pipeline

## Assumptions

- Verified at HEAD 146f02001: `:2` holds the module docstring's only em dash (`scripts/rag/pipeline_refiner.py — Context refiner for RAG pipeline.`); `:6` reads `Imported by rag/pipeline.py during orchestrator construction.`; `scripts/rag/pipeline.py` never imports this module - its only refiner import is `from rag.augment import AugmentRefiner` at `:32` - and the importers are `scripts/rag/augment.py:24` plus `tests/rag/test_pipeline_refiner_fallback.py:12` and `tests/rag/test_pipeline_refiner_fallback_counters.py:18`.
- `Gated`: `plans/done/20261215-075115_piprev003_refiner-concern-split.md` phase 2 - that Plan re-points the refiner call in `scripts/rag/pipeline.py` and drops a construction argument, which is what makes this module's importer list final for this Plan's wording
- This module has no row in `tools/check_docstrings_baseline.txt` because `check_docstring` returns `[]` for it; the rewritten line must keep exactly one em dash so the edit cannot create a new violation (`tools/check_docstrings.py:95-115`, Plan probe).

## Design decisions

- Replace the sentence in place instead of deleting it: the docs side already names this module as the refiner module (`docs/21_rag/rag_03_05_query_pipeline-augment-stages.md:48,74`), so the correct fix states the true importer rather than dropping the attribution (Plan row evidence, AC-5).

## Alternatives considered

- Naming the test files as importers in the docstring: rejected - the production importer is `rag/augment.py`, which already states the pairing in its own docstring (`:8-10`), and a docstring convention in this repository names production importers (Plan row evidence).
- Rewriting the whole module docstring: rejected - `:2` and `:4-5` are accurate, the em-dash rule caps how much can change, and AC-7 asserts the diff is one line (Plan row responsibility).

## Implementation

### Target file
`scripts/rag/pipeline_refiner.py`

### Procedure

1. Read this file after `piprev003` landed and re-locate the docstring line by its content anchor `Imported by rag/pipeline.py during orchestrator construction.` (Plan Phase 1).
2. Replace the line with `Imported by rag/augment.py.` - no em dash added (Plan Phase 2, REQ-006, AC-5).
3. Run the validation commands below in the commit that edits this file (Plan Phase 2 gates).

### Method

- One module docstring line; every import, statement, and signature stays byte-identical.

### Details

- The stale sentence claims a module that does not import this one imports it: `scripts/rag/pipeline.py:32` imports `AugmentRefiner` from `rag.augment`, not from `rag.pipeline_refiner` (Plan row evidence).
- `scripts/rag/augment.py:8-10` already states the correct pairing and is the wording model this line must agree with (Plan Reference Files).

## Compatibility considerations

- `tests/rag/test_pipeline_refiner_fallback.py` and `tests/rag/test_pipeline_refiner_fallback_counters.py` import this module and must pass unchanged (Plan row evidence).

## Security considerations

- No behavior changes (Plan REQ-008).

## Rollback considerations

- The one-line edit is inside the single code commit of the unit `code surface states the real pipeline`; reverting restores the original sentence exactly as step 1 captured it (Plan Release unit 1 reason).

## Validation plan

- `rg -n "Imported by rag/pipeline.py" scripts/rag/pipeline_refiner.py` returns no match and `rg -n "Imported by rag/augment.py" scripts/rag/pipeline_refiner.py` returns one match (AC-5).
- The module docstring contains exactly one em dash, and `uv run python tools/check_docstrings.py` output text is identical to the step 1 capture and does not list `rag/pipeline_refiner.py` (AC-5, Plan Validation plan).

## Completion criteria

- `scripts/rag/pipeline_refiner.py` names its true importer, the docstring gate output is unchanged, and the refiner fallback tests pass unchanged (REQ-006, REQ-008; AC-5).

## Out of Scope

- the refiner call re-pointing and constructor arguments (`piprev003`'s), `scripts/rag/augment.py`'s docstring (already correct), and any other module docstring wording.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-locate the docstring line by content anchor after `piprev003` landed | Completed | 2026-12-16 | 2026-12-16 | re-located by content anchors after all gating Plans landed (drift recorded: pipeline.py class-docstring chain now :74, run() :146, empty-return :179-180, rg -c rag/augment.py = 0 (import dotted; plan cited 1 at HEAD), stage_lifecycle run() docstring :111 and REPLAgent comment :136, StageResult class at :30, docs bullet at :35) |
| 2 | Apply the one-line docstring replacement | Completed | 2026-12-16 | 2026-12-16 | line :6 replaced with 'Imported by rag/augment.py.' in commit 4fd6989e2; no em dash added, module docstring keeps its single em dash at :2 |
| 3 | Run the importer greps and the docstring checker in the editing commit | Completed | 2026-12-16 | 2026-12-16 | 'Imported by rag/pipeline.py' 0 matches, 'Imported by rag/augment.py' 1 match; check_docstrings output identical 'OK - no new violations (252 grandfathered in the baseline).', no new row for rag/pipeline_refiner.py; both fallback tests unchanged |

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
- **Requirement ID**: REQ-006, REQ-008
- **Source issue**: issues/20261214-204014_piprev014_stale-docstring-claims.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-160317_piprev014_stale-docstring-claims.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-042323
- **Related target files**: `scripts/rag/pipeline_refiner.py`
## Execution Result (2026-12-16)
- Adversarial verification at HEAD 3b2d4ee8f: the anchor line sits at `:6` with no drift; importers re-measured - `scripts/rag/augment.py:23` plus `tests/rag/test_pipeline_refiner_fallback.py` and `tests/rag/test_pipeline_refiner_fallback_counters.py` are the only importers, and `scripts/rag/pipeline.py` never imports this module (its refiner import is `from rag.augment import AugmentRefiner`).
- Executed in commit 4fd6989e2: the line replaced in place with `Imported by rag/augment.py.` - no em dash added, the module docstring keeps its single em dash at `:2`, and every other line is byte-identical.
- Gates in the editing commit: `Imported by rag/pipeline.py` 0 matches and `Imported by rag/augment.py` 1 match; `check_docstrings.py` output byte-identical (`OK - no new violations (252 grandfathered in the baseline).`) and does not list `rag/pipeline_refiner.py`; both fallback tests passed unchanged inside the 156-test impact set.
