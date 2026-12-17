## Goal
- Move the fixture call sites to the required argument, delete the two tests that asserted the deleted warning behavior, add the negative construction assertion, and add the assertion for the call-site skip decision (REQ-005, REQ-006, REQ-007).

## Scope
**Release unit**: the required db argument and its test fixtures

## Assumptions
- The class is named `TestSessionDbParameter` at `tests/rag/ingestion/test_crawler_integration.py:639`, not the name the issue gives; the warning-behavior tests are in `TestConditionalHeadersMisconfiguration` at `tests/rag/ingestion/test_crawler_integration.py:568`, the same class that holds the two surviving guard tests.
- The startup-guard coverage is in this file, not in `tests/rag/ingestion/test_crawler_config_validation.py`, which asserts only the required-key `ValueError` contract and never names `rag_db_path`; `pyproject.toml`'s required-key list does not include it.
- `REQ-007` holds as a taxonomy statement, not as a marker rule: `docs/08_reference/01_development_workflow.md` does not exist and no document governs test-id markers; the tests cite issue ids in their class docstrings, at `tests/rag/ingestion/test_crawler_integration.py:569` and `tests/rag/ingestion/test_crawler_integration.py:640`. `check_test_taxonomy.py` classifies only `tests/agent` and `tests/shared`, so this module carries no marker and no baseline entry is needed; `uv run python tools/check_test_taxonomy.py` reports no findings at HEAD.
- `REQ-006` is already satisfied: `test_headers_lookup_uses_session_connection` at `tests/rag/ingestion/test_crawler_integration.py:806` performs the lookup through the session connection and asserts one open and one close, so this row re-runs it rather than extending it.
- Measured at HEAD: the file is 1014 lines; baselines are 514 passed for `tests/rag/ingestion` and 1050 for `tests/rag`.
- Post-freeze overlap on this file is compatible (plan Assumptions): `crawlrev009` re-pins the session dataclass and `crawlrev010` adds hop tests; neither region is the db-parameter or lifecycle class.

## Design decisions
- The parity assertion is dropped rather than rewritten: once the per-call open is deleted there is no second route to compare, so the surviving assertion is that the injected connection returns the seeded headers.
- The skip decision is asserted in this file because it is the only test module this plan modifies; `tests/rag/ingestion/test_robots.py` mocks the lookup, so its assertion cannot exercise the skip.

## Alternatives considered
- Keeping the parity test with two injected connections; rejected, because both sides would then use the same source and the comparison would assert nothing beyond the surviving single-source assertion.

## Implementation
### Target file
`tests/rag/ingestion/test_crawler_integration.py`

### Procedure
- Delete `test_get_conditional_headers_empty_path_returns_empty` at `tests/rag/ingestion/test_crawler_integration.py:571` and `test_get_conditional_headers_empty_path_warning_deduped` at `tests/rag/ingestion/test_crawler_integration.py:593` with the deleted branch.
- Pass a connection at the two surviving call sites: `tests/rag/ingestion/test_crawler_integration.py:589` in `test_get_conditional_headers_valid_path_no_raise`, which keeps asserting `{}` for a missing table, and `tests/rag/ingestion/test_crawler_integration.py:673` in `test_db_parameter_returns_same_headers_as_per_call`; delete the no-connection half at `tests/rag/ingestion/test_crawler_integration.py:674` and the comparison that used it.
- Add `test_missing_db_argument_raises_type_error` (new) in `TestSessionDbParameter`, asserting `TypeError` when the argument is omitted (REQ-007).
- Add `test_no_session_connection_skips_lookup` (new) in `TestSessionConnectionLifecycle` at `tests/rag/ingestion/test_crawler_integration.py:718`: call `crawl_site()` directly with an empty `rag_db_path`, since `crawl()` refuses an HTTP target with an empty value, and assert that the lookup is not called and `fetch_html` receives `extra_headers=None` (REQ-003).
- `test_db_parameter_not_closed_by_lookup` stays green; `test_headers_lookup_uses_session_connection` at `tests/rag/ingestion/test_crawler_integration.py:806` is re-run unchanged against the required-argument signature.

### Method
- Each new test keeps the class docstring's issue-id citation style the file already uses, so the provenance of the assertion is recorded without inventing a marker.

