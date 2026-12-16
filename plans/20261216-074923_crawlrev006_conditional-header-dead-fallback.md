# Issue 221006: `get_conditional_headers()` keeps a fallback for a condition the crawl already rules out

**Type**: Internal improvement
**Path**: B

## Goal

- Make `HttpFetcher.get_conditional_headers()` take one connection instead of three ways of reaching a database connection, and move the "no connection available" decision to the place that owns the crawl session.

## Priority

Low

## Scope

- **In-Scope**:
  - `HttpFetcher.get_conditional_headers()`: `db` becomes a required, non-`Optional` argument; the per-call open branch and the function-level `from db.helper import SQLiteHelper` that exists only to serve it are deleted, and the `TYPE_CHECKING` import that already provides the annotation stays.
  - The single production call site, `CrawlOrchestrator.crawl_site()`.
  - The no-connection decision, moved to the call site: skip the lookup when no session connection exists.
  - `WebCrawler._ensure_rag_db_for_http()` stays the only place that decides `rag_db_path` is unusable; its docstring citation is fixed.
  - Test fixtures in `./tests/rag/ingestion/test_crawler_integration.py` and `./tests/rag/ingestion/test_crawler_network_policy.py`; the connection lifecycle test is extended so the crawl performs the lookup through the session connection.
  - `orchestrator.py`'s function-level `db.helper.SQLiteHelper` import, moved to the top-level first-party block: this is the deferral the dead-`E402`-suppressions plan points at this plan.
  - Documentation read-back plus one added clause in the ingestion crawler doc.
- **Out-of-Scope**:
  - Option A1, the smaller change the Issue offered: keeping the empty-path warning branch while `db` is required would make the guard unreachable, so the plan takes A2 and deletes the branch, `_logged_empty_path`, and its two tests.
  - The conditional-etag ADR: it records the skip-persist behavior, not this fallback, and its implementation reference points at `persist_crawl_result()`. No change.
  - Adding a row to the error-handling reference: the row the Issue asks to delete does not exist there, so there is nothing to delete.
  - The `crawl003` startup-guard tests, read only.
  - The two `http_fetcher.py` uncovered lines reported by coverage; neither is inside `get_conditional_headers()`.
  - The function-level imports in the other ingestion modules, which stay as code-shape decisions. `PLC0415` is not enabled in `pyproject.toml`'s `select`, and this plan does not change `select` or `ignore`; the move is the deferral decision, not a lint fix.
- **Dependencies**:
  - The dead-config-parse-duplication plan is a sequencing dependency, not a conflict. Its `HttpFetcher` row names `rag_db_path`, `sqlite_timeout`, and `sqlite_busy_timeout_ms` as constructor arguments; after this plan only `sqlite_timeout` stays read inside `HttpFetcher`, so this plan lands after it, and the effective-value case then targets `crawler.py`. See the `Depends on` bullet below.
  - **Depends on**: the dead-config-parse-duplication plan, phase all | that plan freezes `HttpFetcher.__init__`'s named configuration arguments; this plan removes the reads of two of them, so it must land after that row and the frozen shape then keeps only the network-policy inputs.

## Background

- The startup guard was added after `get_conditional_headers()` already existed, so the method still carries its own handling for a configuration state that can no longer be reached from a crawl. The Issue's commit `03a307158` is recorded in the project knowledge as the change that introduced the guard and the warning, so the history is preserved without keeping both mechanisms.

## Problem

- The method accepts `db: SQLiteHelper | None` and chooses between three sources at call time: the caller's argument, an open session connection, or a connection it opens itself. The last two are unreachable during a crawl because `crawl()` refuses an HTTP target when `rag_db_path` is empty, and that check is not bypassed by `crawl_site()`.
- The consequence is not only dead code. Every fetch path that needs conditional headers either depends on a state check that can never be true, or opens a connection that the crawl session already owns. The Issue measured the open cost at 100 calls, and the connection-count invariant exists as a test but does not currently exercise the lookup.

## Reason for Change

- The dead branch keeps two owners for the same decision: `crawler.py` decides the configuration is unusable, and `http_fetcher.py` decides what to do when it is unusable. Deleting the fallback removes the second owner and makes the remaining decision visible at the call site.

