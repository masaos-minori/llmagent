## Goal
- Confirm by reading that this module reaches the changed signature nowhere, so the required argument cannot change any of its assertions (REQ-005).

## Scope
**Release unit**: the required db argument and its test fixtures

## Assumptions
- Measured at HEAD in this cycle: `grep -c get_conditional_headers tests/rag/ingestion/test_crawler_network_policy.py` is 0, while the module constructs `HttpFetcher` 13 times. The plan's earlier claim of two call sites on a shared fixture was invalid, so this row is verification only and no test change belongs here.
- The module's assertions cover the address-policy decision and the content-type gate on `fetch_html()`, which this plan does not change.
- The file is 458 lines, below the 32768 B module-size gate; `tests/rag/ingestion/` is outside `check_test_taxonomy.py`'s classified areas, so no baseline entry is involved.

## Design decisions
- N/A: verification row, no design choice.

## Alternatives considered
- N/A: the row cannot be executed as a modification, because nothing in it calls the changed method.

## Implementation
### Target file
`tests/rag/ingestion/test_crawler_network_policy.py`

### Procedure
- No modification. Read the 13 `HttpFetcher` constructions and confirm none of them is followed by a call to `get_conditional_headers()`; record the result.

### Method
- N/A: read-only verification.

### Details
- If a later plan adds a call site here, the required argument becomes an assertion target at that time; this plan does not pre-empt it.

## Compatibility considerations
- The constructions pass a partial config dict, which is this module's existing shape; this plan changes no constructor signature, so the module is unaffected.

## Security considerations
- N/A: no policy decision changes.

## Rollback considerations
- N/A: revert the commit; nothing is changed here.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_crawler_network_policy.py -q` is green with no change (AC-5).

## Completion criteria
- The read-back confirms zero references to `get_conditional_headers()` in this file and the module stays green unmodified (AC-5).

## Out of Scope
- The call sites in `tests/rag/ingestion/test_crawler_integration.py` (row 4); the assertions in `tests/rag/ingestion/test_robots.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Read-only confirmation that no call site reaches the changed signature, and run this module's suite | Completed | 20261217-165803 | 20261217-165803 | Document generated this cycle (row 5); read-only row Read-back confirms 0 references to get_conditional_headers in this file against 13 HttpFetcher constructions. Deviation from the recorded claim that this module is unaffected: row 1 deleted the two constructor parameters, so the fetch_config fixture at :43-54 had to lose the two keys it passed, otherwise every construction in this module fails. The constructions themselves are otherwise unchanged. The file is 479 lines at HEAD, not 458, below the module-size gate. |
| 2 | Run the test gates named in the Validation plan | Completed | 20261217-165803 | 20261217-165803 | Module green, 24 tests, with only the two fixture keys removed. Gate green: ruff clean for the changed files with E402 I RUF100 F401 PLC0415, ruff format check, mypy green at 508 source files against the recorded 512, tests/rag/ingestion 530 passed against the recorded 514 baseline, tests/rag 1112 against 1050, full suite 19892 passed and 1 skipped. check_docstrings reports no new violation with 250 grandfathered, check_test_taxonomy reports no findings, check_canonical_document_prose exit 0, check_suppression_justification passes, check_config_comment_length 0 errors, check_module_size, check_docs_quality, check_docs_content_policy, check_needs_confirmation_inventory, check_mock_patch_targets, and manage_frontmatter pass, lint-imports 10 contracts kept, bandit 0 findings on the three changed source files, diff-cover 100 percent on the changed lines. run_validation_gates.py passes on all 8 changed files. |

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
- **Requirement ID**: `REQ-005` (read-only verification of this module)
- **Source issue**: issues/done/20261214-221006_crawlrev006_conditional-header-dead-fallback.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-074923_crawlrev006_conditional-header-dead-fallback.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-234635
- **Related target files**: `tests/rag/ingestion/test_crawler_network_policy.py`
