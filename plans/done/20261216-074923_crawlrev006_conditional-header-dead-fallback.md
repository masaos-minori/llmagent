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
  - `WebCrawler._ensure_rag_db_for_http()` stays the only place that decides `rag_db_path` is unusable; the empty `(see)` reference in that method's docstring is fixed.
  - Test fixtures in `./tests/rag/ingestion/test_crawler_integration.py`; the connection lifecycle test already exercises the lookup through the session connection, so it is re-run rather than extended.
  - `orchestrator.py`'s function-level `db.helper.SQLiteHelper` import, moved to the top-level first-party block: this is the deferral the dead-`E402`-suppressions plan points at this plan.
  - Documentation read-back plus one added clause in the ingestion crawler doc.
- **Out-of-Scope**:
  - Option A1, the smaller change the Issue offered: keeping the empty-path warning branch while `db` is required would make the guard unreachable, so the plan takes A2 and deletes the branch, `_logged_empty_path`, and its two tests.
  - The conditional-etag ADR: the ADR path the Issue names does not exist, and the 304 skip-persist behavior is recorded only as the Conditional GET bullet of `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`, which names neither the fallback nor the warning. No ADR change.
  - `tests/rag/ingestion/test_crawler_network_policy.py`: no call site in that module reaches `get_conditional_headers()`, so the required argument cannot change it; the row is read-only verification.
  - Adding a row to the error-handling reference: the row the Issue asks to delete does not exist there, so there is nothing to delete.
  - The `crawl003` startup-guard tests, read only.
  - The two `http_fetcher.py` uncovered lines reported by coverage; neither is inside `get_conditional_headers()`.
  - The function-level imports in the other ingestion modules, which stay as code-shape decisions. `PLC0415` is not enabled in `pyproject.toml`'s `select`, and this plan does not change `select` or `ignore`; the move is the deferral decision, not a lint fix.
- **Dependencies**:
  - The dead-config-parse-duplication plan is a sequencing dependency, not a conflict. Its `HttpFetcher` row names `rag_db_path`, `sqlite_timeout`, and `sqlite_busy_timeout_ms` as constructor arguments; after this plan no config value is read inside `HttpFetcher`, because all three reads are inside `get_conditional_headers()`, so this plan lands after it and the effective-value case then targets the connection-open point in `scripts/rag/ingestion/orchestrator.py`. See the `Depends on` bullet below and the Step 3a findings in `Assumptions`.
  - **Depends on**: the dead-config-parse-duplication plan, phase all | that plan freezes `HttpFetcher.__init__`'s named configuration arguments; this plan removes the reads of all three, so it must land after that row and the frozen shape then keeps only the network-policy inputs.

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
- `REQ-002`: The empty-path warning branch and `_logged_empty_path` are deleted. `self._rag_db_path` remains assignment-only state, which is a plan decision rather than a rule citation: `rules/coding.md` has no Unread State Data table, and its dead-code rule at `rules/coding.md:99-103` exempts only the module-level `logger` pattern, so the instance state the deleted branches read stays subject to normal dead-code review. The `ValueError` configuration class and its startup row in the error-handling reference are unchanged.
- `REQ-003`: The no-connection decision lives at the call site in `CrawlOrchestrator.crawl_site()`: when the session has no open connection, the lookup is skipped and `fetch_html()` is called with `extra_headers=None`. `HttpFetcher` no longer owns that guard.
- `REQ-004`: `WebCrawler._ensure_rag_db_for_http()` remains the only place that decides `rag_db_path` is unusable, and its docstring stops citing a mechanism that this plan deletes. The recommendation is to delete the empty reference rather than invent an issue id, because the intent is already recorded in the project knowledge by commit `03a307158`.
- `REQ-005`: Every call site in `tests/rag/ingestion/test_crawler_integration.py` passes a connection, including `test_get_conditional_headers_valid_path_no_raise`, which is a call the Issue did not list, and the parity case, whose no-connection half cannot survive a required argument. The two tests that assert the deleted warning behavior, `test_get_conditional_headers_empty_path_returns_empty` and `test_get_conditional_headers_empty_path_warning_deduped`, are deleted with the branch, and the configuration decision stays covered by the two guard tests in the same class. `tests/rag/ingestion/test_crawler_network_policy.py` is read only: it has no `get_conditional_headers` call site.
- `REQ-006`: The connection-count invariant is already recorded in a test that performs the conditional-header lookup through the session connection, so the behavior the Issue describes is exercised rather than assumed; this plan re-runs that test against the required-argument signature.
- `REQ-007`: The negative construction test asserting `TypeError` when the argument is missing is added to the existing db-parameter test class in `tests/rag/ingestion/test_crawler_integration.py`; `check_test_taxonomy.py` stays Pass without a baseline entry, because `tests/rag/ingestion/` is outside the gate's classified areas and that module carries no taxonomy marker.
- `REQ-009`: `orchestrator.py`'s function-level `db.helper.SQLiteHelper` import moves to the top-level first-party block, which is the decision the dead-`E402`-suppressions plan deferred to this plan: the import is a runtime dependency used to open the session connection, `db.helper` has no edge back into `rag.ingestion`, and `tools/scan_import_graph.py` reports no cycle touching the module, so the `if TYPE_CHECKING` block that exists only for the annotation is no longer needed.
- `REQ-008`: Documentation read-back: the task mapping in docs/00_index.md for the ingestion pipeline names `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` and the task mapping for configuration names `docs/21_rag/rag_05_01-configuration-reference.md`. Neither states that a crawl holds a session connection, so there is no contradiction to reword; the error-handling reference has no row for the deleted warning, so the Issue's conditional deletion does not apply. One clause is added to the Conditional GET bullet in `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` stating the connection source and the skip.