## Implementation Intent

- Option A, and within it A2: `db` is required, so the branch that handled a missing configuration is deleted rather than documented as a guard. A1 would keep a guard that cannot be reached once `db` cannot be `None`, so the plan takes the smaller code, and the commit message must name A2 as the option chosen.
- `get_conditional_headers()` takes one connection and uses it; it no longer owns any connection lifecycle.
- The case of having no connection becomes a call-site decision in `CrawlOrchestrator.crawl_site()`: when the session has no open connection, no headers are requested and `fetch_html()` receives `extra_headers=None`, which it already accepts.
- The configuration decision stays in `crawler.py`, where the startup error is raised.

## Requirements

- `REQ-001`: `get_conditional_headers()` takes `db` as a required argument, typed non-`Optional`, and uses only that connection; no branch inside the method can reach a database connection by another route.
- `REQ-002`: The empty-path warning branch and `_logged_empty_path` are deleted. `self._rag_db_path` remains assignment-only state, matching the row that the coding rules' Unread State Data table already has for it. The `ValueError` configuration class and its startup row in the error-handling reference are unchanged.
- `REQ-003`: The no-connection decision lives at the call site in `CrawlOrchestrator.crawl_site()`: when the session has no open connection, the lookup is skipped and `fetch_html()` is called with `extra_headers=None`. `HttpFetcher` no longer owns that guard.
- `REQ-004`: `WebCrawler._ensure_rag_db_for_http()` remains the only place that decides `rag_db_path` is unusable, and its docstring stops citing a mechanism that this plan deletes. The recommendation is to delete the empty reference rather than invent an issue id, because the intent is already recorded in the project knowledge by commit `03a307158`.
- `REQ-005`: Every call site in the affected test files passes a connection, including `test_get_conditional_headers_valid_path_no_raise`, which is a call the Issue did not list. The two tests that assert the deleted warning behavior, `test_get_conditional_headers_empty_path_returns_empty` and `test_get_conditional_headers_empty_path_warning_deduped`, are deleted with the branch, and the configuration decision stays covered by the startup test in tests/rag/ingestion/test_crawler_config_validation.py.
- `REQ-006`: The connection-count invariant is recorded in a test that performs the conditional-header lookup through the session connection, so the behavior the Issue describes is exercised rather than assumed.
- `REQ-007`: The negative construction test asserting `TypeError` when the argument is missing is added to the existing db-parameter test class in `tests/rag/ingestion/test_crawler_integration.py`; `check_test_taxonomy.py` stays Pass without a baseline entry, because `tests/rag/ingestion/` is outside the gate's classified areas and that module carries no taxonomy marker.
- `REQ-009`: `orchestrator.py`'s function-level `db.helper.SQLiteHelper` import moves to the top-level first-party block, which is the decision the dead-`E402`-suppressions plan deferred to this plan: the import is a runtime dependency used to open the session connection, `db.helper` has no edge back into `rag.ingestion`, and `tools/scan_import_graph.py` reports no cycle touching the module, so the `if TYPE_CHECKING` block that exists only for the annotation is no longer needed.
- `REQ-008`: Documentation read-back: the task mapping in docs/00_index.md for the ingestion pipeline names `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` and the task mapping for configuration names `docs/21_rag/rag_05_01-configuration-reference.md`. Neither states that a crawl holds a session connection, so there is no contradiction to reword; the error-handling reference has no row for the deleted warning, so the Issue's conditional deletion does not apply. One clause is added to the Conditional GET bullet in `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` stating the connection source and the skip.

## Implementation Target Files

