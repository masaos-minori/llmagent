# Remove the test-only chunk process_all entry point

## Priority
Low

## Summary
Delete `ChunkSplitter.process_all()` and move its tests to `run_all()`, the entry point the CLI uses.

## Background
`run_all()` was added with the per-file outcome aggregate; `process_all()` stayed beside it and shares `_iter_file_outcomes()`.

## Problem
`rg -n -w process_all scripts` shows the definition and one docstring mention only; `main()` calls `run_all()`. About a dozen tests exercise the unused entry point.

## Reason for Change
Tests that run a path production never takes do not protect the run summary and exit code behavior.

## Implementation Intent
Keep one public batch entry point.

## Target Files or Areas
- `scripts/rag/ingestion/chunk_splitter.py`
- `tests/rag/ingestion/test_chunk_splitter.py`
- `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` (error handling)
- `docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md` (code evidence citation)

## Required Changes
- Remove `process_all()` and the sentence in the `run_all()` docstring that refers to it.
- Update the tests to call `run_all()`; where a test asserted the returned chunk total, assert the total from the written files or from `process_file()` results.
- Remove `process_all` from the document sentence and update the ADR-009 citation to `run_all()`.

## Constraints
- `run_all()`, `process_file()`, CLI arguments, and exit codes are unchanged.

## Acceptance Criteria
- `rg -n -w process_all scripts tests docs` returns no hit other than unrelated test names that are renamed with their tests.
- No previously asserted chunk-output or error-logging behavior loses its assertion.
- `uv run pytest tests/rag/ingestion`, ruff, and mypy pass.

## Testing Expectations
- Run `uv run pytest tests/rag/ingestion/test_chunk_splitter.py`.

## Documentation Impact
Required: the sentence naming `process_all` in the chunk splitter document, and the `ChunkSplitter.process_all()` evidence citation in ADR-009 (point it at `run_all()`; the decision text does not change).

## Out of Scope
- Chunking rules and artifact format.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Do not add a chunk total to `ChunkRunResult` only to keep old assertions.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-170229
- **Related target files**: `scripts/rag/ingestion/chunk_splitter.py`, `tests/rag/ingestion/test_chunk_splitter.py`, `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` (error handling), `docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md`

## Verification (adversarial, 2026-12-25)
- Confirmed: only tests call `process_all()`; `main()` calls `run_all()`. Both consume `_iter_file_outcomes()`. The `No source files to process` log exists only in `process_all()` and no test reads it.