## Implementation Target Files

**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/ingestion/http_fetcher.py` | Modify | Make `db` a required argument, delete the per-call open branch and the empty-path warning branch, and remove the instance state that only the deleted branches read. | `REQ-001`, `REQ-002` / AC-1, AC-2 | The method's three branches were read in Step 2: the empty-path warning, the session-helper read, and the per-call `with SQLiteHelper(...)` open; `_logged_empty_path` is written only by the warning branch, and `self._sqlite_timeout`, `self._sqlite_busy_timeout_ms`, and `self._rag_db_path` are read only inside `get_conditional_headers()`, so the required argument makes all three unread; the function-level import exists only to serve the deleted open, so it is deleted and the `TYPE_CHECKING` import that already provides the annotation stays. | `tests/rag/ingestion/test_crawler_integration.py` | Verified |
| `scripts/rag/ingestion/orchestrator.py` | Modify | Pass the required connection at the call site, skip the lookup when the session has no open connection, and move the deferred `db.helper.SQLiteHelper` import to the top-level first-party block. | `REQ-003`, `REQ-009` / AC-3, AC-9 | `CrawlOrchestrator.crawl_site()` is the only production caller, measured 100 opens against 1 session connection; the connection is opened at the start of the session and closed in the `finally` block, so a no-connection state can only be observed at this call site; `fetch_html()` already accepts `extra_headers=None`. Its function-level `SQLiteHelper` import is the `PLC0415` case the dead-`E402`-suppressions plan deferred to this plan, and the row resolves it by moving the import to the top block. | `tests/rag/ingestion/test_crawler_integration.py`, `tests/rag/ingestion/test_robots.py` | Verified |
| `scripts/rag/ingestion/crawler.py` | Modify | Fix the empty `(see)` citation in `_ensure_rag_db_for_http()`'s docstring; the startup guard itself is unchanged. | `REQ-004` / AC-4 | The empty `(see)` is in that method's docstring at `scripts/rag/ingestion/crawler.py:155`, not the module docstring; `_ensure_rag_db_for_http()` raises `RuntimeError` at `scripts/rag/ingestion/crawler.py:158-160` for HTTP targets with an empty `rag_db_path`, called from `crawl()` at `scripts/rag/ingestion/crawler.py:134` before any fetch. The file is coverage-omitted in `pyproject.toml`, so its guard is verified by tests rather than by a coverage percentage. | `tests/rag/ingestion/test_crawler_integration.py` | Verified |
| `tests/rag/ingestion/test_crawler_integration.py` | Modify | Pass a connection at each call site, delete the two warning-behavior tests with the branch, resolve the unlisted call and the parity case, and add the negative construction assertion; re-run the lifecycle test that already covers the lookup through the session connection. | `REQ-005`, `REQ-006`, `REQ-007` / AC-5, AC-6, AC-7 | The affected tests were read in Step 2; the class is named `TestSessionDbParameter`, not the name the Issue gives. `TestSessionConnectionLifecycle.test_headers_lookup_uses_session_connection` at `tests/rag/ingestion/test_crawler_integration.py:806` already performs the lookup through the session connection and asserts one open and one close. The guard tests at `tests/rag/ingestion/test_crawler_integration.py:614` and `tests/rag/ingestion/test_crawler_integration.py:625` survive the deletion of the two warning tests in the same class. | `tests/rag/ingestion/test_crawler_integration.py` | Verified |
| `tests/rag/ingestion/test_crawler_network_policy.py` | Read only | No change: no call site in this module reaches `get_conditional_headers()`, so the required argument cannot affect its assertions. | `REQ-005` / AC-5 | Measured at HEAD in this cycle: `grep -c get_conditional_headers tests/rag/ingestion/test_crawler_network_policy.py` is 0, while the module constructs `HttpFetcher` 13 times; its assertions cover the address-policy decision and the content-type gate on `fetch_html()`. The plan's earlier claim of two call sites on a shared fixture was invalid, so `REQ-005` names only `tests/rag/ingestion/test_crawler_integration.py`. | N/A: read-only verification, no assertion in this module reaches the changed signature | Verified |
| `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` | Modify | Add one clause to the Conditional GET bullet naming the connection source and the skip. | `REQ-008` / AC-8 | The Conditional GET bullet at `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:89` states the header read, the 304 skip-persist, and the depth-limit refetch; it never states the once-per-fetcher warning nor a per-crawl connection, so the added clause is the only place that names the connection source. Read-back found no claim to reword. | N/A: documentation read-back, no test asserts this clause | Verified |
| `docs/21_rag/rag_05_01-configuration-reference.md` | Read only | Read-back only; no text change, because the read-back found no per-crawl claim. | `REQ-008` / AC-8 | The `rag_db_path` statement is at `docs/21_rag/rag_05_01-configuration-reference.md:33`, which names the key as the SQLite path used only to read ETag/Last-Modified for Conditional GET. It does not state where the value is resolved nor that `HttpFetcher` owns its use, and it makes no per-crawl connection claim, so no sentence contradicts the change. | N/A: documentation read-back, no test asserts this row | Verified |

## Reference Files

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/10_adr/adr_01_index.md` | Confirms that no entry 021 exists, so the ADR path the Issue names does not exist; the 304 skip-persist behavior is documented only in the Conditional GET bullet of `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`, which names neither the fallback nor the warning. Read only. | `REQ-008` |
| `docs/21_rag/rag_05_04-error-handling-reference.md` | Confirms that no row exists for the once-per-fetcher warning, so the Issue's conditional deletion does not apply; the `ValueError` configuration class and its startup row stay. | `REQ-002`, `REQ-008` |
| `tests/rag/ingestion/test_crawler_config_validation.py` | Confirms that this module covers the required-key `ValueError` contract only and holds no `rag_db_path` test, so the startup-guard coverage the plan relies on is in `tests/rag/ingestion/test_crawler_integration.py`, not here. Read only; `tests/rag/ingestion/` is outside `check_test_taxonomy.py`'s classified areas. | `REQ-004`, `REQ-005`, `REQ-007` |
| `scripts/db/helper.py` | `SQLiteHelper.open()` is the connection factory the call site uses; the method must not own its lifecycle. | `REQ-001`, `REQ-003` |
| `rules/coding.md` | The dead-code rule at `rules/coding.md:99-103` keeps unused instance state subject to normal review, and the PLC0415 row at `rules/coding.md:36-38` keeps the import move a decision rather than a lint fix. Read only. | `REQ-002`, `REQ-009` |

