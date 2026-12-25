# Type-check the string fields of RagPipelineConfig instead of coercing them

## Priority
Low

## Summary
`RagPipelineConfig.from_dict` wraps string keys in `str()`. Use the typed getter.

## Background
`rules/coding.md` (Type-coercion policy) requires `get_typed`-style validation for typed fields in `*_models.py` loaders.

## Problem
`llm_url`, `embed_url`, `rag_db_path`, `sqlite_vec_so` and the two prompt templates are coerced with `str()`; `from_dict({'rag_db_path': ['x']})` yields the string `"['x']"`. `RagConfigValidator` checks only the prompt templates' type.

## Reason for Change
A mistyped path or URL starts the server and fails later with a misleading error.

## Implementation Intent
Use `get_typed(d, key, str, "a string", default=...)`. `get_str` would also resolve `${ENV:...}` references, which these keys do not do today.

## Target Files or Areas
- `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py`
- `tests/mcp_servers/rag_pipeline`

## Required Changes
- Replace the six `str()` coercions.
- Add a test for a non-string value.

## Constraints
Absent keys keep their defaults; valid configs load identically.

## Acceptance Criteria
- A non-string value for any of the six keys raises `ValueError`.
- The shipped `config/rag_pipeline_mcp_server.toml` loads unchanged.

## Testing Expectations
`uv run pytest tests/mcp_servers/rag_pipeline`. Then the full suite, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`.

## Documentation Impact
N/A: no documented behaviour changes.

## Out of Scope
Other validators.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Re-verify each cited fact with `rg` or a test before editing. Keep the diff to the listed files and their tests. Invalid input must be rejected, not defaulted.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-210917
- **Related target files**: `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py`, `tests/mcp_servers/rag_pipeline`

## Verification (2026-12-25)
- Confirmed: six `str()` coercions; the validator checks only the template types.
- Decision: `get_typed` as the issue says, so None means absent; the existing test expecting the text `None` for llm_url is updated.
