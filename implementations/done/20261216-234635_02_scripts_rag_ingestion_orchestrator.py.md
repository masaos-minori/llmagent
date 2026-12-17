## Goal
- Decide the no-connection case at this call site, pass the required connection there, and resolve the deferred `db.helper` import by moving it to the top-level first-party block (REQ-003, REQ-009).

## Scope
**Release unit**: the required db argument and its test fixtures

## Assumptions
- The `PLC0415` row at `rules/coding.md:36-38` keeps the move a decision, not a lint fix: `PLC0415` is intentionally excluded at `pyproject.toml:114` and this row does not change `select` or `ignore`. `uv run ruff check --select PLC0415 scripts/rag/ingestion/orchestrator.py` reports one finding today at `scripts/rag/ingestion/orchestrator.py:122`, which the move resolves.
- The move is the deferral the archived dead-`E402`-suppressions plan (`plans/done/20261216-071041_crawlrev005_dead-e402-suppressions.md`) recorded for this file; that plan deleted this line's `# noqa: E402` and left the import in place, so no `RUF100` residue remains when the import moves.
- `db.helper` has no edge back into `rag.ingestion` and `uv run python tools/scan_import_graph.py scripts/rag/ingestion/orchestrator.py` reports fan-in 1, fan-out 8, and no cycles touching the module, so the `if TYPE_CHECKING` block at `scripts/rag/ingestion/orchestrator.py:18-20`, which exists only for the annotation, is no longer needed.
- The skip is observable only when `rag_db_path` is empty, which `crawl()` refuses for an HTTP target, so the case is reached through a direct `crawl_site()` call in a test, not through a crawl.
- Measured at HEAD: coverage 99 percent, the single missing statement at `scripts/rag/ingestion/orchestrator.py:176`, outside this row's regions.
- Post-freeze overlap on this file is compatible (plan Assumptions): `crawlrev008` adds a constructor argument, `crawlrev009` a session dataclass, `crawlrev010` the shared origin vocabulary, `crawlrev011` repoints imports, `crawlrev013` copies user-agent headers; none of them is this call site or the top import block.

## Design decisions
- The connection decision stays at the call site, because the session lifecycle lives in this file: the connection is opened at `scripts/rag/ingestion/orchestrator.py:119-127` and closed in the `finally` block at `scripts/rag/ingestion/orchestrator.py:183-186` (plan Design).
- The skip is expressed as not calling the lookup, which is the shape `fetch_html()` already accepts through `extra_headers=None`, so no new behavior is introduced in the fetch path.

## Alternatives considered
- Keeping the `if TYPE_CHECKING` block and using a string annotation; rejected, because the import is a runtime dependency used to open the session connection, so a type-only import would be a second place naming the same module.

## Implementation
### Target file
`scripts/rag/ingestion/orchestrator.py`

### Procedure
- Move the function-level `from db.helper import SQLiteHelper` at `scripts/rag/ingestion/orchestrator.py:122` to the top-level first-party block, in stdlib, third-party, first-party order, and delete the `if TYPE_CHECKING` block at `scripts/rag/ingestion/orchestrator.py:18-20`.
- At the call site `scripts/rag/ingestion/orchestrator.py:279-281`, set `extra_headers` to `None` when the session connection is `None`, and call the lookup with the connection only when one exists.
- The open region at `scripts/rag/ingestion/orchestrator.py:119-127` and the close region at `scripts/rag/ingestion/orchestrator.py:183-186` are unchanged.

### Method
- The behavior for a crawl that holds a connection is unchanged; only the case that previously fell through to a per-call open becomes an explicit skip (REQ-003).
- `fetch_html()` receives `extra_headers=None` in the skip case, which its existing handling already covers, so the gate order at the request boundary is unchanged.

### Details
- The assertion for the skip is added in row 4, the test row for this plan; `tests/rag/ingestion/test_robots.py` cannot exercise it, because it mocks the lookup at `tests/rag/ingestion/test_robots.py:453` and its assertion at `tests/rag/ingestion/test_robots.py:511` reads the mocked return value.
- `deploy.sh` needs no change: the changed source files are rsynced.