### Details
- `test_crawl_raises_on_empty_rag_db_for_http` at `tests/rag/ingestion/test_crawler_integration.py:614` and `test_crawl_empty_path_ok_for_file_targets_only` at `tests/rag/ingestion/test_crawler_integration.py:625` are the only coverage of the startup decision after the two warning tests are deleted, so they stay unchanged.

## Compatibility considerations
- The module has no `pytestmark` marker, so no taxonomy baseline entry is added; the gate stays green with one fewer test in this module.
- The test count for `tests/rag/ingestion` moves from 514 by two deletions and two additions; the plan's baseline is the pre-change count, so the implementer records the new count rather than treating a difference as a failure.

## Security considerations
- N/A: test-only change; no policy decision changes.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_crawler_integration.py -q`: the two new assertions pass, the re-run lifecycle test is green, and the surviving guard tests are green (AC-4, AC-6, AC-7).
- `uv run pytest tests/rag/ingestion -q` and `uv run pytest tests/rag -q` are green at the recorded baselines with the fixture changes applied (AC-5).
- `uv run python tools/check_test_taxonomy.py` reports Pass without a baseline entry (AC-7).

## Completion criteria
- No call site in this file reaches the method without a connection; the two warning tests are gone; the `TypeError` assertion and the skip assertion pass; the lifecycle test is green (AC-5, AC-6, AC-7).

## Out of Scope
- `tests/rag/ingestion/test_crawler_network_policy.py` (row 5, read only); `tests/rag/ingestion/test_robots.py`, which is not a target row of this plan; the implementation changes in rows 1 and 2.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the two warning tests, move the two call sites, resolve the parity case | Completed | 20261217-165803 | 20261217-165803 | Document generated this cycle (row 4) Verification findings: the file is 1186 lines at HEAD, not 1014. TestConditionalHeadersMisconfiguration is at :615, not :568, the two warning tests are at :618 and :658, not :571 and :593, the surviving call site is at :636, TestSessionDbParameter is at :713, not :639, the parity test is at :738, not :673, TestSessionConnectionLifecycle is at :819, not :718, and test_headers_lookup_uses_session_connection is at :907, not :806. The module collects 530 tests, not the recorded 514, and the four failures read at the start of this cycle were exactly the tests this row repairs. Applied: the two warning tests are deleted, the parity half and the comparison are deleted, the parity test is renamed test_db_parameter_returns_seeded_headers so the surviving assertion is the single-source one, and both surviving call sites pass a connection. |
| 2 | Add the negative construction assertion and the call-site skip assertion | Completed | 20261217-165803 | 20261217-165803 | Added test_missing_db_argument_raises_type_error in TestSessionDbParameter, asserting a TypeError that names db, and test_no_session_connection_skips_lookup in TestSessionConnectionLifecycle, which calls crawl_site directly with an empty rag_db_path and asserts the lookup is not called and fetch_html receives extra_headers=None. test_db_parameter_not_closed_by_lookup and the re-run lifecycle test are green. Each new test keeps the class docstring issue-id citation style. |
| 3 | Run the validation sequence (`rules/toolchain.md`) plus `check_test_taxonomy.py` | Completed | 20261217-165803 | 20261217-165803 | check_test_taxonomy reports no findings, this module carries no marker and no baseline entry, as recorded. check_mock_patch_targets passes. Gate green: ruff clean for the changed files with E402 I RUF100 F401 PLC0415, ruff format check, mypy green at 508 source files against the recorded 512, tests/rag/ingestion 530 passed against the recorded 514 baseline, tests/rag 1112 against 1050, full suite 19892 passed and 1 skipped. check_docstrings reports no new violation with 250 grandfathered, check_test_taxonomy reports no findings, check_canonical_document_prose exit 0, check_suppression_justification passes, check_config_comment_length 0 errors, check_module_size, check_docs_quality, check_docs_content_policy, check_needs_confirmation_inventory, check_mock_patch_targets, and manage_frontmatter pass, lint-imports 10 contracts kept, bandit 0 findings on the three changed source files, diff-cover 100 percent on the changed lines. run_validation_gates.py passes on all 8 changed files. |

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
- **Requirement ID**: `REQ-005` (call sites and deleted warning tests), `REQ-006` (re-run lifecycle test), `REQ-007` (negative construction assertion)
- **Source issue**: issues/done/20261214-221006_crawlrev006_conditional-header-dead-fallback.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-074923_crawlrev006_conditional-header-dead-fallback.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-234635
- **Related target files**: `tests/rag/ingestion/test_crawler_integration.py`
