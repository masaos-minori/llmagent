# Remove embedding residue from SimpleNamespace rag fixtures and one stale docstring

## Priority
Low

## Summary
Delete the `embed_retry=3` / `embed_workers=4` kwargs from the nine remaining `SimpleNamespace`-shaped fixture pairs in eight `tests/rag` modules, and fix the stale `tests/rag/test_config_resolution.py` `_adapter_cfg` docstring that cites `build_rag_cfg_adapter`, a builder that exists nowhere in `scripts/`.

## Background
Filed as the third follow-up named in `REQ-016` of `plans/done/20261215-110742_piprev009_sqlite-default-conflict.md`. piprev009 removed the two keys from all three config declarations, the resolver maps, and every `RagConfigImpl(` fixture construction, but its recorded policy left `SimpleNamespace`-shaped fixture pairs as residue. The Plan's inventory said "eight pairs in seven modules"; the measured state at HEAD ecf433273 is nine pairs in eight modules (the added pair is `tests/rag/test_removed_pipeline_counters.py`, which `piprev008` created after the Plan's baseline). `piprev014` (`plans/done/20261215-160317_piprev014_stale-docstring-claims.md`) names neither this docstring nor these pairs (Explicit in code: no `adapter` or `209` mention in that Plan), so this issue is not covered by it.

## Problem
A fixture that carries `embed_retry` while no config declaration and no `scripts/` attribute reader uses it (Verified by test: `tests/rag/test_removed_rag_config_fields.py` pins the declarations) hides the vocabulary boundary piprev009 established: a test asserting `cfg.embed_retry` on a pipeline fixture would pass even though no production path can ever supply it. The docstring at `tests/rag/test_config_resolution.py:267` claims the shape is "as build_rag_cfg_adapter produces"; `rg build_rag_cfg_adapter scripts tests docs` matches only the docstring itself, so the cited builder does not exist (Explicit in code).

## Reason for Change
The residue is inert today but misleading for the next reader of the rag fixtures, and the piprev009 guard module would not catch a fixture reintroducing the keys because `SimpleNamespace` is untyped. Cleaning it now closes the residue the Plan explicitly deferred.

## Implementation Intent
Delete the two kwargs from each pair; they are inert because nothing reads them. For the docstring, describe the shape the tests actually pass (`resolve_rag_config` and `RagPipeline` accept a service-shaped config without `rag_db_path`, completed by `module_cfg` layering) and name the real production path the fixture models instead of the nonexistent builder; confirm the real path by reading the two test cases that call `_adapter_cfg`.

## Target Files or Areas
- `tests/rag/test_fusion_mode_diagnostics.py` (`:42-43`)
- `tests/rag/test_pipeline_outcomes.py` (`:49-50`)
- `tests/rag/test_pipeline_refiner_fallback_counters.py` (`:53-54`)
- `tests/rag/test_rag_pipeline_no_cache_freshness.py` (`:66-67`)
- `tests/rag/test_rag_pipeline.py` (`:333-334`, `:443-444`)
- `tests/rag/test_rag_quality_regression.py` (`:51-52`)
- `tests/rag/test_removed_pipeline_counters.py` (`:49-50`)
- `tests/rag/test_stage_observability.py` (`:36-37`)
- `tests/rag/test_config_resolution.py` (`_adapter_cfg` docstring, `:267`)

## Required Changes
- Delete the `embed_retry=3,` / `embed_workers=4,` kwarg pair from each of the nine fixture sites above (all are `SimpleNamespace(**...)` fixture builders).
- Rewrite the `_adapter_cfg` docstring to name the real path its shape models; confirm the path before writing it.
- No other test change: collected case counts stay identical.

## Constraints
- `scripts/` and `tools/` stay byte-identical.
- Ingestion-path fixtures keep the keys: `tests/rag/ingestion/*` and `tests/integration/test_ingestion_e2e.py` raw dicts feed `RagIngester`, which reads `cfg["embed_retry"]` (`scripts/rag/ingestion/ingester.py:169-173`), and `tests/shared/test_config_validator.py` pins the validator's ingestion-key entries.
- `tests/rag/test_removed_rag_config_fields.py` (the guard) stays untouched: it names the keys as strings by design.

## Acceptance Criteria
1. `rg -n "embed_retry|embed_workers" tests/rag tests/agent tests/mcp_servers` reports only the ingestion-dict sites (`tests/rag/ingestion/*`) and the guard module's key names.
2. `tests/rag` collects and passes with zero case-count delta against the pre-change run.
3. The `_adapter_cfg` docstring names only symbols that exist under `scripts/` (verified with `rg`).

## Testing Expectations
Pure deletion plus a docstring rewrite: run `uv run pytest tests/rag -q` and `uv run ruff check tests/rag`; no new tests. Characterization guard: the piprev009 guard module and the surviving `RagConfigImpl` fixtures already pin the declarations.

## Documentation Impact
None.

## Out of Scope
- Ingestion raw-dict fixtures and the validator key fixtures (real production keys).
- Any production source change.
- `piprev014`'s own stale-docstring targets.

## Dependencies
- Source plan: `plans/done/20261215-110742_piprev009_sqlite-default-conflict.md` (done; filed from its REQ-016).
- Sequencing: re-confirm `piprev014` has not since claimed these docstrings before implementing.

## Unresolved Questions
- Which production path the `_adapter_cfg` shape models must be confirmed by reading the two `_adapter_cfg` callers before the docstring rewrite; the candidates are the `resolve_rag_config(module_cfg=...)` and `RagPipeline(..., module_cfg=...)` layering paths (Strongly implied by code).

## AI Implementation Instruction
Delete only the recorded nine kwarg pairs; touch no ingestion fixture and no production file. Rewrite the docstring only after confirming the real shape source with `rg`, then run `uv run pytest tests/rag -q` and `uv run ruff check tests/rag`.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/done/20261215-110742_piprev009_sqlite-default-conflict.md` (REQ-016)
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261216-192753
- **Related target files**: `tests/rag/test_fusion_mode_diagnostics.py`, `tests/rag/test_pipeline_outcomes.py`, `tests/rag/test_pipeline_refiner_fallback_counters.py`, `tests/rag/test_rag_pipeline_no_cache_freshness.py`, `tests/rag/test_rag_pipeline.py`, `tests/rag/test_rag_quality_regression.py`, `tests/rag/test_removed_pipeline_counters.py`, `tests/rag/test_stage_observability.py`, `tests/rag/test_config_resolution.py`
