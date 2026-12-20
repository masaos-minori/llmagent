# Complete the type annotations at the two ingestion public seams

## Priority
Low

## Summary

`ingest_all`'s `on_ingest_complete=None` parameter carries no annotation while every sibling parameter does, and `build_error_metadata` is annotated with the bare `dict` although its body builds `dict[str, object]`; `file_routing.py` also imports `datetime` module-style while its package siblings use `from datetime import UTC, datetime`.

## Background

`scripts/rag/ingestion/ingester.py` `ingest_all` — the callback parameter's contract is stated only in prose. `scripts/rag/ingestion/file_routing.py` `build_error_metadata` — bare `dict` return annotation; the module uses `import datetime` with `datetime.datetime.now(datetime.UTC)`, while `etag_manager.py`, `crawl_persister.py`, and `pipeline_utils.py` use the direct-name import form. mypy passes because unannotated parameters and bare generics are tolerated.

## Problem

Two seams that other collaborators (MCP ingestion paths, future callers) read through prose instead of types; a divergent sidecar key set would not be caught statically. The import-style split is package-local drift.

## Reason for Change

`rules/coding.md` typing conventions apply at public seams; these are the only unannotated positions found in the reviewed package.

## Implementation Intent

Annotate `on_ingest_complete: Callable[[], None] | None = None` (match the actual callable shape), annotate `build_error_metadata` as `dict[str, object]`, and align `file_routing.py`'s datetime import with the package's direct-name form.

## Target Files or Areas

- `scripts/rag/ingestion/ingester.py` (`ingest_all`)
- `scripts/rag/ingestion/file_routing.py` (`build_error_metadata`, import header)

## Required Changes

- No unannotated parameter remains in `ingest_all`; no bare generic return in `file_routing.py`.
- Package datetime import style uniform.

## Constraints

- No behavior change; annotations and imports only.
- Do not widen annotations beyond these verified seams.

## Acceptance Criteria

- `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` stays clean with the annotations added.

## Testing Expectations

None beyond the mypy gate. No pytest run needed.

## Documentation Impact

None expected.

## Out of Scope

Package-wide annotation audits; callback protocol design.

## Dependencies

- None.

## Unresolved Questions

- None.

## AI Implementation Instruction

Three small annotation/import edits.

## Traceability

- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-043854
- **Related target files**: `scripts/rag/ingestion/ingester.py`, `scripts/rag/ingestion/file_routing.py`
