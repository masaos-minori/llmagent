# Decide whether the splitter skips already ingested sources

## Priority
Low

## Summary
Running the chunk splitter again re-chunks sources that were already ingested.

## Background
- The skip check looks for a generation in `chunk/` only; ingested chunks move to `registered/`.
- The re-ingest procedure in rag_05_07 relies on the current behavior.

Adversarial verification (2026-12-24):
- Confirmed: the skip check validates the pointer's generation inside `chunk/`, while ingestion moves only the chunk files to `registered/`; the pointer and manifest stay. Each later run logs a `not valid` warning and re-chunks.
- Crawl file names carry a timestamp (the file modification time for local files), so the same stem means the same source content.
- Embeddings are not repeated: the ingester skips an already registered URL before embedding. The cost is the chunking work and the warning.
- The re-ingest procedure in rag_05_07 runs the splitter without `--force` and would stop working under a skip rule.

## Problem
Repeated runs redo work, and changing it would break the documented re-ingest procedure.

## Reason for Change
The documentation audit of 2026-12-24 found this gap; it needs an owner decision or a new feature, so it was not fixed with the other findings.

## Implementation Intent
Treat a generation in `registered/` as processed and keep `--force` for regeneration, or keep the behavior and say so.

## Target Files or Areas
- `scripts/rag/ingestion/chunk_splitter.py`
- `scripts/rag/ingestion/pipeline_utils.py`
- `tests/rag/ingestion/test_chunk_splitter.py`
- `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`
- `docs/21_rag/rag_05_02-execution-guide.md`
- `docs/21_rag/rag_05_06-local-file-re-ingestion.md`
- `docs/21_rag/rag_05_07-rag-index-consistency-checks.md`

## Required Changes
- Treat a source as chunked when every file of its active generation is in `chunk/` or `registered/` with the recorded hash.
- Keep `--force` as the way to regenerate, and update the re-ingest procedures.

## Constraints
- Keep observable behavior other than what Required Changes names.

## Acceptance Criteria
- The documented re-ingest procedure works and matches the splitter's skip rule.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
Update docs/21_rag.

## Out of Scope
- Behavior changes not named in Required Changes.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none. Decision: skip a source whose active generation is complete across `chunk/` and `registered/`; `--force` regenerates, and rag_05_07 and rag_05_06 pass `--force` to the splitter.

## AI Implementation Instruction
Re-verify every unused claim with a repository-wide search, including mock patch strings, before removing anything. Make the smallest change.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-095525
- **Related target files**: `scripts/rag/ingestion/chunk_splitter.py`, `docs/21_rag/rag_05_07-rag-index-consistency-checks.md`
