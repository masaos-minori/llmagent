# Share one freshness timestamp comparison

## Priority
Medium

## Summary
Give the RAG ingestion freshness guard one parse-and-compare implementation instead of two copies in `etag_manager.py` and `document_manager.py`.

## Background
`DocumentManager._stale_candidate()` decides before embedding and `ETagManager.is_stale_incoming()` decides at commit. The first docstring says it mirrors the second without a second read.

## Problem
The incoming-timestamp parse, the stored-timestamp parse, the UTC defaulting, both error types and messages, and the strict `<` comparison are written twice (reported by `pylint --enable=duplicate-code` on `scripts/rag`). `ETagManager._is_stale_update()` also returns the stored string, but its only caller tests it for `None`.

## Reason for Change
The two guards must give the same verdict; a change to one copy would let the pre-check and the commit disagree.

## Implementation Intent
Move the parsing and comparison into module-level functions in `etag_manager.py`, which already owns the error types, and have both callers use them. Each caller keeps its own guard order (which inputs raise, when the stored row is read).

## Target Files or Areas
- `scripts/rag/ingestion/etag_manager.py`
- `scripts/rag/ingestion/document_manager.py`
- `tests/rag/ingestion/` freshness tests
- `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md`
- `docs/21_rag/rag_05_04-error-handling-reference.md`

## Required Changes
- Add one function that parses a timestamp with the UTC default and raises the given freshness error.
- Add one function that returns whether an incoming datetime is older than a stored `fetched_at` string (`False` when the stored value is empty), returning `bool`.
- Use both from `is_stale_incoming()` and `_stale_candidate()`; remove the duplicated blocks.

## Constraints
- Exception types, messages, and `__cause__` chaining are unchanged.
- `_stale_candidate()` keeps returning `False` for `None` and raising `ValueError` for an empty string; `is_stale_incoming()` keeps returning `False` without any read when both validators are `None`.
- No additional database read.

## Acceptance Criteria
- The timestamp `fromisoformat` handling appears once in `scripts/rag/ingestion`.
- `tests/rag/ingestion/test_ingester_etag_guard.py` and `test_ingestion_freshness.py` pass without weakened assertions.
- ruff, mypy, and lint-imports pass.

## Testing Expectations
- Run `uv run pytest tests/rag`.

## Documentation Impact
Required: the freshness edge-case section of `rag_02_06_ingestion_pipeline-supporting-components.md` and the invalid-`fetched_at` row of `rag_05_04-error-handling-reference.md` name `_parse_incoming()`, `_is_stale_update()`, and `_stale_candidate()` as raise sites. Name the shared functions where those are removed; the rule itself does not change.

## Out of Scope
- Changing freshness rules or the stored timestamp format.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Preserve each caller's guard order exactly; only the parse and compare move.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-170229
- **Related target files**: `scripts/rag/ingestion/etag_manager.py`, `scripts/rag/ingestion/document_manager.py`, `tests/rag/ingestion/` freshness tests, `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md`, `docs/21_rag/rag_05_04-error-handling-reference.md`

## Verification (adversarial, 2026-12-25)
- Confirmed: the four `fromisoformat` blocks in `etag_manager.py` and `document_manager.py` are the only ones under `scripts/rag/ingestion`; `_is_stale_update()` has one caller that tests for `None`.
- Guard order differs between callers and stays in the callers.