**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/ingestion/http_fetcher.py` | Modify | Make `db` a required argument, delete the per-call open branch and the empty-path warning branch, and remove the instance state that only the deleted branches read. | `REQ-001`, `REQ-002` / AC-1, AC-2 | The method's three branches were read in Step 2: the empty-path warning, the session-helper read, and the per-call `with SQLiteHelper(...)` open; `_logged_empty_path` is written only by the warning branch, and `self._sqlite_busy_timeout_ms` and `self._rag_db_path` are read only inside `get_conditional_headers()`, so the required argument makes them unread; the function-level import exists only to serve the deleted open, so it is deleted and the `TYPE_CHECKING` import that already provides the annotation stays. | `tests/rag/ingestion/test_crawler_integration.py`, `tests/rag/ingestion/test_crawler_network_policy.py` | Verified |
| `scripts/rag/ingestion/orchestrator.py` | Modify | Pass the required connection at the call site, skip the lookup when the session has no open connection, and move the deferred `db.helper.SQLiteHelper` import to the top-level first-party block. | `REQ-003`, `REQ-009` / AC-3, AC-9 | `CrawlOrchestrator.crawl_site()` is the only production caller, measured 100 opens against 1 session connection; the connection is opened at the start of the session and closed in the `finally` block, so a no-connection state can only be observed at this call site; `fetch_html()` already accepts `extra_headers=None`. Its function-level `SQLiteHelper` import is the `PLC0415` case the dead-`E402`-suppressions plan deferred to this plan, and the row resolves it by moving the import to the top block. | `tests/rag/ingestion/test_crawler_integration.py`, `tests/rag/ingestion/test_robots.py` | Verified |
| `scripts/rag/ingestion/crawler.py` | Modify | Fix the module docstring's empty `(see)` citation; the startup guard itself is unchanged. | `REQ-004` / AC-4 | The docstring ends with an empty `(see).`; `_ensure_rag_db_for_http()` raises `RuntimeError` for HTTP targets with an empty `rag_db_path` before any fetch. The file is coverage-omitted in `pyproject.toml`, so its guard is verified by tests rather than by a coverage percentage. | `tests/rag/ingestion/test_crawler_config_validation.py` | Verified |
| `tests/rag/ingestion/test_crawler_integration.py` | Modify | Pass a connection at each call site, resolve the unlisted call, and extend the lifecycle test so the lookup runs through the session connection. | `REQ-005`, `REQ-006`, `REQ-007` / AC-5, AC-6, AC-7 | The affected tests were read in Step 2; the class is named `TestSessionDbParameter`, not the name the Issue gives. `TestSessionConnectionLifecycle.test_one_open_one_close_per_session` already records the invariant but the crawl it runs does not request conditional headers, so the assertion is extended rather than a new test added. | `tests/rag/ingestion/test_crawler_integration.py` | Verified |
| `tests/rag/ingestion/test_crawler_network_policy.py` | Modify | Pass a connection at the two call sites that use the network-policy fixture. | `REQ-005` / AC-5 | `fetch_config()` returns a fixture with an empty `rag_db_path` and no `SQLiteHelper` connection, so the required argument needs an injected connection; the fixture is shared, so both call sites are changed together. | `tests/rag/ingestion/test_crawler_network_policy.py` | Verified |
| `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` | Modify | Add one clause to the Conditional GET bullet naming the connection source and the skip. | `REQ-008` / AC-8 | The Conditional GET bullet says cache hits need a database connection and that an unconfigured `rag_db_path` logs one warning, which is the behavior the deleted branch produced; read-back found no claim that a crawl holds a session connection, so no existing sentence contradicts the change. | N/A: documentation read-back, no test asserts this clause | Verified |
| `docs/21_rag/rag_05_01-configuration-reference.md` | Modify | Read-back only; no text change unless the read-back finds a per-crawl claim. | `REQ-008` / AC-8 | The `rag_db_path` row states where the value is resolved and that `HttpFetcher` owns its use, without stating a per-crawl connection. | N/A: documentation read-back, no test asserts this row | Verified |

## Reference Files

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/10_adr/ADR-0021-conditional-etag-skip-persist.md` | Confirms that no ADR row describes the per-call lookup; its implementation reference names `persist_crawl_result()`, not `get_conditional_headers()`. | `REQ-008` |
| `docs/21_rag/rag_05_04-error-handling-reference.md` | Confirms that no row exists for the once-per-fetcher warning, so the Issue's conditional deletion does not apply; the `ValueError` configuration class and its startup row stay. | `REQ-002`, `REQ-008` |
| `tests/rag/ingestion/test_crawler_config_validation.py` | Holds the `crawl003` startup-guard tests that must keep passing. Read only; no assertion is added there, because the missing-argument assertion stays with the existing db-parameter tests and the module is outside `check_test_taxonomy.py`'s classified areas. | `REQ-004`, `REQ-007` |
| `scripts/db/helper.py` | `SQLiteHelper.open()` is the connection factory the call site uses; the method must not own its lifecycle. | `REQ-001`, `REQ-003` |
| `rules/coding.md` | The Unread State Data row already lists `rag_db_path`, and the PLC0415 row keeps the import move outside this plan. | `REQ-002` |

