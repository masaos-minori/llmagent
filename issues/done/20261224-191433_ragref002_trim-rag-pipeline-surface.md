# RagPipeline keeps a text wrapper, a diagnostics snapshot, and injection options production never uses

## Priority
Low

## Summary
Reduce `RagPipeline` to what the RAG pipeline MCP service uses.

## Background
Found by a `python-code-review` pass requested on 2026-12-24 (refactoring policy: remove unneeded and backward-compatibility-only code, merge files of 2 KB or less, keep documentation in step). Claims were checked against HEAD `323f8ae1e` with `rg` over `scripts/`, `tests/`, `docs/`, and `tools/`.

## Problem
The only production constructor call is `RagPipeline(self._http, cfg)` in `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py`, which then calls only `augment_run()`. `augment()`, `get_diagnostics()`, the `last_*` snapshot fields, `scripts/rag/diagnostics.py`, the `module_cfg`, `on_status`, `on_clear`, and `augment_refiner` parameters, and the `ConfigLoader` and `module_cfg` sources of `resolve_rag_config()` serve only tests.

## Reason for Change
The owner asked for this refactoring pass; the code described above adds maintenance cost or misleads a reader.

## Implementation Intent
Remove the unused members and parameters; move tests that check live behavior to `augment_run()` and its result object.

## Target Files or Areas
- `scripts/rag/pipeline.py`
- `scripts/rag/diagnostics.py`
- `scripts/rag/stage_lifecycle.py`
- `scripts/rag/config_resolution.py`
- `scripts/rag/augment.py`
- `scripts/rag/pipeline_refiner.py`
- `docs/21_rag/`
- `docs/10_adr/adr_02_06_010_rag-fallback.md`

## Required Changes
- Remove `augment()`, `get_diagnostics()`, the snapshot fields, and `diagnostics.py`.
- Remove the unused constructor parameters and configuration sources, including the `on_status` chain through `AugmentRefiner` and `refine_reranked_chunks()` that only the removed parameter fed.
- Port or delete tests; update documents.

## Constraints
- `augment_run()` results and errors must not change.
- `resolve_capacity_values()` used by the ingester must not change.
- RAG configuration validation must still run.

## Acceptance Criteria
- The removed names appear in no file under `scripts/`.
- RAG and rag-pipeline server tests pass.
- `uv run ruff check scripts/`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, and `uv run lint-imports` pass.

## Testing Expectations
`tests/rag/`, `tests/mcp_servers/rag_pipeline/`, `tests/integration/`, `tests/agent/test_rag_get_cfg.py`.

## Documentation Impact
Update `rag_01`, `rag_03_01` to `rag_03_06`, and ADR-010 references to `augment()` and `get_diagnostics()`.

## Out of Scope
- Stage behavior and ranking.
- Ingestion.

## Dependencies
Shares `scripts/rag/pipeline.py` with issues/20261224-191432_ragref001_remove-rag-tool-summarization.md; apply after it.

## Unresolved Questions
N/A: none. Verified 2026-12-24: no ADR invariant or `config/` or `tools/*.toml` entry names `get_diagnostics()` or its counters as verification.

## AI Implementation Instruction
Re-verify every unused claim with a repository-wide search, including `patch()` strings, before removing anything. Make the smallest change.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-191433
- **Related target files**: `scripts/rag/pipeline.py`, `scripts/rag/diagnostics.py`, `scripts/rag/stage_lifecycle.py`, `scripts/rag/config_resolution.py`, `scripts/rag/augment.py`, `scripts/rag/pipeline_refiner.py`, `docs/21_rag/`, `docs/10_adr/adr_02_06_010_rag-fallback.md`
