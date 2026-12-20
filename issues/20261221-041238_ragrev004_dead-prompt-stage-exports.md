# Delete the dead refiner constant and stage re-exports

## Priority
Low

## Summary

`_REFINER_MAX_TOKENS` in `llm_prompts.py` has no consumers outside its own declaration and `__all__` entry (the live value is the config key `refiner_max_tokens`), and `stage.py.__all__` re-exports `SearchDiagnostics` and `StageStatus` that no file imports from `rag.stage`. This is residue of the piprev004 dead-name sweep outside its target files.

## Background

`rg` across `scripts` and `tests`: `_REFINER_MAX_TOKENS` appears only as its declaration (`scripts/rag/llm_prompts.py`) and its `__all__` entry; the value actually used comes from config `refiner_max_tokens` (default 512). Stage modules import only `PipelineContext`, `PipelineStage`, and `StageResult` from `rag.stage`; `SearchDiagnostics` and `StageStatus` are listed in `stage.py.__all__` but consumers import them from their definition sites. piprev004 (landed) swept the same class of dead names in `models_result.py`, `models_data.py`, `enums.py`, `exceptions.py`, and rmcompat002 (landed) removed the analogous `SearchDiagnostics` re-export in `models_result.py`; these three survive outside those target files.

## Problem

The modules present a tunable-looking refiner constant that nothing reads and two public re-export paths nobody uses.

## Reason for Change

Complete a landed dead-name sweep criterion on the surviving sites rather than open new design work.

## Implementation Intent

Delete `_REFINER_MAX_TOKENS` and its `__all__` entry; drop `"SearchDiagnostics"` and `"StageStatus"` from `stage.py.__all__` (they remain importable from their definition modules).

## Target Files or Areas

- `scripts/rag/llm_prompts.py`
- `scripts/rag/stage.py`

## Required Changes

- `rg "_REFINER_MAX_TOKENS" scripts tests` returns nothing.
- `stage.py.__all__` lists only names consumers import from it.

## Constraints

- The `refiner_max_tokens` config key and its default stay.
- `SearchDiagnostics`/`StageStatus` definitions stay in their modules.

## Acceptance Criteria

- No dead `__all__` entry remains in the two modules.

## Testing Expectations

None beyond mypy and import-graph re-scan (import graph feeds ADR-019 scans). No pytest run needed.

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