## Acceptance Criteria

- AC-1 (`REQ-001`): `get_conditional_headers()` has one connection source, `db`, and no read of `self._rag_db_path` or `self._sqlite_busy_timeout_ms` inside the method. A call without the argument raises `TypeError`.
- AC-2 (`REQ-002`): `_logged_empty_path` is absent and no log line about an unconfigured `rag_db_path` is emitted from the fetch path. The error-handling reference keeps its `ValueError` row.
- AC-3 (`REQ-003`): A crawl with no session connection produces no conditional headers and calls `fetch_html()` with `extra_headers=None`; `tests/rag/ingestion/test_robots.py`'s existing `extra_headers=None` assertions still pass.
- AC-4 (`REQ-004`): The startup guard tests pass unchanged and `crawler.py`'s docstring has no empty `(see)` citation.
- AC-5 (`REQ-005`): `uv run pytest tests/rag -q` and `uv run pytest tests/rag/ingestion -q` pass at the current baselines of 1050 and 514 with the fixture changes applied.
- AC-6 (`REQ-006`): The extended lifecycle test asserts one open and one close per crawl session and that the lookup used the session connection.
- AC-7 (`REQ-007`): The `TypeError` assertion for the missing argument passes in the db-parameter test class, and `uv run python tools/check_test_taxonomy.py` reports Pass without adding a baseline entry.
- AC-8 (`REQ-008`): The read-back results are recorded, the added clause matches the post-change code, and `check_canonical_document_prose.py` and `check_docstrings.py` pass.
- AC-9 (`REQ-009`): `uv run ruff check --select PLC0415,I scripts/rag/ingestion/orchestrator.py` reports no finding for this file, and `uv run python tools/scan_import_graph.py scripts/rag/ingestion/orchestrator.py` still reports no cycle.

## Tests

- `tests/rag/ingestion/test_crawler_integration.py` (`TestConditionalHeadersMisconfiguration`): the two empty-path tests are deleted with the branch (`REQ-002`, `REQ-005`); `test_get_conditional_headers_valid_path_no_raise` passes a connection and keeps asserting `{}` for a missing table.
- `tests/rag/ingestion/test_crawler_network_policy.py`: the two call sites use an injected connection, so the network-policy assertions are unchanged in behavior (`REQ-005`).
- `tests/rag/ingestion/test_crawler_integration.py` (`TestSessionConnectionLifecycle`): extended to perform the lookup through the session connection and assert that the fetcher did not open a second one (`REQ-006`).
- `tests/rag/ingestion/test_crawler_integration.py` (`TestSessionDbParameter`): the existing db-parameter tests pass a connection and keep asserting the same header values, `test_db_parameter_not_closed_by_lookup` stays green, and a negative construction test asserting `TypeError` when the argument is missing is added in the same class (`REQ-007`).
- `tests/rag/ingestion/test_robots.py`: existing assertions that `fetch_html()` receives `None` headers, run again to confirm the skip path does not change them (`REQ-003`).

## Documentation Impact

- `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` and `docs/21_rag/rag_05_01-configuration-reference.md` are the mapped targets through `docs/00_index.md`. The read-back found no contradictory claim, so the only write is one clause naming the connection source and the skip, driven by `REQ-008`. `docs/21_rag/rag_05_04-error-handling-reference.md` needs no change because the row the Issue asks to delete does not exist.

## Assumptions

