# Remove test-only RAG pipeline state

## Priority
Low

## Summary
Delete the parts of the RAG pipeline that only tests use: the `db_config` route of `RagDatabaseConnection` and the `last_stage_results`, `last_fetch_result`, and `last_search_diagnostics` attributes of `RagPipelineStageLifecycle`.

## Background
The `ragref002` work (`issues/done/20261224-191433_ragref002_trim-rag-pipeline-surface.md`) trimmed the same snapshot fields from `RagPipeline`; the lifecycle object underneath kept its copies.

## Problem
`RagPipeline.augment_run()` is the only production constructor of `RagDatabaseConnection` and always passes the path and three connection values, never `db_config`. `RagPipeline.run()` creates a lifecycle object, returns its `PipelineRunResult`, and discards it, so nothing reads the three `last_*` attributes (`rg -n 'last_stage_results|last_fetch_result|last_search_diagnostics' scripts`); the same values are already in the result.

## Reason for Change
Both suggest a second configuration route and cross-call state that do not exist in the service.

## Implementation Intent
Make the four connection values the only constructor inputs and let the run result be the only output. Keep the connection wrapper itself.

## Target Files or Areas
- `scripts/rag/db_connection.py`
- `scripts/rag/stage_lifecycle.py`
- `tests/rag/test_db_connection.py`
- `tests/rag/test_stage_lifecycle.py`, `tests/rag/test_stage_observability.py`
- `docs/23_agent/agent_10_06_operations-and-observability-rag-diagnostics-and-memory.md`

## Required Changes
- Remove the `db_config` parameter, its branch, and the `DbConfig` import; adjust the constructor docstring.
- Keep the fail-fast `ValueError` for an empty `rag_db_path` and for missing connection values.
- Remove the three `last_*` attributes and keep `last_timings`, which feeds the result.
- Point the tests that read the removed attributes at `PipelineRunResult` fields; delete the typed-configuration pass-through test.

## Constraints
- `RuntimeError` wrapping of SQLite open errors and the `ValueError` cases are unchanged.
- `PipelineRunResult` content and log output are unchanged.

## Acceptance Criteria
- `rg -n 'db_config' scripts/rag/db_connection.py` and `rg -n 'last_stage_results|last_fetch_result|last_search_diagnostics' scripts/rag` return no hit.
- Every behavior the removed assertions covered is asserted on the run result.
- `uv run pytest tests/rag tests/mcp_servers/rag_pipeline`, ruff, mypy, and lint-imports pass.

## Testing Expectations
- Run the focused tests above.

## Documentation Impact
Required: `docs/23_agent/agent_10_06_operations-and-observability-rag-diagnostics-and-memory.md` says the refiner entry appears in `last_stage_results`; name the result's stage results instead.

## Out of Scope
- Stage order, stage statuses, and the MCP service.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Re-run the caller searches before deleting.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-170229
- **Related target files**: `scripts/rag/db_connection.py`, `scripts/rag/stage_lifecycle.py`, `tests/rag/test_db_connection.py`, `tests/rag/test_stage_lifecycle.py`, `tests/rag/test_stage_observability.py`, `docs/23_agent/agent_10_06_operations-and-observability-rag-diagnostics-and-memory.md`

## Verification (adversarial, 2026-12-25)
- Confirmed: `rag/pipeline.py` is the only production constructor of both classes and passes no `db_config`; no production code reads the three attributes.
- Fail-closed behavior stays: an empty path or missing connection values still raise `ValueError`, and no configuration fallback remains.
