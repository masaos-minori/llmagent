## Goal
- Repoint the two import lines of `crawler.py` to `page_content.py`; construction sites and facade attribute names stay (`REQ-001`, `REQ-003`, `REQ-005`).

## Scope
**Release unit**: N/A: no release unit

- In scope: `from rag.ingestion.content_extractor import ContentExtractor` and `from rag.ingestion.language_resolver import LanguageResolver`. Construction `ContentExtractor(self._min_chunk)` and `LanguageResolver()` stay as written.

## Assumptions
- Execution order across this Plan's procedures (the document numbers follow the Plan's target-row order, not the execution order): 08 (characterization tests, run green against the current two files first), then 01 (move step), 04 and 05 (repoint importers), 02 and 03 (delete the old modules), 09 (baseline rows; same commit as the move), then 06 and 07 (single owner for the auto rule), and last the single-owner steps of 01 and 08. Execution precondition: crawlrev005's procedures are implemented (no `# noqa: E402` in the two source files and in `orchestrator.py`'s import blocks); if they are not, stop and report, because the merged module must not inherit the false circular-import comment. The Plan was re-verified at HEAD `5e8a0d425` (crawlrev001-004 landed; crawlrev002's language-set change does not touch the moved bodies). Locate sites by content, not by line number.
- crawlrev003 landed: `crawler.py` reads config once; `min_chunk` is an `int` local passed to the constructor, so `REQ-003` needs no change here.
- Findings: the two import statements were located by content and are the only uses of the two module names in this file; the constructor call passes `self._min_chunk`, so making min_chunk required is compatible. `test_crawler_config_validation.py` reads the private min-chunk attribute through the facade attribute that stays, so it passes unmodified after the repoint.

## Design decisions
- One combined import: the import of ContentExtractor and LanguageResolver from the page_content module, placed in the existing sorted import block (`ruff` isort).

## Alternatives considered
- N/A: the Plan records the alternatives.

## Implementation
### Target file
`scripts/rag/ingestion/crawler.py`

### Procedure
1. Replace the two import lines by one. 2. Run the retry-boundary and config-validation tests.

### Method
- Locate the two import statements by content (`rag.ingestion.content_extractor`, `rag.ingestion.language_resolver`) and replace them with the single import above; keep the facade docstring that lists the five components.

### Details
- `crawler.content_extractor` and `crawler.language_resolver` stay (`REQ-005`).

## Compatibility considerations
- No behavior change.

## Security considerations
- N/A: no trust boundary.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_crawler_retry_boundary.py tests/rag/ingestion/test_crawler_config_validation.py -q` (unmodified); `ruff`; `mypy`.

## Completion criteria
- `crawler.py` imports both classes from `page_content.py`; the two tests pass unmodified (`REQ-001`, `REQ-005`).

## Out of Scope
- Constructor shape changes; the facade attribute names.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Repoint the two imports to the page_content module | Completed | 20261217-234344 | 20261217-234344 | the two import statements were replaced by one page_content import in sorted position; the annotations and the two private attributes are unchanged |
| 2 | Run the retry-boundary and config-validation tests and the validation sequence (`rules/toolchain.md`) | Completed | 20261217-234344 | 20261217-234344 | test_crawler_retry_boundary.py and test_crawler_config_validation.py green; the module reads min_chunk as a required argument now |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |


## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001`, `REQ-003`, `REQ-005`
- **Source issue**: issues/20261214-221011_crawlrev011_merge-crawler-wrapper-modules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-161542_crawlrev011_merge-crawler-wrapper-modules.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-154908
- **Related target files**: `scripts/rag/ingestion/crawler.py`
