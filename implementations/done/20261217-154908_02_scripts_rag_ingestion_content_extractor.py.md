## Goal
- Delete `content_extractor.py` after `ContentExtractor` lives in `page_content.py` (`REQ-001`, `REQ-007`).

## Scope
**Release unit**: N/A: no release unit

- In scope: the file deletion only (`git rm`). It is not deleted before the characterization tests (document 08) have passed against it.

## Assumptions
- Execution order across this Plan's procedures (the document numbers follow the Plan's target-row order, not the execution order): 08 (characterization tests, run green against the current two files first), then 01 (move step), 04 and 05 (repoint importers), 02 and 03 (delete the old modules), 09 (baseline rows; same commit as the move), then 06 and 07 (single owner for the auto rule), and last the single-owner steps of 01 and 08. Execution precondition: crawlrev005's procedures are implemented (no `# noqa: E402` in the two source files and in `orchestrator.py`'s import blocks); if they are not, stop and report, because the merged module must not inherit the false circular-import comment. The Plan was re-verified at HEAD `5e8a0d425` (crawlrev001-004 landed; crawlrev002's language-set change does not touch the moved bodies). Locate sites by content, not by line number.
- Runs after document 01's move step and after document 04 and 05 repointed every importer; `rg -n "content_extractor import" scripts tests` must be empty before the delete.
- Findings: the Plan's size evidence is stale against HEAD — the file is 1340 B, not 1515 B. The claim that the module has no tests of its own is confirmed: the only test that reaches its behavior is the characterization module of document 08, plus `test_crawler_config_validation.py`, which reads the private min-chunk attribute through the facade object and stays valid because the moved class still assigns it. The delete is unaffected by the size difference.

## Design decisions
- Delete outright; no shim module is left, because the only consumers are `crawler.py` and `orchestrator.py` and both are repointed in the same change.

## Alternatives considered
- N/A: the Plan records the alternatives.

## Implementation
### Target file
`scripts/rag/ingestion/content_extractor.py`

### Procedure
1. Confirm no importer remains. 2. `git rm` the file. 3. Run the targeted suite.

### Method
- N/A: no code is written in this document; the file is removed with `git rm scripts/rag/ingestion/content_extractor.py`.

### Details
- The module is 1515 B and has no tests of its own; its behaviors are pinned by document 08.
- The deployed side must also remove the file (the deploy step is the user's decision).

## Compatibility considerations
- Callers outside `scripts/rag/ingestion` do not exist (consumer scan in the Plan).

## Security considerations
- N/A: deleting a module removes no control.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `rg -n "content_extractor import" scripts tests` is empty; `uv run pytest tests/rag/ingestion -q`; `uv run mypy scripts`.

## Completion criteria
- The file is gone and nothing imports it (`REQ-001`, `REQ-007`).

## Out of Scope
- The baseline row (document 09); other module deletions.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Confirm no importer remains and delete the module with `git rm` | Completed | 20261217-234344 | 20261217-234344 | the importer scan was empty after the repoints, then the file was removed with git rm in the same commit as the move |
| 2 | Run the targeted suite and `mypy` | Completed | 20261217-234344 | 20261217-234344 | tests/rag/ingestion 556 passed and mypy reports no issues in 720 source files; the private min_chunk read through the facade still resolves, so test_crawler_config_validation.py passes unmodified |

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
- **Requirement ID**: `REQ-001`, `REQ-007`
- **Source issue**: issues/20261214-221011_crawlrev011_merge-crawler-wrapper-modules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-161542_crawlrev011_merge-crawler-wrapper-modules.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-154908
- **Related target files**: `scripts/rag/ingestion/content_extractor.py`
