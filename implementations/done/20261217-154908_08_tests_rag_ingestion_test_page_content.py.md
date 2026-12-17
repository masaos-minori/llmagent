## Goal
- Add the characterization tests for the behaviors of the two classes, written and run green against the current two files before anything moves (`REQ-006`).

## Scope
**Release unit**: N/A: no release unit

- In scope: one new module `tests/rag/ingestion/test_page_content.py` (new). It imports from the two old modules first; the import line moves to the page_content module in the move step.

## Assumptions
- Execution order across this Plan's procedures (the document numbers follow the Plan's target-row order, not the execution order): 08 (characterization tests, run green against the current two files first), then 01 (move step), 04 and 05 (repoint importers), 02 and 03 (delete the old modules), 09 (baseline rows; same commit as the move), then 06 and 07 (single owner for the auto rule), and last the single-owner steps of 01 and 08. Execution precondition: crawlrev005's procedures are implemented (no `# noqa: E402` in the two source files and in `orchestrator.py`'s import blocks); if they are not, stop and report, because the merged module must not inherit the false circular-import comment. The Plan was re-verified at HEAD `5e8a0d425` (crawlrev001-004 landed; crawlrev002's language-set change does not touch the moved bodies). Locate sites by content, not by line number.
- Mutation checks are recorded as evidence in this document's Execution Status Notes, not left in the suite.

## Design decisions
- Test the classes directly (construct `ContentExtractor` with an explicit `min_chunk` of 40, call `LanguageResolver().resolve_lang`), not through the facade, so the behaviors are named by tests.

## Alternatives considered
- N/A: the Plan records the alternatives.

## Implementation
### Target file
`tests/rag/ingestion/test_page_content.py` (new)

### Procedure
1. Write the tests against `content_extractor` and `language_resolver`. 2. Run them green. 3. Run the three mutation checks and record which test fails. 4. After the move repoint the import to the page_content module.

### Method
- Title fallback: HTML without `<title>` at `http://example.com/docs/page` yields `page`.
- `<pre>` filter: a block of 39 characters is dropped and one of 40 is returned with `min_chunk=40`.
- Order dependency: with a `<pre>` block and a paragraph, the returned body text does not contain the code block text.
- `resolve_lang("", "auto")` is `en`; a 100-character Japanese text with `auto` is `ja`; `resolve_lang(short_text, "ja")` is `ja`.
- Single owner: after document 06 add one test that `resolve_auto_lang(text)` equals `LanguageResolver().resolve_lang(text, "auto")` for short and long input, and equals the `auto` result of the persister path.

### Details
- Mutation checks to record: swap `extract_text(soup)` and `extract_code_blocks(soup)` (order test fails); change `url.split("/")[-1]` to `url` (title test fails); remove `detect_lang`'s length guard once the resolver's own guard is gone (short-text test fails).
- Place it in the existing `tests/rag/ingestion/` package.

## Compatibility considerations
- N/A: test-only addition.

## Security considerations
- N/A: pure functions; no network, no files.

## Rollback considerations
- N/A: delete the new file.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_page_content.py -q` then `uv run pytest tests/rag/ingestion -q`; `ruff`; `uv run python tools/check_test_taxonomy.py`.

## Completion criteria
- Six behaviors plus the single-owner test are named by tests; the three mutation checks each fail one test (`REQ-006`).

## Out of Scope
- Production code.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Write the characterization tests and run them green against the current two files | Completed | 20261217-234344 | 20261217-234344 | six behaviors written against content_extractor and language_resolver and run green before anything moved |
| 2 | Run and record the three mutation checks | Completed | 20261217-234344 | 20261217-234344 | check 1: swapping extract_text and extract_code_blocks fails the order test; check 2: changing the title fallback to the whole URL fails the title test; check 3: removing the length guard fails the short-text test and the single-owner test, plus test_auto_short_text_falls_back_to_english, so the guard is load-bearing at both call sites. Source files restored after each check |
| 3 | Repoint the import to the page_content module and add the single-owner test after document 06 | Completed | 20261217-234344 | 20261217-234344 | the import now reads the merged module and the single-owner test was added; the persister path is pinned by the existing test that reaches it through CrawlPersister.save |
| 4 | Run the validation sequence (`rules/toolchain.md`) and the diff coverage gate | Completed | 20261217-235128 | 20261217-235128 | full filtered suite 19901 passed and 1 skipped; diff coverage on the changed lines is 98 percent against the 90 gate, with page_content.py at 100 percent |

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
- **Requirement ID**: `REQ-006`
- **Source issue**: issues/20261214-221011_crawlrev011_merge-crawler-wrapper-modules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-161542_crawlrev011_merge-crawler-wrapper-modules.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-154908
- **Related target files**: `tests/rag/ingestion/test_page_content.py`
