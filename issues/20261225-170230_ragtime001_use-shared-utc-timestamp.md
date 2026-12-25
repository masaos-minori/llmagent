# Use the shared UTC formatter in RAG ingestion

## Priority
Low

## Summary
Replace the three hand-written `YYYY-MM-DDTHH:MM:SSZ` format strings in RAG ingestion with `shared.json_utils.now_iso()` and `format_iso_utc()`.

## Background
`format_iso_utc()` is documented as the single owner of this format. `plans/done/20261216-202059_flowrev005_own-iso-timestamp-format.md` left the RAG sites to the RAG batch.

## Problem
`rg -nF '%Y-%m-%dT%H:%M:%SZ' scripts/rag` shows one site in `orchestrator.py` and two in `crawl_persister.py`. These values feed the ingestion freshness comparison.

## Reason for Change
A format that drifts in one writer changes freshness decisions.

## Implementation Intent
Call the shared helpers; produce byte-identical strings.

## Target Files or Areas
- `scripts/rag/ingestion/orchestrator.py`
- `scripts/rag/ingestion/crawl_persister.py`

## Required Changes
- Use `now_iso()` for the two current-time sites.
- Use `format_iso_utc()` for the file-mtime site.
- Remove imports that become unused.

## Constraints
- Output strings are byte-identical; the compact slug timestamp (`%Y%m%d%H%M%S`) stays as is.

## Acceptance Criteria
- `rg -nF '%Y-%m-%dT%H:%M:%SZ' scripts/rag` returns no hit.
- `uv run pytest tests/rag`, ruff, mypy, and lint-imports pass.

## Testing Expectations
- Run `uv run pytest tests/rag/ingestion`.

## Documentation Impact
N/A: the stored format does not change.

## Out of Scope
- The EventBus sites (separate issue) and timestamp parsing.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Change only the three formatting expressions and their imports.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-170230
- **Related target files**: `scripts/rag/ingestion/orchestrator.py`, `scripts/rag/ingestion/crawl_persister.py`