## Acceptance Criteria

- AC-1 (`REQ-001`): `get_conditional_headers()` has one connection source, `db`, and no read of `self._rag_db_path`, `self._sqlite_timeout`, or `self._sqlite_busy_timeout_ms` inside the method. A call without the argument raises `TypeError`.
- AC-2 (`REQ-002`): `_logged_empty_path` is absent and no log line about an unconfigured `rag_db_path` is emitted from the fetch path. The error-handling reference keeps its `ValueError` row.
- AC-3 (`REQ-003`): A crawl with no session connection produces no conditional headers and calls `fetch_html()` with `extra_headers=None`, asserted at the call site. `tests/rag/ingestion/test_robots.py` carries no assertion of the skip decision: it mocks the lookup at `tests/rag/ingestion/test_robots.py:453` and asserts `fetch_html.await_args.args[4] is None` at `tests/rag/ingestion/test_robots.py:511`, which is the mocked return value, so that assertion stays green without exercising the skip.
- AC-4 (`REQ-004`): The startup guard tests pass unchanged and `_ensure_rag_db_for_http()`'s docstring has no empty `(see)` citation.
- AC-5 (`REQ-005`): `uv run pytest tests/rag -q` and `uv run pytest tests/rag/ingestion -q` pass at the current baselines of 1050 and 514 with the fixture changes applied, and `tests/rag/ingestion/test_crawler_network_policy.py` passes unchanged with no call site affected.
- AC-6 (`REQ-006`): `test_headers_lookup_uses_session_connection` passes with the required-argument signature, asserting one open and one close per crawl session and that the lookup used the session connection.
- AC-7 (`REQ-007`): The `TypeError` assertion for the missing argument passes in the db-parameter test class, and `uv run python tools/check_test_taxonomy.py` reports Pass without adding a baseline entry.
- AC-8 (`REQ-008`): The read-back results are recorded, the added clause matches the post-change code, and `check_canonical_document_prose.py` and `check_docstrings.py` pass.
- AC-9 (`REQ-009`): `uv run ruff check --select PLC0415,I scripts/rag/ingestion/orchestrator.py` reports no finding for this file, and `uv run python tools/scan_import_graph.py scripts/rag/ingestion/orchestrator.py` still reports no cycle.

## Tests

- `tests/rag/ingestion/test_crawler_integration.py` (`TestConditionalHeadersMisconfiguration`): the two empty-path tests at `tests/rag/ingestion/test_crawler_integration.py:571` and `tests/rag/ingestion/test_crawler_integration.py:593` are deleted with the branch (`REQ-002`, `REQ-005`); `test_get_conditional_headers_valid_path_no_raise` at `tests/rag/ingestion/test_crawler_integration.py:580` passes a connection and keeps asserting `{}` for a missing table; the guard tests at `tests/rag/ingestion/test_crawler_integration.py:614` and `tests/rag/ingestion/test_crawler_integration.py:625` stay green and are the only coverage of the startup decision.
- `tests/rag/ingestion/test_crawler_network_policy.py`: read only; no call site reaches the changed signature, so the network-policy assertions are unchanged (`REQ-005`).
- `tests/rag/ingestion/test_crawler_integration.py` (`TestSessionConnectionLifecycle`): re-run; `test_headers_lookup_uses_session_connection` already asserts the lookup through the session connection with one open and one close (`REQ-006`).
- `tests/rag/ingestion/test_crawler_integration.py` (`TestSessionDbParameter`): `test_db_parameter_returns_same_headers_as_per_call` at `tests/rag/ingestion/test_crawler_integration.py:664` compares the injected connection at `tests/rag/ingestion/test_crawler_integration.py:673` with a no-connection call at `tests/rag/ingestion/test_crawler_integration.py:674`, so the parity comparison cannot survive a required argument; the surviving call keeps asserting the same header values, `test_db_parameter_not_closed_by_lookup` stays green, and a negative construction test asserting `TypeError` when the argument is missing is added in the same class (`REQ-005`, `REQ-007`).
- `tests/rag/ingestion/test_robots.py`: run again to confirm the mocked-lookup assertion at `tests/rag/ingestion/test_robots.py:511` is unaffected; the skip decision is asserted by a new call-site assertion in `scripts/rag/ingestion/orchestrator.py` (`REQ-003`).

