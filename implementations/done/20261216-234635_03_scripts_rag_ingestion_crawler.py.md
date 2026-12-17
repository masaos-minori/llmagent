## Goal
- Remove the empty `(see)` citation from `_ensure_rag_db_for_http()`'s docstring; the startup guard itself is unchanged (REQ-004).

## Scope
**Release unit**: the required db argument and its test fixtures

## Assumptions
- The citation is in the method docstring at `scripts/rag/ingestion/crawler.py:155`, not in the module docstring; the guard raises at `scripts/rag/ingestion/crawler.py:158-160` and is called from `crawl()` at `scripts/rag/ingestion/crawler.py:134` before any fetch.
- The empty reference is deleted rather than restored to an issue id (`UNK-02` recommendation, not owner-confirmed): no issue or plan in the repository records the guard under the id the docstring implies, and the intent is already recorded by commit 03a307158.
- `UNK-03` recommendation, not owner-confirmed: no clause is added here; the documentation write is row 6.
- Post-freeze overlap on this file is compatible (plan Assumptions): `crawlrev008` wires the composition root, `crawlrev011` merges this module, `crawlrev012` fixes docstring claims including the same broken `(see)`, `crawlrev013` copies user-agent headers. Whichever of this row and `crawlrev012` lands first resolves the citation the same way, so the ordering is convenience, not dependency.
- The file is coverage-omitted at `pyproject.toml:175`, so this row is verified by the docstring gate and by the guard tests, not by a coverage percentage.

## Design decisions
- The docstring keeps its statement of what the guard does and loses only the pointer; no wording is invented to fill the gap.

## Alternatives considered
- N/A: single-function text change with no design choice beyond `UNK-02`.

## Implementation
### Target file
`scripts/rag/ingestion/crawler.py`

### Procedure
- Delete the trailing `(see)` at `scripts/rag/ingestion/crawler.py:155` and end the sentence at "one loud startup error".
- Nothing else in the file changes: the guard, its error message, and the `file://` exemption stay.

### Method
- N/A: text-only change; no behavior is affected.

### Details
- The guard's error class is `RuntimeError`, and its row in the error-handling reference is unchanged, so no documentation row is touched by this row.

## Compatibility considerations
- No consumer reads a docstring; the call path and the raised error class are unchanged.

## Security considerations
- N/A: no policy decision changes.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docstrings.py` reports no finding for this file.
- `uv run pytest tests/rag/ingestion/test_crawler_integration.py -q` stays green, including `test_crawl_raises_on_empty_rag_db_for_http` at `tests/rag/ingestion/test_crawler_integration.py:614` and `test_crawl_empty_path_ok_for_file_targets_only` at `tests/rag/ingestion/test_crawler_integration.py:625` (AC-4).

## Completion criteria
- The method docstring has no empty citation, the guard tests pass unchanged, and the docstring gate is green (AC-4).

## Out of Scope
- The guard's behavior; the guard tests; the documentation clause (row 6); `crawlrev012`'s other docstring claims.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the empty `(see)` citation from the method docstring | Completed | 20261217-165803 | 20261217-165803 | Document generated this cycle (row 3); `UNK-02` recommendation, not owner-confirmed Verification findings: the citation is at crawler.py:189, not :155, the guard raises at :194, not :158-160, and it is called from crawl() at :168, not :134. Contradiction with row 1: the file does change beyond the docstring, its HttpFetcher construction at :121-128 lost the two arguments row 1 deleted, while the parse point at :103-104 stays because the orchestrator still consumes the values at :152-153. pyproject.toml lists this file as coverage-omitted at :179, not :175. Applied per UNK-02: the empty citation is deleted and the sentence ends at one loud startup error. |
| 2 | Run the documentation gates named in the Validation plan | Completed | 20261217-165803 | 20261217-165803 | The guard tests are green, test_crawl_raises_on_empty_rag_db_for_http at :688 and test_crawl_empty_path_ok_for_file_targets_only at :699 of test_crawler_integration.py at HEAD, not :614 and :625. Gate green: ruff clean for the changed files with E402 I RUF100 F401 PLC0415, ruff format check, mypy green at 508 source files against the recorded 512, tests/rag/ingestion 530 passed against the recorded 514 baseline, tests/rag 1112 against 1050, full suite 19892 passed and 1 skipped. check_docstrings reports no new violation with 250 grandfathered, check_test_taxonomy reports no findings, check_canonical_document_prose exit 0, check_suppression_justification passes, check_config_comment_length 0 errors, check_module_size, check_docs_quality, check_docs_content_policy, check_needs_confirmation_inventory, check_mock_patch_targets, and manage_frontmatter pass, lint-imports 10 contracts kept, bandit 0 findings on the three changed source files, diff-cover 100 percent on the changed lines. run_validation_gates.py passes on all 8 changed files. |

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
- **Requirement ID**: `REQ-004` (the configuration decision keeps one owner, the docstring stops citing a deleted mechanism)
- **Source issue**: issues/done/20261214-221006_crawlrev006_conditional-header-dead-fallback.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-074923_crawlrev006_conditional-header-dead-fallback.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-234635
- **Related target files**: `scripts/rag/ingestion/crawler.py`