## Compatibility considerations
- The call site is the only production caller of the method, so the signature change in row 1 and this row must land together; the plan's release unit records that neither phase passes validation on its own.
- `uv run python tools/scan_import_graph.py scripts/rag/ingestion/orchestrator.py` still reports no cycle after the move, and `lint-imports` stays at 10 contracts kept.
- The file has no suppression entries, so deleting no pragma cannot leave a stale allowlist entry.

## Security considerations
- N/A: the address-policy decision and the content-type gate are in `fetch_html()` and are untouched.

## Rollback considerations
- N/A: revert the commit; the import move and the call-site branch are one change in one file.

## Validation plan
- `uv run ruff check --select PLC0415,I scripts/rag/ingestion/orchestrator.py` reports no finding for this file (AC-9), and `uv run mypy scripts` is green at the 512-file baseline.
- `uv run pytest tests/rag/ingestion/test_robots.py -q` stays green, confirming the mocked assertion at `tests/rag/ingestion/test_robots.py:511` is unaffected, and the new call-site assertion in row 4 passes.
- `uv run python tools/scan_import_graph.py scripts/rag/ingestion/orchestrator.py` reports no cycle touching the module.

## Completion criteria
- One connection source is passed at the call site, the skip is expressed there, the file has no function-level first-party import and no `TYPE_CHECKING` block, and the recorded baselines stay green (AC-3, AC-9).

## Out of Scope
- The signature change in `scripts/rag/ingestion/http_fetcher.py` (row 1); the test assertion for the skip (row 4); the imports in the other ingestion modules; `pyproject.toml`'s ruff `select`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Move the deferred import to the top block, delete the type-checking block, and add the call-site skip | Completed | 20261217-165803 | 20261217-165803 | Document generated this cycle (row 2) Verification findings: cites are stale at HEAD, the file is 338 lines. The TYPE_CHECKING block is at :26-27 with the typing import at :13, not :18-20, and the function-level import is at :108, not :122, so the single PLC0415 finding the plan recorded at :122 was at :108. The call site is at :265-268, not :279-281. Coverage read-back at HEAD is 99 percent with the single missing statement at :162, not :176, outside this row region, and it is unchanged by this row. Deviation: isort keeps db.helper in the third-party-style block, so the moved import sits with import httpx with no blank line, not in the first-party block this procedure names, and a blank line there is an I001 finding. from typing import TYPE_CHECKING was also deleted, because typing had no other use in the file. Applied: the call site sets extra_headers to None and calls the lookup only when session_db is not None. |
| 2 | Add or update tests per Validation plan (row 4's call-site skip assertion) | Completed | 20261217-165803 | 20261217-165803 | The skip assertion is in row 4 as test_no_session_connection_skips_lookup in TestSessionConnectionLifecycle. tests/rag/ingestion/test_robots.py is green unchanged with 30 tests, so the mocked assertion at its :511 is unaffected. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261217-165803 | 20261217-165803 | scan_import_graph reports fan-in 1 and fan-out 8 for this module with no cycles. Gate green: ruff clean for the changed files with E402 I RUF100 F401 PLC0415, ruff format check, mypy green at 508 source files against the recorded 512, tests/rag/ingestion 530 passed against the recorded 514 baseline, tests/rag 1112 against 1050, full suite 19892 passed and 1 skipped. check_docstrings reports no new violation with 250 grandfathered, check_test_taxonomy reports no findings, check_canonical_document_prose exit 0, check_suppression_justification passes, check_config_comment_length 0 errors, check_module_size, check_docs_quality, check_docs_content_policy, check_needs_confirmation_inventory, check_mock_patch_targets, and manage_frontmatter pass, lint-imports 10 contracts kept, bandit 0 findings on the three changed source files, diff-cover 100 percent on the changed lines. run_validation_gates.py passes on all 8 changed files. |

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
- **Requirement ID**: `REQ-003` (no-connection decision at the call site), `REQ-009` (the deferred import move)
- **Source issue**: issues/done/20261214-221006_crawlrev006_conditional-header-dead-fallback.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-074923_crawlrev006_conditional-header-dead-fallback.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-234635
- **Related target files**: `scripts/rag/ingestion/orchestrator.py`
