# RAG keeps a tool-result summarization feature no caller uses

## Priority
Low

## Summary
Remove tool-result summarization and the cached URL helpers from the RAG LLM client.

## Background
Found by a `python-code-review` pass requested on 2026-12-24 (refactoring policy: remove unneeded and backward-compatibility-only code, merge files of 2 KB or less, keep documentation in step). Claims were checked against HEAD `323f8ae1e` with `rg` over `scripts/`, `tests/`, `docs/`, and `tools/`.

## Problem
`summarize_tool_result` (method and module function), `_get_cached_llm_url`, `_get_cached_embed_url`, and the `_SUMMARIZE_*` prompt constants have no production caller (`rg -n 'summarize_tool_result|_get_cached' scripts`). `tests/agent/test_tool_runner.py` asserts the agent never calls the function.

## Reason for Change
The owner asked for this refactoring pass; the code described above adds maintenance cost or misleads a reader.

## Implementation Intent
Delete the function, the method, the caches, the constants, and the tests that only exercise them.

## Target Files or Areas
- `scripts/rag/llm_client.py`
- `scripts/rag/llm_prompts.py`
- `scripts/rag/pipeline.py`
- `tests/rag/test_rag_url_cache.py`
- `tests/agent/test_tool_runner.py`
- `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md`

## Required Changes
- Remove the unused symbols and update module docstrings.
- Update or delete tests and documentation.

## Constraints
- MQE, rerank, refiner, and `get_embedding` behavior must not change.

## Acceptance Criteria
- `rg -n 'summarize_tool_result|_get_cached_(llm|embed)_url' scripts docs` finds nothing.
- RAG and tool runner tests pass.
- `uv run ruff check scripts/`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, and `uv run lint-imports` pass.

## Testing Expectations
`tests/rag/` and `tests/agent/test_tool_runner.py`.

## Documentation Impact
Remove the summarization statement from `rag_03_06`.

## Out of Scope
- Agent history compaction.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Re-verify every unused claim with a repository-wide search, including `patch()` strings, before removing anything. Make the smallest change.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-191432
- **Related target files**: `scripts/rag/llm_client.py`, `scripts/rag/llm_prompts.py`, `scripts/rag/pipeline.py`, `tests/rag/test_rag_url_cache.py`, `tests/agent/test_tool_runner.py`, `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md`