## Documentation Impact

- `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` and `docs/21_rag/rag_05_01-configuration-reference.md` are the mapped targets through `docs/00_index.md`. The read-back found no contradictory claim, so the only write is one clause naming the connection source and the skip, driven by `REQ-008`. `docs/21_rag/rag_05_04-error-handling-reference.md` needs no change because the row the Issue asks to delete does not exist.

## Assumptions

- The session connection is open for the whole crawl session, so the call site can rely on it when the guard has already accepted an HTTP target.
- `HttpFetcher` keeps `self._rag_db_path` as assignment-only state as a plan decision. `rules/coding.md` has no Unread State Data table, so the applicable rule is its dead-code rule at `rules/coding.md:99-103`, which exempts only the module-level `logger` pattern and leaves other unused names subject to normal review. After the open branch is deleted, `self._sqlite_timeout`, `self._sqlite_busy_timeout_ms`, and `self._rag_db_path` are all unread in this file, because all three reads are inside `get_conditional_headers()`. The recommendation is to keep `self._rag_db_path` as assignment-only state and delete the two unread timeout attributes; see `UNK-01`.
- The `TYPE_CHECKING` import of `SQLiteHelper` in `http_fetcher.py` stays, because the required argument keeps the annotation.
- Measured baselines at HEAD for this plan: `uv run pytest tests/rag -q` is 1050 passed, `uv run pytest tests/rag/ingestion -q` is 514 passed, `uv run mypy scripts` covers 512 source files (the Issue recorded 516), `lint-imports` keeps 10 contracts, and per-file coverage is `http_fetcher.py` 99% and `orchestrator.py` 99% with `crawler.py` coverage-omitted.
- Step 8b judgments for the five post-freeze overlap findings the tool reports for this plan at HEAD, all compatible, so the section stays `Frozen`:
  - `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` — one clause in the Conditional GET section, against the redirect-hop policy of `crawlrev010` and the user-agent headers of `crawlrev013`. Different sections of the same document; this plan adds no statement about hop policy, depth bounds, RRF `k`, or SQLite defaults.
  - `scripts/rag/ingestion/crawler.py` — one method docstring citation, against `crawlrev008`'s composition-root wiring, `crawlrev011`'s module merge, `crawlrev012`'s docstring and CLI claims, and `crawlrev013`'s user-agent copies. `crawlrev012` names the same broken `(see)` reference; whichever lands first resolves it, so the ordering is convenience, not dependency, and the two designs resolve it the same way.
  - `scripts/rag/ingestion/orchestrator.py` — one call site plus the top import block, against `crawlrev008`'s constructor argument, `crawlrev009`'s session dataclass, `crawlrev010`'s shared origin vocabulary, `crawlrev011`'s import repointing, and `crawlrev013`'s class-level copies. `crawlrev005` is archived and keeps this plan's deferred import, which is the region this row resolves.
  - `scripts/rag/ingestion/http_fetcher.py` — the method signature and the deleted branch, against `crawlrev010`'s hop policy and `crawlrev013`'s header copies; the ordering rule recorded in `Scope` is the dependency on the archived dead-config-parse-duplication plan, which freezes `HttpFetcher.__init__`'s argument list.
  - `tests/rag/ingestion/test_crawler_integration.py` — the db-parameter and lifecycle call sites, against `crawlrev009`'s session dataclass re-pinning and `crawlrev010`'s hop tests. Different regions of the same file.
  - The seven findings the plan originally recorded included `tests/rag/ingestion/test_crawler_network_policy.py`, which no other open plan targets, and the archived plans; `tools/check_plan_target_overlaps.py` reports the five findings above at HEAD. The tool named in the plan's earlier bullet, `check_plan_overlaps.py`, does not exist in `tools/`.
