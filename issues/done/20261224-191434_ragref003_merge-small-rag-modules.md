# Three RAG stage modules have a single importer

## Priority
Low

## Summary
Merge the RAG modules of 2 KB or less that have one production importer.

## Background
Found by a `python-code-review` pass requested on 2026-12-24 (refactoring policy: remove unneeded and backward-compatibility-only code, merge files of 2 KB or less, keep documentation in step). Claims were checked against HEAD `323f8ae1e` with `rg` over `scripts/`, `tests/`, `docs/`, and `tools/`.

## Problem
`scripts/rag/stages/mqe.py`, `fusion.py`, and `augment.py` are each 2 KB or less and imported only by `stage_lifecycle.py`; `scripts/rag/ingestion/page_content.py` is also small but has two importers (`crawler.py`, `orchestrator.py`), so it stays. `augment.py` also keeps private aliases of marker constants for old imports, `FusionStage` sets a `_reason` it never reads, and the lifecycle tests for `get_status` with `hasattr` although the protocol requires it.

## Reason for Change
The owner asked for this refactoring pass; the code described above adds maintenance cost or misleads a reader.

## Implementation Intent
Move each module into its single importer, delete the aliases and the dead members, and repoint tests.

## Target Files or Areas
- `scripts/rag/stage_lifecycle.py`
- `scripts/rag/stages/`
- `docs/21_rag/`
- `docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md`

## Required Changes
- Merge the three modules and delete them.
- Remove the aliases, the unused `_reason`, and the `hasattr` branch.
- Repoint imports, `patch()` targets, and document path citations.

## Constraints
- Stage class names must not change because stage records use them.
- Module size and import-layer checks must pass.

## Acceptance Criteria
- The three files no longer exist.
- RAG tests pass.
- `uv run ruff check scripts/`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, and `uv run lint-imports` pass.

## Testing Expectations
`tests/rag/` including stage tests.

## Documentation Impact
Update path citations of the merged modules.

## Out of Scope
- `search.py`, `rerank.py`, and modules with several importers.

## Dependencies
Apply after issues/20261224-191433_ragref002_trim-rag-pipeline-surface.md, which also edits `stage_lifecycle.py`.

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
- **Generated at**: 20261224-191434
- **Related target files**: `scripts/rag/stage_lifecycle.py`, `scripts/rag/stages/`, `docs/21_rag/`, `docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md`
