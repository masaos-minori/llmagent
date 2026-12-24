# Remove the unused ETagManager.resolve_incoming method

## Priority
Low

## Summary
`ETagManager.resolve_incoming()` has no production caller. Remove it with its dedicated tests and the documentation that describes it.

## Background
The commit path stopped calling it because the call ran after the stored row was deleted and had no effect. The removal was left for later.

## Problem
`Explicit in code`: `rg -n "resolve_incoming" scripts` shows only the definition and docstrings in `scripts/rag/ingestion/etag_manager.py`. Two test modules and `rag_02_06` still cover it, and `rag_02_06` describes it as keeping stored validators, which the commit path never does.

## Reason for Change
Tested and documented code that production never runs suggests a freshness rule that does not exist.

## Implementation Intent
Delete the method and keep the staleness guard used by the commit path and the pre-check.

## Target Files or Areas
- `scripts/rag/ingestion/etag_manager.py`
- `tests/rag/ingestion/test_ingester_etag_guard.py`
- `tests/rag/ingestion/test_ingestion_freshness.py`
- `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md`

## Required Changes
- Remove the method and update the docstrings that mention it.
- Remove or retarget its tests, keeping coverage of the stale-input guard and of invalid timestamps.
- Remove its description from `rag_02_06`.

## Constraints
`is_stale_incoming()` and the persisted freshness values must not change.

## Acceptance Criteria
- `rg -n "resolve_incoming" scripts tests docs` returns no match.
- `uv run pytest tests/rag/ingestion` passes.
- `uv run mypy --no-namespace-packages` and `uv run python tools/run_validation_gates.py` pass.

## Testing Expectations
Unit tests for the ingestion package, type check, and lint.

## Documentation Impact
Required: the freshness section of `rag_02_06`.

## Out of Scope
Changing the freshness decision or the single-read design.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Confirm there is still no production caller before deleting. Preserve guard test coverage.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-154127
- **Related target files**: `scripts/rag/ingestion/etag_manager.py`, `tests/rag/ingestion/test_ingester_etag_guard.py`, `tests/rag/ingestion/test_ingestion_freshness.py`, `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md`