- The session connection is open for the whole crawl session, so the call site can rely on it when the guard has already accepted an HTTP target.
- `HttpFetcher` keeps `rag_db_path` as assignment-only state because `rules/coding.md` already lists it in the Unread State Data table; `sqlite_busy_timeout_ms` becomes unread in this file and is not currently listed there, which the implementer should confirm against the live table when the change lands.
- The `TYPE_CHECKING` import of `SQLiteHelper` in `http_fetcher.py` stays, because the required argument keeps the annotation.
- Measured baselines at HEAD for this plan: `uv run pytest tests/rag -q` is 1050 passed, `uv run pytest tests/rag/ingestion -q` is 514 passed, `uv run mypy scripts` covers 512 source files (the Issue recorded 516), `lint-imports` keeps 10 contracts, and per-file coverage is `http_fetcher.py` 99% and `orchestrator.py` 99% with `crawler.py` coverage-omitted.
- Step 8b judgments for the seven post-freeze overlap findings: all seven are compatible. The documentation findings are different sections of the same canonical docs, and this plan's one added clause in the Conditional GET bullet does not restate the redirect-hop policy, the depth bound, the RRF `k`, or the SQLite default statements the other Plans write. The `scripts/rag/ingestion/crawler.py`, `scripts/rag/ingestion/orchestrator.py`, and `tests/rag/ingestion/test_crawler_integration.py` findings are different regions of the same files: one docstring citation, the arguments of one call plus the import block, and the db-parameter test call sites. The `scripts/rag/ingestion/http_fetcher.py` and `tests/rag/ingestion/test_crawler_network_policy.py` findings are the same kind of region split, with the one ordering rule already recorded in `Scope` as the dependency on the dead-config-parse-duplication Plan. No finding is a conflict, so the section stays `Frozen`.
- `crawlrev012`, the crawler docstring and CLI-claims Issue, names the same broken `(see)` reference this plan removes. Whichever lands first resolves it; this plan resolves it by removing the empty reference, so the ordering is convenience, not dependency, and the two designs do not contradict each other.
- Post-freeze overlap: the two other open plans that touch these files change different regions, so they are compatible. `check_plan_overlaps.py` reports the same files as the dead-`E402`-suppressions plan for `http_fetcher.py`, `orchestrator.py`, `crawler.py`, and `test_crawler_integration.py`; all four overlaps are in different regions — the import block, the call arguments, the module docstring, and the test call sites — so the ordering is convenience, not dependency. The dead-config-parse-duplication plan is the one ordering dependency because it freezes `HttpFetcher.__init__`'s argument list.
- Step 8b: `check_canonical_document_prose.py` reports `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` as a canonical document, so the added clause must stay in the Conditional GET section and not restate the pipeline stage names. No conflict with this plan's row.

## Unknowns

| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether `self._sqlite_busy_timeout_ms` should be deleted from `HttpFetcher.__init__` or kept because the frozen constructor shape names it. | The frozen row of the dead-config-parse-duplication plan lists it as a named argument, and `SQLiteHelper` uses its own default when no value is passed. | Recommendation: land this plan after that plan and delete the unread attribute, keeping the constructor's network-policy inputs; if the effective-value case is still required, it belongs in `crawler.py` where the connection is opened. | False |
| UNK-02 | Whether `crawler.py`'s empty `(see)` citation should be restored to an issue id. | No issue or plan in the repository records the guard under the id the docstring implies. | Recommendation: delete the empty reference and keep the commit `03a307158` attribution; do not invent an id. | False |
| UNK-03 | Whether the added documentation clause is wanted, since the read-back found no contradiction and the Issue's deletion clause is conditional. | The Issue's conditional deletion does not apply, and its connection-count request is already satisfied as a test, so only the recommendation remains. | Recommendation: add the one clause in `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` and leave the configuration reference unchanged. | False |

