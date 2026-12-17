## Goal
- Make `crawl_persister.py`'s `auto` branch call resolve_auto_lang instead of restating `detect_lang(content) or "en"` (`REQ-004`).

## Scope
**Release unit**: N/A: no release unit

- In scope: the `auto` branch and the import of `detect_lang`. The non-`auto` branch (the hint wins, no detection) and the `_SUPPORTED_LANGS` guard stay (crawlrev002's ownership).

## Assumptions
- Execution order across this Plan's procedures (the document numbers follow the Plan's target-row order, not the execution order): 08 (characterization tests, run green against the current two files first), then 01 (move step), 04 and 05 (repoint importers), 02 and 03 (delete the old modules), 09 (baseline rows; same commit as the move), then 06 and 07 (single owner for the auto rule), and last the single-owner steps of 01 and 08. Execution precondition: crawlrev005's procedures are implemented (no `# noqa: E402` in the two source files and in `orchestrator.py`'s import blocks); if they are not, stop and report, because the merged module must not inherit the false circular-import comment. The Plan was re-verified at HEAD `5e8a0d425` (crawlrev001-004 landed; crawlrev002's language-set change does not touch the moved bodies). Locate sites by content, not by line number.
- Runs after document 06. crawlrev005 rewrites this file's import block first (removes the `noqa` pragmas); locate the import by content and keep whatever block shape crawlrev005 left.
- Findings: the import line at HEAD is `from rag.ingestion.crawler_utils import _SUPPORTED_LANGS, detect_lang, url_to_slug` and the only use of `detect_lang` in the file is inside the `auto` branch, so the name swap is complete after the call replacement. The comment above the branch stays. `test_crawl_persister_lang.py` reaches the branch through `CrawlPersister.save` and stays unmodified.

## Design decisions
- Replace `detect_lang` in the imported names by resolve_auto_lang, because `detect_lang` has no other use in this file.

## Alternatives considered
- N/A: the Plan records the alternatives.

## Implementation
### Target file
`scripts/rag/ingestion/crawl_persister.py`

### Procedure
1. Swap the imported name. 2. Replace the call. 3. Run the language tests.

### Method
- In the `if lang == "auto":` branch replace `resolved_lang = detect_lang(content) or "en"` by `resolved_lang = resolve_auto_lang(content)`; run `rg -n "detect_lang" scripts/rag/ingestion/crawl_persister.py` and confirm no use remains before removing it from the import.

### Details
- The comment above the branch stays.

## Compatibility considerations
- Equivalent for every input; `test_auto_short_text_falls_back_to_english`, `test_auto_resolves_japanese` and `test_auto_resolves_english` are the guards.

## Security considerations
- N/A: no trust boundary.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_crawl_persister_lang.py -q` (unmodified); `ruff`; `mypy`.

## Completion criteria
- The `auto` fallback is written once, in resolve_auto_lang (`REQ-004`).

## Out of Scope
- The language guard; the payload builder (crawlrev007).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Swap the imported name and redirect the `auto` branch to resolve_auto_lang | Completed | 20261217-234344 | 20261217-234344 | the imported name and the call were swapped; the comment above the branch is kept |
| 2 | Run the persister language tests and the validation sequence (`rules/toolchain.md`) | Completed | 20261217-234344 | 20261217-234344 | test_crawl_persister_lang.py 24 passed unmodified; the branch now reaches the single owner |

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
- **Requirement ID**: `REQ-004`
- **Source issue**: issues/20261214-221011_crawlrev011_merge-crawler-wrapper-modules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-161542_crawlrev011_merge-crawler-wrapper-modules.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-154908
- **Related target files**: `scripts/rag/ingestion/crawl_persister.py`