- Step 3a cycle findings (this cycle, HEAD `d7e99d625b023b0a8c60392fed650058afff1efb`):
  - `check_evidence_freshness.py` exits 1 on one cited issue path, reported as a changed file. It is a rename into `issues/done/` with zero content changes, so no cited claim drifted. The `Source issue` bullet was corrected to `issues/done/20261214-221006_crawlrev006_conditional-header-dead-fallback.md`, and the procedure documents generated from this plan carry the same path.
  - Re-verified against source at HEAD: `get_conditional_headers()` is defined at `scripts/rag/ingestion/http_fetcher.py:316`, `db: SQLiteHelper | None = None` at `scripts/rag/ingestion/http_fetcher.py:319`, the function-level `from db.helper import SQLiteHelper` at `scripts/rag/ingestion/http_fetcher.py:327`, the empty-path warning branch at `scripts/rag/ingestion/http_fetcher.py:329-337`, the session-connection read at `scripts/rag/ingestion/http_fetcher.py:340`, and the per-call `with SQLiteHelper(...)` open at `scripts/rag/ingestion/http_fetcher.py:343-346`. State assignments are `self._sqlite_timeout` at `scripts/rag/ingestion/http_fetcher.py:77`, `self._sqlite_busy_timeout_ms` at `scripts/rag/ingestion/http_fetcher.py:78`, `self._rag_db_path` at `scripts/rag/ingestion/http_fetcher.py:81`, and `self._logged_empty_path` at `scripts/rag/ingestion/http_fetcher.py:93`, written only inside the warning branch. The `TYPE_CHECKING` block holds `SQLiteHelper` at `scripts/rag/ingestion/http_fetcher.py:26`, so the claim that the annotation source stays is correct.
  - Corrected claim: the `Scope` dependency bullet read that only `sqlite_timeout` stays read inside `HttpFetcher`. All three config values are read only inside `get_conditional_headers()`, so `self._sqlite_timeout` becomes unread as well. The bullet now states that no config value stays read in this file.
  - Corrected claim: `tests/rag/ingestion/test_crawler_network_policy.py` was read as having two call sites on a shared fixture. Measured at HEAD it has no reference to `get_conditional_headers` at all (`grep -c` is 0), while it constructs `HttpFetcher` 13 times, so `REQ-005`, `Tests`, and the target row now treat that row as read-only verification and name only `tests/rag/ingestion/test_crawler_integration.py` as modified.
  - Corrected claim: `REQ-006` was planned as an extension of the lifecycle test. `test_headers_lookup_uses_session_connection` already exists at `tests/rag/ingestion/test_crawler_integration.py:806` and asserts the lookup through the session connection plus one open and one close, so the requirement is already satisfied and the step is a re-run against the required-argument signature.
  - Corrected claim: `AC-3` read as though `tests/rag/ingestion/test_robots.py` asserted `extra_headers=None`. That module mocks the lookup at `tests/rag/ingestion/test_robots.py:453` and asserts `fetch_html.await_args.args[4] is None` at `tests/rag/ingestion/test_robots.py:511`, which is the mocked return value rather than the skip decision, so AC-3 needs a call-site assertion instead.
  - Corrected claim: the plan placed the startup-guard coverage in `tests/rag/ingestion/test_crawler_config_validation.py`, which asserts only the required-key `ValueError` contract and never names `rag_db_path`; `pyproject.toml`'s required-key list does not include it. The guard tests are `test_crawl_raises_on_empty_rag_db_for_http` at `tests/rag/ingestion/test_crawler_integration.py:614` and `test_crawl_empty_path_ok_for_file_targets_only` at `tests/rag/ingestion/test_crawler_integration.py:625`, inside `TestConditionalHeadersMisconfiguration`, the same class whose two warning tests are deleted. The target row's Related Tests was corrected.
  - Corrected claim: the parity case `test_db_parameter_returns_same_headers_as_per_call` at `tests/rag/ingestion/test_crawler_integration.py:664` was recorded as unchanged. Its no-connection half at `tests/rag/ingestion/test_crawler_integration.py:674` cannot survive a required argument, so the surviving call sites that need a connection are `tests/rag/ingestion/test_crawler_integration.py:589` and `tests/rag/ingestion/test_crawler_integration.py:673`.
  - Corrected claim: `docs/10_adr/ADR-0021-conditional-etag-skip-persist.md` does not exist and `docs/10_adr/adr_01_index.md` has no entry 021, so the Reference Files row was replaced by the index. The 304 skip-persist behavior is documented at `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:89`, and that bullet never states the once-per-fetcher warning, so the target row's evidence wording was corrected. `docs/08_reference/01_development_workflow.md`, which the Issue cites for the marker rule, does not exist either; the governing rule is `tools/check_test_taxonomy.py`'s scope, whose classified areas are `tests/agent` and `tests/shared` only, confirmed at HEAD with no findings.
  - Corrected claim: the plan read that `check_canonical_document_prose.py` reports `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` as a canonical document. Measured at HEAD the tool reports nothing: it flags unregistered canonical claims only, and the pipeline doc is not registered in `config/documentation_canonical_sources.toml`. The constraint is that the added clause must not assert canonical authority.
  - Re-verified: `PLC0415` is intentionally excluded at `pyproject.toml:114` and `rules/coding.md:36-38`; `tools/scan_import_graph.py scripts/rag/ingestion/orchestrator.py` prints fan-in 1, fan-out 8, and no cycles touching the module, and `uv run ruff check --select PLC0415 scripts/rag/ingestion/orchestrator.py` reports one finding today at `scripts/rag/ingestion/orchestrator.py:122`, which the move to the top block resolves. `crawler.py` is coverage-omitted at `pyproject.toml:175`. Bare shorthand citations were expanded to full paths.
  - Structural correction in this cycle: `### Execution Status` had eight rows while `## Implementation steps` has five entries, so the table was rewritten as one row per step entry per `templates/plan.md`. Phases 2, 3, and 4 modify cited `File Path` values and are mapped to the documents generated this cycle; Phase 1 records a read-back and Phase 5 runs gates only, so both stay `Pending` and are reported as unmapped.
  - Structural correction in this cycle: `docs/21_rag/rag_05_01-configuration-reference.md` was recorded as `Modify` in `Implementation Target Files` and `Affected areas` while the row's own reason and Phase 1 make it read-back only, so both now read `Read only`. No Implementation step modifies this file, reported as `Plan Gap: no Implementation step modifies docs/21_rag/rag_05_01-configuration-reference.md`.
  - Formatting correction in this cycle: the `### Release units` unit name was written with backticks around `db`, while `tools/append_plan_work_items.py` compares a document's `**Release unit**` value with the Plan's declared name after stripping backticks only from the document side, so the pass refused with `names unit ... not declared in Release units`. The Plan's unit name is now plain text, which is the shape every other plan uses, and the generated documents name it without backticks.
  - `tools/shorthand_check.py` reports two findings for this plan, `pyproject.toml:114` and `pyproject.toml:175`. Both are full repository-root paths already; the tool's heuristic resolves a shorthand citation through the file's directory, so a repository-root file has no directory to map and is reported as a false positive. No plan change is needed.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether `self._sqlite_timeout` and `self._sqlite_busy_timeout_ms` should be deleted from `HttpFetcher.__init__` or kept because the frozen constructor shape names them. | The frozen row of the dead-config-parse-duplication plan lists them as named arguments, and `SQLiteHelper` uses its own default when no value is passed. | Recommendation: land this plan after that plan and delete the two unread attributes, keeping the constructor's network-policy inputs; if the effective-value case is still required, it belongs at the connection-open point in `scripts/rag/ingestion/orchestrator.py`, where the session connection is opened. | False |
