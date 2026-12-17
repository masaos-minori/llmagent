## Goal
- Give `get_conditional_headers()` one connection source, `db`, and delete the two branches that reached a connection or a configuration decision by another route, with the instance state only those branches read (REQ-001, REQ-002).

## Scope
**Release unit**: the required db argument and its test fixtures

## Assumptions
- `UNK-01` recommendation taken, not owner-confirmed: delete `self._sqlite_timeout` at `scripts/rag/ingestion/http_fetcher.py:77` and `self._sqlite_busy_timeout_ms` at `scripts/rag/ingestion/http_fetcher.py:78`, and keep `self._rag_db_path` at `scripts/rag/ingestion/http_fetcher.py:81` as assignment-only state. All three values are read only inside `get_conditional_headers()` at HEAD, so the required argument makes all three unread. Needs confirmation: the archived dead-config-parse-duplication plan (`plans/done/20261215-235722_crawlrev003_crawler-config-parse-duplication.md`) freezes this constructor's named arguments and its own test row asserts per-component effective values, so deleting two named arguments reopens that row. If that assertion must stay, the two values are read at the connection-open point in `scripts/rag/ingestion/orchestrator.py` instead, which is where the session connection is opened.
- Keeping `self._rag_db_path` is a plan decision, not a rule exemption: `rules/coding.md` has no Unread State Data table, and its dead-code rule at `rules/coding.md:99-103` exempts only the module-level `logger` pattern, so unused instance state stays subject to normal dead-code review.
- The `TYPE_CHECKING` block at `scripts/rag/ingestion/http_fetcher.py:26` stays, because the required argument keeps the annotation; the function-level import at `scripts/rag/ingestion/http_fetcher.py:327` exists only to serve the deleted open.
- Measured at HEAD: the file is 364 lines, coverage 99 percent with the two missing statements at `scripts/rag/ingestion/http_fetcher.py:176` and `scripts/rag/ingestion/http_fetcher.py:302`, neither inside the method, so this row does not change the coverage baseline.
- Post-freeze overlap on this file is compatible (plan Assumptions): `crawlrev010` changes the hop policy and `crawlrev013` the header copies; neither region is `get_conditional_headers()`.

## Design decisions
- The method keeps no connection lifecycle: it receives a connection it does not manage, so the connection decision has one owner at the call site (plan Design).
- `db` is annotated non-`Optional`: a required argument cannot be `None`, and `rules/coding.md`'s `Optional` rule requires a reason for optionality that this method no longer has.
- The empty-path guard is deleted rather than documented as a guard, per option A2, because `crawl()` rules the state out before this method is reachable from a crawl.

## Alternatives considered
- Option A1, keeping the warning branch while `db` is required: rejected, the branch would be unreachable once the argument cannot be `None`.
- Keeping the two timeout inputs as constructor arguments: rejected by `UNK-01`'s recommendation, because nothing in this file reads them after the open branch is deleted; see the Assumptions caveat about the frozen constructor shape.

## Implementation
### Target file
`scripts/rag/ingestion/http_fetcher.py`

### Procedure
- Make `db` required at `scripts/rag/ingestion/http_fetcher.py:319`: delete the `= None` default and the `| None` part of the annotation, and reword the argument paragraph of the method docstring at `scripts/rag/ingestion/http_fetcher.py:320-326`, which describes `db` as optional and says the per-call open path runs when it is absent.
- Delete the function-level import at `scripts/rag/ingestion/http_fetcher.py:327`, which exists only to serve the deleted open.
- Delete the empty-path warning branch at `scripts/rag/ingestion/http_fetcher.py:329-337`, and the instance state only it wrote, `self._logged_empty_path` at `scripts/rag/ingestion/http_fetcher.py:93`, with the comment above it.
- Delete `self._sqlite_timeout` at `scripts/rag/ingestion/http_fetcher.py:77` and `self._sqlite_busy_timeout_ms` at `scripts/rag/ingestion/http_fetcher.py:78` per the Assumptions decision; keep `self._rag_db_path` at `scripts/rag/ingestion/http_fetcher.py:81`.
- Use `db` as the only connection source, replacing the `if db is not None` branch at `scripts/rag/ingestion/http_fetcher.py:340`.

### Method
- The query, the exception handler at `scripts/rag/ingestion/http_fetcher.py:349-354`, and the header assembly are unchanged; only the route to the connection is removed, so a crawl that already holds a session connection behaves identically (REQ-001).
- The caller must pass a connection opened with `row_factory=True`, which is how the crawl session opens it; the method does not open, close, or re-configure a connection.

### Details
- A call without the argument fails with `TypeError` at the call, which is the intended contract; the assertion lives in row 4.
- No public contract changes beyond the signature: the method's return shape and the `{}` case for a missing table stay, which is what `tests/rag/ingestion/test_crawler_integration.py:580` asserts through the connection it now must pass.

