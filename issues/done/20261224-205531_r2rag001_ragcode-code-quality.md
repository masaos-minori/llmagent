# Refactor scripts/rag: long functions, idiom, and error handling

## Priority
Medium

## Summary
Refactor scripts/rag without changing behavior.

## Background
`python-code-review` pass requested on 2026-12-24 with three criteria added to the earlier policy: split long functions and complex conditionals, use type hints and Python idiom, and make error handling explicit. Sites were measured at HEAD `fb87250b3` with `ruff check --preview --select C901,PLR0912,PLR0915,B904,S110,PTH,PERF,SIM,PLR2004,ANN401` and an AST line count (docstring excluded).

## Problem
Functions over 80 lines or over the complexity limits (split by responsibility):
- `scripts/rag/ingestion/chunk_english.py`: 44 C901
- `scripts/rag/ingestion/chunk_japanese.py`: 120 C901, 120 (_merge_ja_sentence_pairs, 104 lines)
- `scripts/rag/ingestion/chunk_utils.py`: 96 C901
- `scripts/rag/ingestion/file_routing.py`: 143 C901, 143 (route, 134 lines)
- `scripts/rag/ingestion/http_fetcher.py`: 93 C901, 93 PLR0912, 93 (fetch_html, 94 lines)
- `scripts/rag/ingestion/ingester.py`: 344 C901, 344 PLR0912, 344 (ingest_url_group, 181 lines)
- `scripts/rag/ingestion/orchestrator.py`: 108 (crawl_site, 83 lines), 227 (_process_crawl_url_async, 89 lines)
- `scripts/rag/stages/search.py`: 39 C901, 39 (_search_all_queries, 90 lines)

Error handling that drops the cause or swallows an exception:
- `scripts/rag/ingestion/document_manager.py`: 166 B904, 177 B904
- `scripts/rag/ingestion/etag_manager.py`: 94 B904, 113 B904

Python idiom: pathlib, comprehensions, context managers, simpler conditions:
- `scripts/rag/ingestion/chunk_splitter.py`: 125 SIM401, 592 PTH105, 615 PTH105
- `scripts/rag/ingestion/crawl_persister.py`: 95 SIM108
- `scripts/rag/ingestion/crawler.py`: 192 SIM102
- `scripts/rag/ingestion/file_routing.py`: 326 SIM102
- `scripts/rag/ingestion/link_discovery.py`: 87 SIM102
- `scripts/rag/ingestion/pipeline_utils.py`: 519 PTH105

Magic numbers to name:
- `scripts/rag/ingestion/robots.py`: 184 PLR2004, 193 PLR2004
- `scripts/rag/llm_prompts.py`: 265 PLR2004

`Any` annotations to narrow where a concrete type exists:
- `scripts/rag/repository.py`: 152 ANN401
- `scripts/rag/stage.py`: 67 ANN401
- `scripts/rag/stages/search.py`: 166 ANN401

## Reason for Change
The owner asked for this pass; the sites above are harder to read, test, and diagnose than they need to be.

## Implementation Intent
Extract cohesive private helpers, chain causes, apply the idiom, and name constants. A site stays unchanged when the change would alter behavior, a public contract, or a test seam; the Plan records that reason.

## Target Files or Areas
- `scripts/rag/ingestion/chunk_english.py`
- `scripts/rag/ingestion/chunk_japanese.py`
- `scripts/rag/ingestion/chunk_splitter.py`
- `scripts/rag/ingestion/chunk_utils.py`
- `scripts/rag/ingestion/crawl_persister.py`
- `scripts/rag/ingestion/crawler.py`
- `scripts/rag/ingestion/document_manager.py`
- `scripts/rag/ingestion/etag_manager.py`
- `scripts/rag/ingestion/file_routing.py`
- `scripts/rag/ingestion/http_fetcher.py`
- `scripts/rag/ingestion/ingester.py`
- `scripts/rag/ingestion/link_discovery.py`
- `scripts/rag/ingestion/orchestrator.py`
- `scripts/rag/ingestion/pipeline_utils.py`
- `scripts/rag/ingestion/robots.py`
- `scripts/rag/llm_prompts.py`
- `scripts/rag/repository.py`
- `scripts/rag/stage.py`
- `scripts/rag/stages/search.py`

## Required Changes
- Resolve each listed site, or record why it stays.
- Keep documentation that names a moved or removed symbol in step.

## Constraints
- No behavior change: exception types, messages, log text, return values, and ordering stay as they are.
- `TRY003`, `TRY004`, and `PLR0913` are not in scope: they would change exception types or signatures.

## Acceptance Criteria
- The listed checks report only the sites recorded as intentionally unchanged.
- Existing tests, ruff, mypy, and lint-imports pass.

## Testing Expectations
Existing tests of the listed modules, then the full suite and diff-cover.

## Documentation Impact
Update documents only where they name a moved or removed symbol.

## Out of Scope
- New features and behavior changes.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Read each site before changing it. Make the smallest change that resolves it.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-205531
- **Related target files**: `scripts/rag/ingestion/chunk_english.py`, `scripts/rag/ingestion/chunk_japanese.py`, `scripts/rag/ingestion/chunk_splitter.py`, `scripts/rag/ingestion/chunk_utils.py`, `scripts/rag/ingestion/crawl_persister.py`, `scripts/rag/ingestion/crawler.py`, `scripts/rag/ingestion/document_manager.py`, `scripts/rag/ingestion/etag_manager.py`, `scripts/rag/ingestion/file_routing.py`, `scripts/rag/ingestion/http_fetcher.py`, `scripts/rag/ingestion/ingester.py`, `scripts/rag/ingestion/link_discovery.py`, `scripts/rag/ingestion/orchestrator.py`, `scripts/rag/ingestion/pipeline_utils.py`, `scripts/rag/ingestion/robots.py`, `scripts/rag/llm_prompts.py`, `scripts/rag/repository.py`, `scripts/rag/stage.py`, `scripts/rag/stages/search.py`
