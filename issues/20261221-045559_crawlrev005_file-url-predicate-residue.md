# Land the deferred crawler-side file URL predicate consolidation

## Priority
Medium

## Summary

`crawler.py` still dispatches with its own `url.startswith("file://")` test and `Path(url[len("file://") :])` slice while the shared `rag.utils.is_local_file_url` landed on every other production site; the ingestrev004 plan explicitly deferred these crawler-side sites to the crawler review batch, and no open procedure under `implementations/` claims them. The crawler dispatch and the shared predicate disagree on the bare `file://` edge.

## Background

`scripts/rag/ingestion/crawler.py` `WebCrawler.crawl` tests `url.startswith("file://")` and slices the prefix into a `Path`. `scripts/rag/utils.py` `is_local_file_url` (with `_LOCAL_FILE_URL_PREFIX` and the "nothing after the prefix names no file" rule) is used by `ingester.py`, `transaction_commit.py`, `chunk_grouping.py`, and `document_manager.py`. The crawler trio keeps its own statements: `crawler.py` (dispatch and slice), `crawl_persister.py` (the producer `f"file://{path.resolve()}"`), and `crawler_utils.py` `_validate_target_url` (an `{"http", "https", "file"}` scheme-set variant). `plans/done/20261217-175949_ingestrev004_file-url-predicate-sites.md` lists these as "belong[ing] to the crawler review batch and hav[ing] open implementation procedures" and records that the Issue's Option A path extractor has no consumer until the crawler-side change lands; verifying `implementations/` and the open work-item list on 20261221 found no procedure covering them. Behavior edge: the crawler dispatch accepts bare `file://` (producing a `Path("")` failure path), while `is_local_file_url` rejects it.

## Problem

Two divergent owners of the same file/http dispatch rule; the prefix slice mishandles percent-encoded paths and `file://host/path` forms; the promised consolidation is unclaimed work whose acceptance criterion ("the scheme literal occurs exactly once in the production tree") is stated as scoped-except-crawler precisely because this half is open.

## Reason for Change

The predicate landed as the precondition for exactly this step ("A named, tested rule is the precondition for the crawler batch to remove its own copies later"); completing it closes a recorded deferral rather than opening new design.

## Implementation Intent

Replace `crawler.py`'s test and slice with `is_local_file_url` plus the deferred path extractor at the slice site (the plan's Option A extractor lands with this change), decide `crawl_persister.py`'s producer form against the extractor's output, and align `_validate_target_url`'s scheme-set variant in the same pass.

## Target Files or Areas

- `scripts/rag/ingestion/crawler.py` (`WebCrawler.crawl`)
- `scripts/rag/ingestion/crawl_persister.py` (`save_file` producer)
- `scripts/rag/ingestion/crawler_utils.py` (`_validate_target_url`)
- `scripts/rag/utils.py` (extractor addition)
- `tests/rag/ingestion/test_crawler_targets_file.py`

## Required Changes

- No production site outside `rag/utils.py` writes the `file://` literal (the deferred acceptance criterion holds unscoped).
- Bare `file://` behaves identically on the crawler dispatch and the shared predicate.
- Tests pin dispatch behavior for percent-encoded paths and the bare-prefix edge.

## Constraints

- `validate_url`'s behavior stays out of scope (ingestrev004 settled).
- `--targets-file` CLI behavior (crawlrev012 landed, `test_crawler_cli_claims.py`) unchanged.
- Stored `documents.url` values are not rewritten by this issue.

## Acceptance Criteria

- `rg 'startswith("file://")' scripts/` returns nothing.
- The extractor has a named production consumer.

## Testing Expectations

Targeted pytest on `tests/rag/ingestion/test_crawler_targets_file.py` and the shared-utilities test module. No full-suite run.

## Documentation Impact

`docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` (Local File Injection) and `rag_02_09_ingestion_pipeline-shared-utilities.md` must describe the single predicate and extractor.

## Out of Scope

Other schemes (`file:` without slashes, Windows paths, `s3://` — deferred by the ingestrev004 plan); `documents.url` migration.

## Dependencies

- `issues/done/20261214-215048_ingestrev004_file-url-predicate-sites.md` and `plans/done/20261217-175949_ingestrev004_file-url-predicate-sites.md` (landed, crawler half deferred) — the deferral this issue claims.

## Unresolved Questions

- Whether `crawl_persister.py`'s `f"file://{path.resolve()}"` producer stays as the sole literal or also routes through a shared builder (`Needs confirmation`; the plan left the producer shape to this pass).

## AI Implementation Instruction

Land exactly the plan's deferred crawler half; do not re-litigate the ingestion-side sites already migrated.

## Traceability

- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-045559
- **Related target files**: `scripts/rag/ingestion/crawler.py`, `scripts/rag/ingestion/crawl_persister.py`, `scripts/rag/ingestion/crawler_utils.py`