| UNK-02 | Whether `crawler.py`'s empty `(see)` citation should be restored to an issue id. | No issue or plan in the repository records the guard under the id the docstring implies. | Recommendation: delete the empty reference and keep the commit `03a307158` attribution; do not invent an id. | False |
| UNK-03 | Whether the added documentation clause is wanted, since the read-back found no contradiction and the Issue's deletion clause is conditional. | The Issue's conditional deletion does not apply, and its connection-count request is already satisfied as a test, so only the recommendation remains. | Recommendation: add the one clause in `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` and leave the configuration reference unchanged. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/ingestion/http_fetcher.py` | Modify | Medium: the fetch path is shared by every HTTP crawl and the signature change breaks callers (testmon reported it). | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/orchestrator.py` | Modify | Medium: the only production call site, shared by every crawl session. | 0 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/crawler.py` | Modify | Low: one method docstring citation, no behavior change. | 1 | High (93% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_crawler_integration.py` | Modify | Low: test-only, the affected classes are scoped to the fetcher. | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_crawler_network_policy.py` | Read only | None at HEAD: no call site reaches the changed signature. | 2 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` | Modify | Low: one clause in an existing bullet. | 1 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_05_01-configuration-reference.md` | Read only | None at HEAD: read-back only, no text change; the plan has no step that modifies this file. | 5 | High (100% single author) | not applicable (rsynced) |

## Design

- One owner per decision: `crawler.py` owns the configuration decision and raises the startup error; `CrawlOrchestrator.crawl_site()` owns the connection decision for the session; `get_conditional_headers()` owns only the header lookup and receives a connection it does not manage.
- Deleting the fallback removes a guard that protects against a state the already-validated path rules out. `crawl_site()` is reachable from `crawl()` only after the guard, so the guard's scope matches the method's reachability.
- The no-connection case becomes a caller decision expressed by skipping the lookup, which is the shape `fetch_html()` already supports through `extra_headers=None`, so no new behavior is introduced in the fetch path.
- `Optional` typing is not used for `db`: a required argument cannot be `None`, and `rules/coding.md`'s `Optional` rule requires a reason for optionality that this method no longer has.
- The connection lifecycle stays in `CrawlOrchestrator.crawl_site()`, matching the existing test that asserts one open and one close per session and the existing test that performs the lookup through that connection.

## Implementation steps

1. **Phase 1: Preparation / Verification**
   - [ ] Confirm the read-back results against `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`, `docs/21_rag/rag_05_01-configuration-reference.md`, and `docs/21_rag/rag_05_04-error-handling-reference.md` before writing (`REQ-008`; documentation rows from Implementation Target Files).
2. **Phase 2: Core Logic Implementation**
   - [ ] Make `db` required, delete the empty-path warning branch, `_logged_empty_path`, and the instance state the deleted branches read (`REQ-001`, `REQ-002`; `scripts/rag/ingestion/http_fetcher.py`).
   - [ ] Skip the lookup when the session has no open connection, pass the required connection at the call site, and move the deferred `db.helper.SQLiteHelper` import to the top-level first-party block (`REQ-003`, `REQ-009`; `scripts/rag/ingestion/orchestrator.py`).
   - [ ] Remove the empty `(see)` citation from `_ensure_rag_db_for_http()`'s docstring (`REQ-004`; `scripts/rag/ingestion/crawler.py`).
3. **Phase 3: Tests**
   - [ ] Pass a connection at each affected call site in `tests/rag/ingestion/test_crawler_integration.py`, including the unlisted call and the parity case whose no-connection half cannot survive (`REQ-005`). `tests/rag/ingestion/test_crawler_network_policy.py` is read only: it has no call site, so this plan changes nothing there.
   - [ ] Re-run the lifecycle test that already performs the lookup through the session connection against the required-argument signature (`REQ-006`; `tests/rag/ingestion/test_crawler_integration.py`).
   - [ ] Add the negative assertion for the missing argument to the existing db-parameter test class (`REQ-007`; `tests/rag/ingestion/test_crawler_integration.py`).
4. **Phase 4: Documentation**
   - [ ] Add one clause to the Conditional GET bullet, only if the read-back keeps the recommendation (`REQ-008`; `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`).
5. **Phase 5: Deployment & Verification**
   - [ ] Run `uv run pytest tests/rag/ingestion -q`, `uv run mypy scripts`, `uv run ruff check`, `uv run bandit -c pyproject.toml -r scripts`, `uv run python tools/check_docstrings.py`, `uv run python tools/check_test_taxonomy.py`, and `uv run python tools/check_canonical_document_prose.py`; confirm `deploy.sh` needs no change because the changed source files are rsynced (`REQ-002`, `REQ-005`, `REQ-007`, `REQ-008`; changed rows from Implementation Target Files).

### Release units
**Unit**: the required db argument and its test fixtures | **Phases**: 2, 3 | **Reason**: Phase 2 makes `db` required, which fails every existing call site until Phase 3's fixture updates land, so neither phase passes validation on its own. Phase 1, Phase 4, and Phase 5 are validation-only or text-only and can be checked on their own.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/http_fetcher.py` | Read-back of the method's branches after the change plus the existing conditional-header tests | `uv run ruff check scripts/rag/ingestion/http_fetcher.py`, `uv run mypy scripts`, `uv run pytest tests/rag/ingestion -q` | No `PLC0415` or `E402` finding; no `Optional` annotation on `db`; suite green at the 514 baseline |
| `scripts/rag/ingestion/orchestrator.py` | Call-site read-back plus the existing mocked-lookup assertion in `tests/rag/ingestion/test_robots.py`, and a new call-site assertion for the skip decision | same pair, plus `uv run pytest tests/rag/ingestion/test_robots.py -q` | Skip path asserted by the new assertion; the mocked assertion stays green; suite green |
| `scripts/rag/ingestion/crawler.py` | Docstring gate plus the existing guard tests in `tests/rag/ingestion/test_crawler_integration.py`, read only | `uv run python tools/check_docstrings.py`, `uv run pytest tests/rag/ingestion/test_crawler_integration.py -q` | No new docstring violation; `RuntimeError` tests still pass |
| `tests/rag/ingestion/test_crawler_integration.py` | Deleted warning tests, the surviving call sites, the resolved parity case, and the already-existing lifecycle test re-run against the required-argument signature | `uv run pytest tests/rag/ingestion/test_crawler_integration.py -q`, `uv run python tools/check_test_taxonomy.py` | New assertion for `TypeError` passes; lifecycle test green; no baseline entry needed |
| `tests/rag/ingestion/test_crawler_network_policy.py` | Read-only confirmation that no call site reaches the changed signature | `uv run pytest tests/rag/ingestion/test_crawler_network_policy.py -q` | Suite green with no change |
| Documentation rows | Canonical prose gate on the changed doc | `uv run python tools/check_canonical_document_prose.py` | Pass; the added clause stays in the Conditional GET section and asserts no canonical authority |
| Whole package | Static security gate and the repo validation gates | `uv run bandit -c pyproject.toml -r scripts`, `uv run python tools/run_validation_gates.py` | Pass on the changed files; `deploy.sh` needs no change because source files are rsynced |