## Affected areas

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/ingestion/http_fetcher.py` | Modify | Medium: the fetch path is shared by every HTTP crawl and the signature change breaks callers (testmon reported it). | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/orchestrator.py` | Modify | Medium: the only production call site, shared by every crawl session. | 0 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/crawler.py` | Modify | Low: docstring text only, no behavior change. | 1 | High (93% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_crawler_integration.py` | Modify | Low: test-only, the affected class is scoped to the fetcher. | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_crawler_network_policy.py` | Modify | Low: shared fixture, used by two call sites in the same file. | 2 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` | Modify | Low: one clause in an existing bullet. | 1 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_05_01-configuration-reference.md` | Modify | Low: read-back only, no text change expected. | 5 | High (100% single author) | not applicable (rsynced) |

## Design

- One owner per decision: `crawler.py` owns the configuration decision and raises the startup error; `CrawlOrchestrator.crawl_site()` owns the connection decision for the session; `get_conditional_headers()` owns only the header lookup and receives a connection it does not manage.
- Deleting the fallback removes a guard that protects against a state the already-validated path rules out. `crawl_site()` is reachable from `crawl()` only after the guard, so the guard's scope matches the method's reachability.
- The no-connection case becomes a caller decision expressed by skipping the lookup, which is the shape `fetch_html()` already supports through `extra_headers=None`, so no new behavior is introduced in the fetch path.
- `Optional` typing is not used for `db`: a required argument cannot be `None`, and `rules/coding.md`'s `Optional` rule requires a reason for optionality that this method no longer has.
- The connection lifecycle stays in `CrawlOrchestrator.crawl_site()`, matching the existing test that asserts one open and one close per session; the change makes that test exercise the lookup through the connection it asserts.

## Implementation steps

1. **Phase 1: Preparation / Verification**
   - [ ] Confirm the read-back results against `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`, `docs/21_rag/rag_05_01-configuration-reference.md`, and `docs/21_rag/rag_05_04-error-handling-reference.md` before writing (`REQ-008`; documentation rows from Implementation Target Files).
2. **Phase 2: Core Logic Implementation**
   - [ ] Make `db` required, delete the empty-path warning branch, `_logged_empty_path`, and the instance state the deleted branches read (`REQ-001`, `REQ-002`; `scripts/rag/ingestion/http_fetcher.py`).
   - [ ] Skip the lookup when the session has no open connection, pass the required connection at the call site, and move the deferred `db.helper.SQLiteHelper` import to the top-level first-party block (`REQ-003`, `REQ-009`; `scripts/rag/ingestion/orchestrator.py`).
   - [ ] Remove the empty `(see)` citation from the module docstring (`REQ-004`; `scripts/rag/ingestion/crawler.py`).
3. **Phase 3: Tests**
   - [ ] Pass a connection at each affected call site and resolve the unlisted call (`REQ-005`; `tests/rag/ingestion/test_crawler_integration.py`, `tests/rag/ingestion/test_crawler_network_policy.py`).
   - [ ] Extend the lifecycle test so the crawl performs the lookup through the session connection (`REQ-006`; `tests/rag/ingestion/test_crawler_integration.py`).
   - [ ] Add the negative assertion for the missing argument to the existing db-parameter test class (`REQ-007`; `tests/rag/ingestion/test_crawler_integration.py`).
4. **Phase 4: Documentation**
   - [ ] Add one clause to the Conditional GET bullet, only if the read-back keeps the recommendation (`REQ-008`; `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`).
5. **Phase 5: Deployment & Verification**
   - [ ] Run `uv run pytest tests/rag/ingestion -q`, `uv run mypy scripts`, `uv run ruff check`, `uv run bandit -c pyproject.toml -r scripts`, `uv run python tools/check_docstrings.py`, `uv run python tools/check_test_taxonomy.py`, and `uv run python tools/check_canonical_document_prose.py`; confirm `deploy.sh` needs no change because the changed source files are rsynced (`REQ-002`, `REQ-005`, `REQ-007`, `REQ-008`; changed rows from Implementation Target Files).

### Release units
**Unit**: the required `db` argument and its test fixtures | **Phases**: 2, 3 | **Reason**: Phase 2 makes `db` required, which fails every existing call site until Phase 3's fixture updates land, so neither phase passes validation on its own. Phase 1, Phase 4, and Phase 5 are validation-only or text-only and can be checked on their own.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/http_fetcher.py` | Read-back of the method's branches after the change plus the existing conditional-header tests | `uv run ruff check scripts/rag/ingestion/http_fetcher.py`, `uv run mypy scripts`, `uv run pytest tests/rag/ingestion -q` | No `PLC0415` or `E402` finding; no `Optional` annotation on `db`; suite green at the 514 baseline |
| `scripts/rag/ingestion/orchestrator.py` | Call-site read-back plus the existing robots assertions that `fetch_html()` receives `None` headers | same pair, plus `uv run pytest tests/rag/ingestion/test_robots.py -q` | Skip path asserted; existing `None` assertions unchanged; suite green |
| `scripts/rag/ingestion/crawler.py` | Docstring gate plus the existing `crawl003` guard tests, read only | `uv run python tools/check_docstrings.py`, `uv run pytest tests/rag/ingestion/test_crawler_config_validation.py -q` | No new docstring violation; `RuntimeError` tests still pass |
| `tests/rag/ingestion/test_crawler_integration.py` | Extended lifecycle test asserting one open and one close per session with the lookup through the session connection | `uv run pytest tests/rag/ingestion/test_crawler_integration.py -q`, `uv run python tools/check_test_taxonomy.py` | New assertions pass; no baseline entry needed |
| `tests/rag/ingestion/test_crawler_network_policy.py` | Fixture call sites pass an injected connection; behavior assertions unchanged | `uv run pytest tests/rag/ingestion/test_crawler_network_policy.py -q` | Suite green |
| Documentation rows | Canonical prose gate on the changed doc | `uv run python tools/check_canonical_document_prose.py` | Pass; the added clause stays in the Conditional GET section |
| Whole package | Static security gate and the repo validation gates | `uv run bandit -c pyproject.toml -r scripts`, `uv run python tools/run_validation_gates.py` | Pass on the changed files; `deploy.sh` needs no change because source files are rsynced |