## Compatibility considerations
- Every caller must supply a connection: the single production call site is row 2, and the test call sites are row 4; `tests/rag/ingestion/test_crawler_network_policy.py` constructs this class 13 times but never calls the method, so it is unaffected.
- `tools/check_docstrings.py` still passes: the docstring keeps its summary line, and `scripts/rag/ingestion/http_fetcher.py` has no baseline entry.
- Deleting the function-level import removes this file from `PLC0415` reporting; `PLC0415` stays excluded at `pyproject.toml:114`, so no rule change is needed.

## Security considerations
- N/A: no policy decision changes; the address-policy and content-type gates in `fetch_html()` are untouched.

## Rollback considerations
- N/A: revert the commit; the signature change is a single-commit change whose test fixtures are in row 4.

## Validation plan
- `uv run ruff check scripts/rag/ingestion/http_fetcher.py` reports no finding, and `uv run ruff check --select PLC0415,I scripts/rag/ingestion/http_fetcher.py` reports none for this file.
- `uv run mypy scripts` is green at the 512-file baseline; `uv run pytest tests/rag/ingestion -q` is green at the 514 baseline with row 4's fixture changes applied.
- Read-back after the change: no read of `self._rag_db_path`, `self._sqlite_timeout`, or `self._sqlite_busy_timeout_ms` inside the method, and no log line about an unconfigured `rag_db_path` from the fetch path (AC-1, AC-2).

## Completion criteria
- The method has exactly one connection source; the empty-path warning branch and `_logged_empty_path` are absent; the two timeout attributes are gone; a call without the argument raises `TypeError` (AC-1, AC-2, AC-7).

## Out of Scope
- The call-site skip decision (row 2); the test fixtures, the deleted tests, and the new `TypeError` assertion (row 4); the documentation clause (row 6); `rules/coding.md`'s `select` and `ignore` settings.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Make `db` required, delete the two branches, the function-level import, and the unread state | Completed | 20261217-165803 | 20261217-165803 | Document generated this cycle (row 1); the attribute deletion is the `UNK-01` recommendation, not owner-confirmed Verification findings: cites are stale at HEAD, the file is 414 lines not 364. At HEAD the annotation is at :369, the argument paragraph at :373-377, the function-level import at :377, the empty-path branch at :377-387, and the connection branch at :390-398, while the two attributes are at :89-90, not :77-78, and _logged_empty_path with its comment at :103-105, not :93. The TYPE_CHECKING block at :26 matches. Coverage read-back at HEAD is 99 percent with the missing statements at :188 and :352, not :176 and :302, both outside the method, so the baseline is unchanged. New finding on UNK-01: deleting the two attributes leaves the two constructor parameters unread, so they were deleted too, which contradicts row 3, since crawler.py passes both values at its construction site, and row 5, since test_crawler_network_policy.py passes both keys through its fetch_config fixture. The frozen crawlrev003 effective-value test asserts only fetch_retry, allowed_private_hosts, and max_body_bytes, so the recorded conflict does not apply and the recommendation stands. Applied: db is a required non-Optional argument, the argument paragraph now states that the method owns no connection lifecycle, and the function-level import, the warning branch, _logged_empty_path with its comment, the two attributes, and the two parameters are gone, and the branch is replaced by a direct db.fetchall. |
| 2 | Add or update tests per Validation plan (row 4 call sites and assertions) | Completed | 20261217-165803 | 20261217-165803 | Applied through row 4: the two surviving call sites pass a connection, and 10 constructions in test_crawler_integration.py, one in test_crawler_config_validation.py, and one in test_crawler_redirects.py were pruned of the two deleted parameters, together with the fetch_config fixture dict in test_crawler_network_policy.py. The TypeError message names db, which the new assertion in TestSessionDbParameter checks. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261217-165803 | 20261217-165803 | Coverage for this file 99 percent with the uncovered statements at :181 and :345, both outside the method. scan_import_graph reports fan-in 2 and fan-out 3 for this module with no cycles. Gate green: ruff clean for the changed files with E402 I RUF100 F401 PLC0415, ruff format check, mypy green at 508 source files against the recorded 512, tests/rag/ingestion 530 passed against the recorded 514 baseline, tests/rag 1112 against 1050, full suite 19892 passed and 1 skipped. check_docstrings reports no new violation with 250 grandfathered, check_test_taxonomy reports no findings, check_canonical_document_prose exit 0, check_suppression_justification passes, check_config_comment_length 0 errors, check_module_size, check_docs_quality, check_docs_content_policy, check_needs_confirmation_inventory, check_mock_patch_targets, and manage_frontmatter pass, lint-imports 10 contracts kept, bandit 0 findings on the three changed source files, diff-cover 100 percent on the changed lines. run_validation_gates.py passes on all 8 changed files. |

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
- **Requirement ID**: `REQ-001` (one connection source), `REQ-002` (deleted warning branch and instance state)
- **Source issue**: issues/done/20261214-221006_crawlrev006_conditional-header-dead-fallback.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-074923_crawlrev006_conditional-header-dead-fallback.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-234635
- **Related target files**: `scripts/rag/ingestion/http_fetcher.py`
