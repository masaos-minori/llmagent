# Share one Sudachi tokenizer builder between retrieval and chunking

## Priority
Low

## Summary
Retrieval rebuilds the tokenizer that chunking already defines, with `object` types.

## Background
Query tokens must match the `normalized_content` produced at chunk time.

## Problem
- `rag/repository._SudachiTokenizer` repeats `chunk_japanese.build_sudachi_tokenizer` (dictionary path, create, SplitMode.C), types both fields `object` and needs `type: ignore`.
- `_build_fts_query` has two identical log branches differing only in `truncated=True/False`.

## Reason for Change
The index and the query must use the same dictionary and split mode; two copies can drift.

## Implementation Intent
Move the `Tokenizer` Protocol, split mode and builder to a module directly under `rag/` and use it from both, keeping lazy loading in retrieval.

## Target Files or Areas
- `scripts/rag/repository.py`
- `scripts/rag/ingestion/chunk_japanese.py`
- a new module under `scripts/rag/`
- `tests/rag`

## Required Changes
- Move the builder and Protocol.
- Remove the `type: ignore`.
- Collapse the log branches.

## Constraints
Lazy loading in retrieval, log text and token filtering are unchanged.

## Acceptance Criteria
- One `Dictionary(dict=...).create()` call in `scripts/rag`.
- No `type: ignore` in `repository.py`.

## Testing Expectations
`uv run pytest tests/rag tests/deploy`, ruff, mypy, lint-imports.

## Documentation Impact
N/A: no documented behaviour changes (run the validation gates if a doc lists the modules).

## Out of Scope
- POS filter sets, which differ on purpose.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Behaviour-preserving only.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-211414
- **Related target files**: `scripts/rag/repository.py`, `scripts/rag/ingestion/chunk_japanese.py`, a new module under `scripts/rag/`, `tests/rag`

## Verification (2026-12-25)
- Confirmed: the duplicated builder, `object` typing with `type: ignore`, and identical log branches.
- `chunk_japanese` imports sudachipy at module level, so the shared module must import it lazily.