## Risks
- **Risk**: a caller that constructs `HttpFetcher` outside `WebCrawler` loses the only signal that `rag_db_path` is unconfigured → **Mitigation**: the startup decision stays in `crawler.py`; outside it the required argument fails loudly at the call, which is the intended contract. Recommend a separate issue if direct construction outside the crawl needs a documented error class.
- **Risk**: `self._sqlite_busy_timeout_ms` becomes unread in this file while the coding rules' Unread State Data table does not list it → **Mitigation**: delete the attribute or add the row when the change lands; the plan's `scripts/rag/ingestion/http_fetcher.py` row records the read-back.
- **Risk**: the extended lifecycle test could count an open that the fixture itself creates → **Mitigation**: count only connections opened through `SQLiteHelper` during the crawl, using the same fixture the existing test uses.
- **Risk**: the plan lands before the dead-config-parse-duplication plan and reopens a frozen constructor row → **Mitigation**: recorded as an ordering dependency in `Scope`; this plan lands after that plan's `HttpFetcher` row.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Documentation read-back against the two mapped docs and the error-handling reference | Pending | — | — | |
| 2 | `scripts/rag/ingestion/http_fetcher.py`: required `db`, delete the warning branch, `_logged_empty_path`, and the state only the deleted branches read | Pending | — | — | |
| 3 | `scripts/rag/ingestion/orchestrator.py`: skip the lookup when no session connection exists, pass the required connection | Pending | — | — | |
| 4 | `scripts/rag/ingestion/crawler.py`: remove the empty `(see)` citation | Pending | — | — | |
| 5 | `tests/rag/ingestion/test_crawler_integration.py`: call sites plus the extended lifecycle test | Pending | — | — | |
| 6 | `tests/rag/ingestion/test_crawler_network_policy.py`: fixture call sites | Pending | — | — | |
| 7 | `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`: one added clause | Pending | — | — | |
| 8 | Full validation sequence and deployment hand-off | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261214-221006_crawlrev006_conditional-header-dead-fallback.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261216-074923
- **Evidence revision**: d7e99d625b023b0a8c60392fed650058afff1efb
- **Related target files**: `scripts/rag/ingestion/http_fetcher.py`, `scripts/rag/ingestion/orchestrator.py`, `scripts/rag/ingestion/crawler.py`, `tests/rag/ingestion/test_crawler_integration.py`, `tests/rag/ingestion/test_crawler_network_policy.py`, `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`, `docs/21_rag/rag_05_01-configuration-reference.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes; the three branches inside `get_conditional_headers()` in `scripts/rag/ingestion/http_fetcher.py` were read in Step 2 | `scripts/rag/ingestion/http_fetcher.py` | 2 | AC-1, AC-2 | `tests/rag/ingestion/test_crawler_integration.py`, `tests/rag/ingestion/test_crawler_network_policy.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes; the Unread State Data row of the coding rules already lists the `rag_db_path` state in `scripts/rag/ingestion/http_fetcher.py`, and the `ValueError` row of the error-handling reference was read in Step 2 | `scripts/rag/ingestion/http_fetcher.py` | 2 | AC-1, AC-2 | `tests/rag/ingestion/test_crawler_integration.py`, `tests/rag/ingestion/test_crawler_network_policy.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes; the call site in `scripts/rag/ingestion/orchestrator.py`, the session connection lifecycle, and `fetch_html()`'s `extra_headers=None` handling were read in Step 2 | `scripts/rag/ingestion/orchestrator.py` | 2 | AC-3, AC-9 | `tests/rag/ingestion/test_crawler_integration.py`, `tests/rag/ingestion/test_robots.py` | Confirmed by repository evidence |
| REQ-009 | Constraints plus the deferral the dead-`E402`-suppressions plan records for `scripts/rag/ingestion/orchestrator.py`; `tools/scan_import_graph.py` on that file reports no cycle touching the module and `db.helper` has no edge back into `rag.ingestion`, checked in Step 2 | `scripts/rag/ingestion/orchestrator.py` | 2 | AC-3, AC-9 | `tests/rag/ingestion/test_crawler_integration.py`, `tests/rag/ingestion/test_robots.py` | Confirmed by repository evidence |
| REQ-004 | Required Changes; the empty `(see)` citation in `scripts/rag/ingestion/crawler.py` and its `RuntimeError` raise were read in Step 2, and the commit attribution `03a307158` was confirmed with git show | `scripts/rag/ingestion/crawler.py` | 2 | AC-4 | `tests/rag/ingestion/test_crawler_config_validation.py` | Confirmed by repository evidence |
| REQ-005 | Required Changes; Step 2 measured the drifts: the class is `TestSessionDbParameter` in `tests/rag/ingestion/test_crawler_integration.py`, the unlisted call `test_get_conditional_headers_valid_path_no_raise`, and the shared fixture in `tests/rag/ingestion/test_crawler_network_policy.py` | `tests/rag/ingestion/test_crawler_integration.py` | 3 | AC-5, AC-6, AC-7 | `tests/rag/ingestion/test_crawler_integration.py` | Confirmed by repository evidence |
| REQ-006 | Required Changes; `TestSessionConnectionLifecycle.test_one_open_one_close_per_session` in `tests/rag/ingestion/test_crawler_integration.py` was read in Step 2 and its crawl does not request conditional headers | `tests/rag/ingestion/test_crawler_integration.py` | 3 | AC-5, AC-6, AC-7 | `tests/rag/ingestion/test_crawler_integration.py` | Confirmed by repository evidence |
| REQ-007 | Constraints; the taxonomy gate classifies only tests/agent and tests/shared, and the module in `tests/rag/ingestion/test_crawler_integration.py` carries no taxonomy marker, which was read in Step 2 | `tests/rag/ingestion/test_crawler_integration.py` | 3 | AC-5, AC-6, AC-7 | `tests/rag/ingestion/test_crawler_integration.py` | Confirmed by repository evidence |
| REQ-005 | Required Changes; Step 2 measured the drifts: the class is `TestSessionDbParameter` in `tests/rag/ingestion/test_crawler_integration.py`, the unlisted call `test_get_conditional_headers_valid_path_no_raise`, and the shared fixture in `tests/rag/ingestion/test_crawler_network_policy.py` | `tests/rag/ingestion/test_crawler_network_policy.py` | 3 | AC-5 | `tests/rag/ingestion/test_crawler_network_policy.py` | Confirmed by repository evidence |
| REQ-008 | Required Changes; Step 2 read the task mappings for the ingestion pipeline and configuration, `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` and `docs/21_rag/rag_05_01-configuration-reference.md`, and found no per-crawl connection claim and no row for the once-per-fetcher warning in the error-handling reference | `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` | 1, 4 | AC-8 | N/A: documentation read-back, no test asserts this clause | Derived from confirmed evidence |
| REQ-008 | Required Changes; Step 2 read the task mappings for the ingestion pipeline and configuration, `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` and `docs/21_rag/rag_05_01-configuration-reference.md`, and found no per-crawl connection claim and no row for the once-per-fetcher warning in the error-handling reference | `docs/21_rag/rag_05_01-configuration-reference.md` | 1 | AC-8 | N/A: documentation read-back, no test asserts this row | Derived from confirmed evidence |
