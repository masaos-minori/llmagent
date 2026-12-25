# Store and match canonical paths in the mdq index

## Priority
Medium

## Summary
mdq stores a file path exactly as the caller spelled it, while its read predicates compare canonical paths. Store and look up one canonical form.

## Background
`index_write.write_document_chunks()` stores `str(path)` as `source_path` and `doc_id_for_path()` hashes the same string, but `generate_chunk_id()` uses `path.resolve().as_posix()`. `search._build_search_where()` and `MdqService.stats()` compare `source_path` with resolved `allowed_dirs` roots. `issues/done/20261214-174014_mcpsrvrev014_unify-mdq-identity-rules.md` left canonicalization out of its scope as a data-migration decision.

## Problem
`Explicit in code`, reproduced on 2026-12-26 with `MdqService` on a temporary root:

- A file indexed by a relative path is reported as `Indexing complete`, but `search_docs` finds nothing and `stats` counts 0 documents.
- A file indexed by a relative path, a path with `..`, or a path through a symlinked directory is not found by `outline` with its canonical path: it answers `(no headings)` and `inconsistent`.
- After any of these, `index_paths` with the canonical path of the same file fails (`UNIQUE constraint failed: chunks.chunk_id`), because the chunk ids collide under a different `doc_id`.

`mcp_04_04_mdq.md` states that the SQL predicate and the authorization never disagree, and a comment in `stats()` states that `source_path` is stored canonical. Both are false for these spellings.

## Reason for Change
The caller is an LLM, so path spelling varies. The index reports success while the content is invisible, and the obvious retry fails.

## Implementation Intent
Resolve every request path once at the service boundary, after which indexing, state keys, deletion detection, `outline`, and `grep_docs` path filters all use the canonical string.

## Target Files or Areas
- `scripts/mcp_servers/mdq/index_decision.py`
- `scripts/mcp_servers/mdq/indexer.py`
- `scripts/mcp_servers/mdq/mdq_service.py`
- `tests/mcp_servers/mdq/`

## Required Changes
- Add failing tests for relative, `..`, and symlinked-directory spellings first.
- Canonicalize in `_validated_indexable_path()`, `compute_dirs_to_scan()`, discovered-file sets, `outline`, and explicit `grep_docs` paths.
- State how rows already stored with a non-canonical path are removed or rebuilt (`mdq.sqlite` is a derived store).

## Constraints
Authorization stays on the resolved path and stays fail-closed. A symlink that leaves the allowed roots stays refused. No schema change.

## Acceptance Criteria
- Every spelling of one file yields one `documents` row that `search_docs`, `stats`, and `outline` report.
- Re-indexing the same file under another spelling succeeds.
- Refresh deletion detection removes the row of a deleted file for every spelling used to index it.

## Testing Expectations
`uv run pytest tests/mcp_servers/mdq`, ruff, mypy.

## Documentation Impact
`docs/22_mcp/mcp_04_04_mdq.md`: path identity, and the operator action for an existing index.

## Out of Scope
Changing the chunk id definition or the `allowed_dirs` semantics.

## Dependencies
N/A: none

## Unresolved Questions
`Needs confirmation`: whether an existing deployed index holds non-canonical rows, and whether a rebuild is preferred over an in-place cleanup.

## AI Implementation Instruction
Canonicalize at the input boundary only; do not add per-reader fallbacks for old spellings.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261226-010724
- **Related target files**: `scripts/mcp_servers/mdq/index_decision.py`, `scripts/mcp_servers/mdq/indexer.py`, `scripts/mcp_servers/mdq/mdq_service.py`, `tests/mcp_servers/mdq/`