## Risks
- **Risk**: a caller that constructs `HttpFetcher` outside `WebCrawler` loses the only signal that `rag_db_path` is unconfigured → **Mitigation**: the startup decision stays in `crawler.py`; outside it the required argument fails loudly at the call, which is the intended contract. Recommend a separate issue if direct construction outside the crawl needs a documented error class.
- **Risk**: `self._sqlite_timeout` and `self._sqlite_busy_timeout_ms` become unread in this file while `rules/coding.md` has no Unread State Data table to consult, so a dead-code pass can flag them → **Mitigation**: delete the two attributes or read them at the connection-open point in `scripts/rag/ingestion/orchestrator.py`; `rules/coding.md`'s dead-code rule at `rules/coding.md:99-103` covers module-level names, not instance state, so the choice is recorded in `UNK-01`.
- **Risk**: the parity test loses its comparison, so the session-versus-per-call equivalence the Issue recorded is no longer asserted → **Mitigation**: the equivalence cannot exist once the per-call open is deleted; the surviving assertion is that the injected connection returns the seeded headers.
- **Risk**: the lifecycle test could count an open that the fixture itself creates → **Mitigation**: count only connections opened through `SQLiteHelper` during the crawl, using the same fixture the existing test uses.
- **Risk**: the plan lands before the dead-config-parse-duplication plan and reopens a frozen constructor row → **Mitigation**: recorded as an ordering dependency in `Scope`; this plan lands after that plan's `HttpFetcher` row.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Documentation read-back of the three mapped documentation files before writing | Pending | — | — | Not mapped to a generated procedure document: this step records a read-back and modifies no file, so `code-implementation` or a person carries it out |
| 2 | Core logic: required `db` and the deleted branches in `scripts/rag/ingestion/http_fetcher.py`, the call-site skip and the import move in `scripts/rag/ingestion/orchestrator.py`, the docstring citation in `scripts/rag/ingestion/crawler.py` | In Progress | — | — | Rewritten in this cycle as one row per Implementation step entry; the table previously had eight rows, one per target file plus two plan-level steps, which did not match the five phase entries |
| 3 | Tests in `tests/rag/ingestion/test_crawler_integration.py`; `tests/rag/ingestion/test_crawler_network_policy.py` is read only | In Progress | — | — |  |
| 4 | One clause in the Conditional GET bullet of `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` | In Progress | — | — |  |
| 5 | Full validation sequence and deployment hand-off | Pending | — | — | Not mapped to a generated procedure document: this step runs gates only. `docs/21_rag/rag_05_01-configuration-reference.md` is read-back only, so no Implementation step modifies it |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261216-234635_01_scripts_rag_ingestion_http_fetcher.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261216-234635_02_scripts_rag_ingestion_orchestrator.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261216-234635_03_scripts_rag_ingestion_crawler.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261216-234635_04_tests_rag_ingestion_test_crawler_integration.py.md | 3 | Procedure | Pending | — | — |
| implementations/20261216-234635_05_tests_rag_ingestion_test_crawler_network_policy.py.md | 3 | Procedure | Pending | — | — |
| implementations/20261216-234635_06_docs_21_rag_rag_02_02_ingestion_pipeline-crawler.md.md | 1,4 | Procedure | Pending | — | — |
| implementations/20261216-234635_07_docs_21_rag_rag_05_01-configuration-reference.md.md | 1 | Procedure | Pending | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/done/20261214-221006_crawlrev006_conditional-header-dead-fallback.md`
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
| REQ-001 | Required Changes; the three branches inside `get_conditional_headers()` in `scripts/rag/ingestion/http_fetcher.py` were read in Step 2 | `scripts/rag/ingestion/http_fetcher.py` | 2 | AC-1, AC-2 | `tests/rag/ingestion/test_crawler_integration.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes; keeping `self._rag_db_path` as assignment-only state is a plan decision recorded in `Assumptions`, because `rules/coding.md` has no Unread State Data table and its dead-code rule at `rules/coding.md:99-103` exempts only the module-level `logger` pattern; the `ValueError` row of the error-handling reference was read in Step 2 | `scripts/rag/ingestion/http_fetcher.py` | 2 | AC-1, AC-2 | `tests/rag/ingestion/test_crawler_integration.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes; the call site in `scripts/rag/ingestion/orchestrator.py`, the session connection lifecycle, and `fetch_html()`'s `extra_headers=None` handling were read in Step 2 | `scripts/rag/ingestion/orchestrator.py` | 2 | AC-3, AC-9 | `tests/rag/ingestion/test_crawler_integration.py`, `tests/rag/ingestion/test_robots.py` | Confirmed by repository evidence |
| REQ-009 | Constraints plus the deferral the dead-`E402`-suppressions plan records for `scripts/rag/ingestion/orchestrator.py`; `tools/scan_import_graph.py` on that file reports no cycle touching the module and `db.helper` has no edge back into `rag.ingestion`, checked in Step 2 | `scripts/rag/ingestion/orchestrator.py` | 2 | AC-3, AC-9 | `tests/rag/ingestion/test_crawler_integration.py`, `tests/rag/ingestion/test_robots.py` | Confirmed by repository evidence |
| REQ-004 | Required Changes; the empty `(see)` citation in `_ensure_rag_db_for_http()`'s docstring at `scripts/rag/ingestion/crawler.py:155` and its `RuntimeError` raise were read in Step 2, and the commit attribution `03a307158` was confirmed with git show | `scripts/rag/ingestion/crawler.py` | 2 | AC-4 | `tests/rag/ingestion/test_crawler_integration.py` | Confirmed by repository evidence |
| REQ-005 | Required Changes; Step 2 measured the drifts: the class is `TestSessionDbParameter` in `tests/rag/ingestion/test_crawler_integration.py`, the unlisted call `test_get_conditional_headers_valid_path_no_raise`, and the parity case whose no-connection half cannot survive; `tests/rag/ingestion/test_crawler_network_policy.py` has no call site, so this plan changes nothing there | `tests/rag/ingestion/test_crawler_integration.py` | 3 | AC-5, AC-6, AC-7 | `tests/rag/ingestion/test_crawler_integration.py` | Confirmed by repository evidence |
| REQ-006 | Required Changes; `TestSessionConnectionLifecycle.test_headers_lookup_uses_session_connection` in `tests/rag/ingestion/test_crawler_integration.py` was read in Step 2 and already performs the lookup through the session connection, so this plan re-runs it rather than extending it | `tests/rag/ingestion/test_crawler_integration.py` | 3 | AC-5, AC-6, AC-7 | `tests/rag/ingestion/test_crawler_integration.py` | Confirmed by repository evidence |
| REQ-007 | Constraints; the taxonomy gate classifies only tests/agent and tests/shared, and the module in `tests/rag/ingestion/test_crawler_integration.py` carries no taxonomy marker, which was read in Step 2 | `tests/rag/ingestion/test_crawler_integration.py` | 3 | AC-5, AC-6, AC-7 | `tests/rag/ingestion/test_crawler_integration.py` | Confirmed by repository evidence |
| REQ-005 | Required Changes; read-only verification that `tests/rag/ingestion/test_crawler_network_policy.py` has no `get_conditional_headers` call site, so the plan's earlier two-call-site claim is invalid and the row needs no change | `tests/rag/ingestion/test_crawler_network_policy.py` | 3 | AC-5 | N/A: read-only verification, no assertion in this module reaches the changed signature | Confirmed by repository evidence |
| REQ-008 | Required Changes; Step 2 read the task mappings for the ingestion pipeline and configuration, `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` and `docs/21_rag/rag_05_01-configuration-reference.md`, and found no per-crawl connection claim and no row for the once-per-fetcher warning in the error-handling reference | `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` | 1, 4 | AC-8 | N/A: documentation read-back, no test asserts this clause | Derived from confirmed evidence |
| REQ-008 | Required Changes; Step 2 read the task mappings for the ingestion pipeline and configuration, `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` and `docs/21_rag/rag_05_01-configuration-reference.md`, and found no per-crawl connection claim and no row for the once-per-fetcher warning in the error-handling reference | `docs/21_rag/rag_05_01-configuration-reference.md` | 1 | AC-8 | N/A: documentation read-back, no test asserts this row | Derived from confirmed evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261216-234635 -->
