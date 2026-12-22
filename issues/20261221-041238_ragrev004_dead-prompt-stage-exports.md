# Delete the dead refiner constant and stage re-exports

## Priority
Low

## Summary

`_REFINER_MAX_TOKENS` in `llm_prompts.py` has no consumers outside its own declaration and `__all__` entry (the live value is the config key `refiner_max_tokens`), and `stage.py.__all__` re-exports `SearchDiagnostics` and `StageStatus` that no file imports from `rag.stage`. This is residue of the piprev004 dead-name sweep outside its target files.

## Background

`rg` across `scripts` and `tests`: `_REFINER_MAX_TOKENS` appears only as its declaration (`scripts/rag/llm_prompts.py`) and its `__all__` entry; the value actually used comes from config `refiner_max_tokens` (default 512). Stage modules import only `PipelineContext`, `PipelineStage`, and `StageResult` from `rag.stage`; `SearchDiagnostics` and `StageStatus` are listed in `stage.py.__all__` but consumers import them from their definition sites. piprev004 (landed) swept the same class of dead names in `models_result.py`, `models_data.py`, `enums.py`, `exceptions.py`, and rmcompat002 (landed) removed the analogous `SearchDiagnostics` re-export in `models_result.py`; these three survive outside those target files.

Adversarial verification (2026-12-22, against current source):

- `Explicit in code` (confirmed): `_REFINER_MAX_TOKENS` appears only at `scripts/rag/llm_prompts.py` (declaration and `__all__` entry); no occurrence in `scripts`, `tests`, `tools`, `docs`, `config`, or `deploy` outside archived work items. Its sibling `_REFINER_TEMPERATURE` is live (`tests/rag/test_augment_refiner.py` imports it), so only the token constant is dead.
- `Explicit in code` (confirmed): no `from rag.stage import SearchDiagnostics`/`StageStatus` and no `rag.stage.<name>` attribute use exists in `scripts`, `tests`, `tools`, or `docs`.
- `Explicit in code` (correction, new): `scripts/rag/stage.py` itself uses both names (`StageStatus` in `StageResult` and `PipelineStage.get_status`, `SearchDiagnostics` in `PipelineContext` and `PipelineRunResult`), so the two `import` lines must stay; only the `__all__` entries go. Deleting the imports would break the module. Because the names are still bound in the module, `hasattr(rag.stage, "StageStatus")` stays true; a guard test must read `__all__`, not `hasattr`.
- `Verified by test` (new): no test asserts `rag.stage.__all__` or `rag.llm_prompts.__all__`, so no existing test changes. The existing guard style is `tests/rag/test_removed_rag_names.py` (`hasattr`-based); it cannot pin these three names.

## Problem

The modules present a tunable-looking refiner constant that nothing reads and two public re-export paths nobody uses.

## Reason for Change

Complete a landed dead-name sweep criterion on the surviving sites rather than open new design work.

## Implementation Intent

Delete `_REFINER_MAX_TOKENS` and its `__all__` entry; drop `"SearchDiagnostics"` and `"StageStatus"` from `stage.py.__all__` (they remain importable from their definition modules).

## Target Files or Areas

- `scripts/rag/llm_prompts.py`
- `scripts/rag/stage.py`
- `tests/rag/test_removed_rag_names.py` (one added guard for the three names, `__all__`-based)

## Required Changes

- `rg "_REFINER_MAX_TOKENS" scripts tests` returns nothing.
- `stage.py.__all__` lists only names consumers import from it.

## Constraints

- The `refiner_max_tokens` config key and its default stay.
- `SearchDiagnostics`/`StageStatus` definitions stay in their modules.

## Acceptance Criteria

- No dead `__all__` entry remains in the two modules.

## Testing Expectations

mypy, ruff, and the import-graph re-scan (the import graph feeds ADR-019 scans), plus a targeted run of `tests/rag/test_removed_rag_names.py`, `tests/rag/test_stage_observability.py`, and `tests/rag/test_augment_refiner.py` as an import-break check (the three modules that import from the touched files). One small contract test pins that `rag.stage.__all__` lists only names consumers import from it, and that `rag.llm_prompts` no longer defines `_REFINER_MAX_TOKENS`.

## Documentation Impact

None expected.

## Out of Scope

Other vocabulary modules' export surfaces (`enums.py`, `exceptions.py` — already swept by piprev004).

## Dependencies

- `plans/done/20261215-082930_piprev004_drop-unused-rag-vocabulary.md` and `plans/done/20261112-120425_rmcompat002_rag-diagnostics-model.md` (landed) — the sweep whose leftovers this completes.

## Unresolved Questions

- None.

## AI Implementation Instruction

Three-name deletion across two modules; verify no test imports break before landing.

## Traceability

- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-041238
- **Related target files**: `scripts/rag/llm_prompts.py`, `scripts/rag/stage.py`
