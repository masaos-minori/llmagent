## Goal
- Repoint the two import blocks of `orchestrator.py` to `page_content.py` as one top-block runtime import with no suppression (`REQ-001`, `REQ-005`).

## Scope
**Release unit**: N/A: no release unit

- In scope: the two import blocks for `ContentExtractor` and `LanguageResolver`. The parameter annotations, the two stored fields and the two use sites in the crawl flow stay.

## Assumptions
- Execution order across this Plan's procedures (the document numbers follow the Plan's target-row order, not the execution order): 08 (characterization tests, run green against the current two files first), then 01 (move step), 04 and 05 (repoint importers), 02 and 03 (delete the old modules), 09 (baseline rows; same commit as the move), then 06 and 07 (single owner for the auto rule), and last the single-owner steps of 01 and 08. Execution precondition: crawlrev005's procedures are implemented (no `# noqa: E402` in the two source files and in `orchestrator.py`'s import blocks); if they are not, stop and report, because the merged module must not inherit the false circular-import comment. The Plan was re-verified at HEAD `5e8a0d425` (crawlrev001-004 landed; crawlrev002's language-set change does not touch the moved bodies). Locate sites by content, not by line number.
- Overlap judged compatible: crawlrev010's procedure for this file replaces the two origin derivations (different region); crawlrev005 removes the `noqa` pragmas first and this procedure then replaces the blocks.
- Findings: both import blocks located by content; the annotations `content_extractor: ContentExtractor` and `language_resolver: LanguageResolver` and the two private attributes stay, so the orchestrator still takes five collaborators. No test imports either class directly, so nothing in `tests/` needed repointing besides document 08's own import line.

## Design decisions
- One import the import of ContentExtractor and LanguageResolver from the page_content module in the top import block, sorted by `ruff`.

## Alternatives considered
- N/A: the Plan records the alternatives.

## Implementation
### Target file
`scripts/rag/ingestion/orchestrator.py`

### Procedure
1. Replace the two import blocks by one. 2. Run the orchestrator tests.

### Method
- Locate the blocks by content (`from rag.ingestion.content_extractor import` and `from rag.ingestion.language_resolver import`); keep the constructor annotations `content_extractor: ContentExtractor` and `language_resolver: LanguageResolver`.

### Details
- The orchestrator keeps five collaborators (`REQ-005`); extraction and language resolution order is unchanged (the language gate follows the resolver).

## Compatibility considerations
- No behavior change.

## Security considerations
- N/A: no trust boundary.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_robots.py tests/rag/ingestion/test_crawler_integration.py -q` (unmodified); `ruff`; `mypy`.

## Completion criteria
- The orchestrator imports both classes from `page_content.py` with no suppression and the two tests pass unmodified (`REQ-001`, `REQ-005`).

## Out of Scope
- The origin derivations (crawlrev010); constructor shape changes.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Repoint the two import blocks to the page_content module | Completed | 20261217-234344 | 20261217-234344 | both import blocks repointed to the merged module; crawlrev010's origin region in the same file was untouched by this step |
| 2 | Run the robots and integration tests and the validation sequence (`rules/toolchain.md`) | Completed | 20261217-234344 | 20261217-234344 | test_robots.py 32 passed and test_crawler_integration.py green |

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
- **Requirement ID**: `REQ-001`, `REQ-005`
- **Source issue**: issues/20261214-221011_crawlrev011_merge-crawler-wrapper-modules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-161542_crawlrev011_merge-crawler-wrapper-modules.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-154908
- **Related target files**: `scripts/rag/ingestion/orchestrator.py`
