## Goal
- Pin the single source of the accepted language set before the refactor (REQ-005, tests the single source): the module-level identity assertion, and the orchestrator-guard case that no test reaches today.

## Scope
**Release unit**: single-source language constant

## Assumptions
- Red-first: both new tests fail against the current implementation until rows 2 and 3 land; that is the Plan's intended order.
- Cross-plan overlaps on this file are compatible (plan Assumptions): crawlrev003 changes the five `CrawlPersister({...})` construction call sites, crawlrev007 adds full-payload characterization tests; this document appends two tests and leaves every existing test function unmodified, so no sibling contradicts it. Recorded line numbers shift once those Plans land, so regions are re-located by content.
- The file's own docstring scope already covers dispatch through `WebCrawler.crawl()` at `tests/rag/ingestion/test_crawl_persister_lang.py:194-208`, so the orchestrator-guard case stays within the file's declared scope; if the scope line becomes inaccurate, update that docstring in the same change rather than opening a new test module.

## Design decisions
- Assert identity with `is` against the definition, not equality, so a module that keeps its own copy of the set cannot pass (Plan Risk: an equality pin passes against a copy).
- Reach the orchestrator guard through `crawl_site`, because no direct call to the guard exists in the production path; that is the only shape the guard is observable through.
- Baseline for this file at HEAD: 15 passed; the file must reach 17 after the refactor with the existing functions unmodified.

## Alternatives considered
- Assert the guard through `save_http()` only; rejected: `test_skip_branches_return_none_and_write_nothing` (`tests/rag/ingestion/test_crawl_persister_lang.py:241-271`) already does that, and it proves only that the persister consults the constant, which is the gap REQ-005 exists to close.

## Implementation
### Target file
`tests/rag/ingestion/test_crawl_persister_lang.py`

### Procedure
- Add the single-source identity assertion in the style of `test_written_envelope_keys_come_from_the_canonical_constants` (`tests/rag/ingestion/test_crawl_persister_lang.py:107`): `crawl_persister._SUPPORTED_LANGS is crawler_utils._SUPPORTED_LANGS` and `orchestrator._SUPPORTED_LANGS is crawler_utils._SUPPORTED_LANGS` (REQ-005 / AC-2).
- Add one case that reaches the orchestrator guard with an unsupported lang through `crawl_site`, asserting the skip shape: nothing persisted and one `DEBUG` record with the existing message text (REQ-005 / AC-2, AC-3).
- Confirm both tests fail against the current implementation before row 2 lands.

### Method
- Reuse the file's existing fixtures and the crawl harness already used by `TestCrawlFilePlusAutoDispatch` (`tests/rag/ingestion/test_crawl_persister_lang.py:194`); no new fixture is introduced.
- Read the module constants through the imported names, not through a re-declared set.

### Details
- The existing characterization tests `test_unsupported_lang_returns_zero_and_writes_nothing` (`tests/rag/ingestion/test_crawl_persister_lang.py:181`) and `test_skip_branches_return_none_and_write_nothing` (parametrized on `lang="de"` at `tests/rag/ingestion/test_crawl_persister_lang.py:248`) stay unmodified; they are the behavior lock for REQ-003.

## Compatibility considerations
- No existing test function is changed, so the recorded baseline for the file (15 passed) is preserved as a subset of the new count.

## Security considerations
- N/A: test file only; the tests assert the existing fail-closed language policy, they do not change it.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_crawl_persister_lang.py -q` before row 2: the two new tests fail, the existing functions pass.
- After rows 2 and 3 land the same file passes; `uv run pytest tests/rag/ingestion -q` and `uv run pytest tests/rag -q` stay at or above their recorded baselines.
- Mutation check AC-8: add `"de"` to `_SUPPORTED_LANGS`, confirm `test_unsupported_lang_returns_zero_and_writes_nothing` fails, then revert.

## Completion criteria
- Both new tests exist, failed before row 2, pass after rows 2 and 3, name the definition as the object imported in both modules, and reach the orchestrator guard; existing test functions are unchanged.

## Out of Scope
- The production guard changes (rows 2 and 3); the CLI `choices` derivation (row 4); the definition comment (row 5); any change to the existing test functions.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the identity assertion and the orchestrator-guard case | Completed | 20261217-105525 | 20261217-110300 | Files: tests/rag/ingestion/test_crawl_persister_lang.py; Step 2 checks clean (structure/stale/freshness unchanged); baseline 15 passed at HEAD, expect 17 after refactor Files: tests/rag/ingestion/test_crawl_persister_lang.py; identity test added in TestCrawlEnvelope (style of :107), guard case added in TestCrawlFilePlusAutoDispatch; finding: DEBUG records must be scoped to the orchestrator logger because trafilatura emits DEBUG during extraction correction: Started was recorded as a future timestamp 20261217-110400; actual marking time is 20261217-105525 |
| 2 | Confirm the two tests fail before row 2 lands, then pass after rows 2-3 | Completed | 20261217-110300 | 20261217-110300 | red confirmed before row 2 (2 failed 15 passed, both AttributeError on the module bindings); 17 passed after rows 2 and 3 landed; existing functions unmodified |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261217-110300 | 20261217-111500 | ruff format/check pass; mutation check AC-8 runs on row 5; full-suite baselines via end-of-batch run ruff format/check pass on the test file; radon new case B(7); end-of-batch run: tests/rag/ingestion 518 passed (baseline 514), tests/rag 1100 passed (baseline 1050), full suite 19844 passed 1 skipped, diff-cover 100 percent on changed measured lines |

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
- **Requirement ID**: `REQ-005` (single-source pin and orchestrator-guard coverage)
- **Source issue**: issues/done/20261214-221002_crawlrev002_language-whitelist-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-233936_crawlrev002_language-whitelist-duplication.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-211255
- **Related target files**: `tests/rag/ingestion/test_crawl_persister_lang.py`
