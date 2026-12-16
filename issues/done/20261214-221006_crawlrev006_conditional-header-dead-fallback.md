# `get_conditional_headers` opens its own database connection on a path production never takes

## Priority
Medium

## Summary
`HttpFetcher.get_conditional_headers` (`http_fetcher.py:316-365`) carries two fallbacks that no
production call can reach: the `db=None` per-call connection open (`:339-349`), and the
empty-`rag_db_path` warning path (`:329-337`) with its `_logged_empty_path` dedupe flag
(`:92-93`). The only production caller (`orchestrator.py:279-281`) always passes a session
connection, and the state that would make `rag_db_path` empty is rejected at startup by
`WebCrawler._ensure_rag_db_for_http` (`crawler.py:146-163`). Both fallbacks are exercised only by
tests that bypass the facade. Make the session connection a required input, and state what remains
as defensive.

## Background
The function has three shapes stacked on top of each other:

```
316  def get_conditional_headers(self, url: str, db: SQLiteHelper | None = None) -> dict[str, str]:
329      if not self._rag_db_path:                      # branch 1: warn once, return {}
338      query = "SELECT etag, last_modified FROM documents WHERE url = ?"
340      if db is not None:                             # branch 2: reuse the session connection
342          rows = db.fetchall(query, (url,))
343      else:                                          # branch 3: open a connection per call
344          with SQLiteHelper(db_path=self._rag_db_path, ...).open(row_factory=True) as local_db:
349              rows = local_db.fetchall(query, (url,))
```

Branch 1 needs its own state: `_logged_empty_path` (`:92-93`, "Guards against logging the
empty-path warning on every fetch when `rag_db_path` is misconfigured") and a function-level
`from db.helper import SQLiteHelper` at `:328` that exists to serve branch 3.

Reachability, verified 2026-12-14:

- The only production call site is `orchestrator.py:279-281`:
  `self._http_fetcher.get_conditional_headers(url, db=session_db)`. `session_db` is built at
  `orchestrator.py:119-127` from the same `rag_db_path` the fetcher holds - and it is `None` only
  when `self._rag_db_path` (`orchestrator.py:94`) is falsy, which is exactly branch 1's condition.
  So in a production crawl either branch 1 runs (no connection exists) or branch 2 runs (a session
  connection exists); branch 3 never runs.
- Branch 1 is also unreachable in a production HTTP crawl: `crawler.py:134` calls
  `_ensure_rag_db_for_http`, which raises `RuntimeError` naming the config file when any target is
  `http(s)` and `rag_db_path` is empty (`:158-163`). `file://` targets never call
  `get_conditional_headers` at all (the `file://` branch at `crawler.py:138-139` goes to
  `crawl_file`).
- Both fallbacks are reachable only by calling the components directly, which the tests do:
  `tests/rag/ingestion/test_crawler_integration.py:571-577`
  (`test_get_conditional_headers_empty_path_returns_empty`), `:593-604`
  (`test_get_conditional_headers_empty_path_warning_deduped`, which calls the method twice and
  asserts one warning), and `:665-680` (`test_db_parameter_returns_same_headers_as_per_call`, which
  asserts `with_db == without_db`, i.e. asserts branch 3 still works).
- `tests/rag/ingestion/test_robots.py:453` replaces the method with a `MagicMock`, and
  `tests/rag/ingestion/test_crawler_integration.py:164` patches it wholesale, so no crawler-level
  test depends on branch 3.

The `rag_db_path` key itself is read three times with three independent empty-string defaults:
`crawler.py:95`, `orchestrator.py:94`, `http_fetcher.py:81` - all `config.get("rag_db_path", "")`.
That is the config duplication recorded in
`issues/20261214-221003_crawlrev003_crawler-config-parse-duplication.md`; the reason it matters here
is that the same value is the precondition of three different behaviors in three modules.

One more consequence of this shape: the `SELECT etag, last_modified FROM documents WHERE url = ?` at
`:338` is a fifth stored-freshness read in the RAG pipeline, and it is keyed by `url` while the four
reads catalogued in `issues/20261214-215047_ingestrev003_freshness-query-duplication.md`
(`document_manager.py:68-71`, `:90-93`; `etag_manager.py:133-135`, `:156-163`) are keyed by `doc_id`.
That issue's inventory does not list it, and its shared-owner question was left open.

## Problem
- Branch 3 opens and closes a SQLite connection per URL for a call path nothing in production takes.
  The crawl004 change that introduced the session connection (`orchestrator.py:119-127`, one
  connection per `crawl_site`, closed on every exit path) kept the old path "unchanged" - its own
  docstring says so at `:326` - so the codebase now has two connection lifetimes for one query and
  only one of them is used.
- The parameter default `db: SQLiteHelper | None = None` makes the omission look legal, so a new call
  site written tomorrow can silently choose the per-call-open path, and mypy will not object.
- Two mechanisms guard one condition (`rag_db_path` empty) with different severities: `RuntimeError`
  at startup (`crawler.py:160-163`) and a once-per-fetcher `logger.warning` (`http_fetcher.py:330-336`).
  An operator who sees the warning is looking at a state the facade claims is impossible, and the
  docstring of the guard even loses its citation: `crawler.py:155` ends with "(see)." - an empty
  reference.
- `_logged_empty_path` is mutable state whose only observable effect (warning deduplication) is
  pinned by a test of a path production refuses, so the test protects a defense rather than a
  behavior.
- The url-keyed freshness read sits outside the freshness-read inventory the ingestion batch
  consolidated, so a future change to the freshness schema will be made against four statements and
  silently miss this one.

## Reason for Change
- `issues/20261214-215047_ingestrev003_freshness-query-duplication.md` consolidated four freshness
  reads and left "which module owns the shared freshness read" open; this file's fifth read has to be
  in that decision, otherwise the consolidation lands with one reader still outside it.
- `issues/20261214-221003_crawlrev003_crawler-config-parse-duplication.md` explains why the dead path
  exists at all: `rag_db_path` is parsed independently in the module that checks it and the module
  that opens the connection, so a defensive fallback looked necessary. With one authoritative read it
  is not.
- The dead-defensive-path pattern is what this review batch has been filing elsewhere
  (`issues/20261214-215046_ingestrev002_etagmanager-update-unreachable.md`,
  `issues/20261214-215052_ingestrev008_unreachable-defensive-paths.md`); this is the crawler-side
  instance.

## Implementation Intent
- Option A (recommended) - make the session connection the contract: change the signature to
  `get_conditional_headers(self, url: str, db: SQLiteHelper) -> dict[str, str]`, delete branch 3
  (`:339-349`) and the function-level `from db.helper import SQLiteHelper` at `:328`, and keep the
  `if TYPE_CHECKING` import at `:25-26` that already provides the annotation. Update
  `orchestrator.py:279-281` to pass the session connection (it already does) and make the call site
  the only caller.
- Under Option A, decide branch 1 explicitly rather than leaving it half-defensive: either
  (A1) keep it and document it as the guard for direct `crawl_site` callers who pass no
  `rag_db_path` - keeping `_logged_empty_path` and its dedupe test - or (A2) delete it and let an
  empty path fail the same way the facade already fails it (`RuntimeError` naming `crawler.toml`),
  deleting `_logged_empty_path`, its comment, and `test_get_conditional_headers_empty_path_*`.
  A1 is the smaller change; A2 is the smaller code.
- Option B - keep all three branches and make the record honest: add a comment above `:339` stating
  which caller reaches it today (tests only), and a test that asserts the production path raises
  before reaching branch 3, so the fallback is declared rather than assumed.
- Do not change the query (`:338`) or switch it to a `doc_id` key in this change; that is the open
  question of `issues/20261214-215047_ingestrev003_freshness-query-duplication.md`.

## Target Files or Areas
- `scripts/rag/ingestion/http_fetcher.py` (`:81`, `:92-93`, `:316-356`, `:25-26`)
- `scripts/rag/ingestion/orchestrator.py` (`:119-127`, `:279-281`)
- `scripts/rag/ingestion/crawler.py` (`:95`, `:146-163`) - comment and docstring accuracy only
- `tests/rag/ingestion/test_crawler_integration.py` (`:560-720`, `TestConditionalHeadersDbParameter`)
- `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` (`:89`), `docs/21_rag/rag_05_01-configuration-reference.md` (`:33`)

## Required Changes
- Exactly one connection lifetime serves the conditional-header read: `rg -n "SQLiteHelper" scripts/rag/ingestion/http_fetcher.py` shows a
  `TYPE_CHECKING` import and no runtime `with SQLiteHelper(...)` open, or a comment naming the caller
  that reaches the open path.
- `get_conditional_headers`'s docstring states who supplies the connection and what happens when no
  rag database is configured - one stated contract, not two fallbacks.
- The guard at `crawler.py:150-155` keeps its `RuntimeError`, and its docstring's "(see)" citation is
  either filled in with the issue that created it or removed (the broken reference belongs to
  `issues/20261214-221012_crawlrev012_crawler-docstring-cli-claims.md` if that issue is taken first).
- `db` is a required argument, so omitting it is a type error rather than a silent fallback.

## Constraints
- Preserve the session-connection lifecycle exactly as `orchestrator.py:119-127` implements it: one
  `SQLiteHelper(...).open(reuse_connection=True, row_factory=True)` per `crawl_site`, closed on every
  exit path. `tests/rag/ingestion/test_crawler_integration.py`
  (`TestSessionConnectionLifecycle`, and `test_db_parameter_not_closed_by_lookup` at `:682-695`) pins
  "passing a session helper must leave the connection open"; that test must stay green.
- Keep the error absorption behavior of `:350-356` (`sqlite3.OperationalError`, `sqlite3.DatabaseError`,
  `ValueError` -> `logger.debug` + `{}`): a missing `documents` table must not abort a crawl. The
  absorption is tested at `:697-715` (`test_db_parameter_query_error_absorbed`).
- Do not re-open the settled ETag decisions: `ETagManager._is_stale_update`'s exception-type handling
  and `ETagManager.update`'s stale-log shape are recorded outcomes (`issues/done/` etagexc01,
  raging008); this issue changes only the crawler-side read.
- Do not add a new config key or change `config/crawler.toml`'s `rag_db_path` value.
- No `scripts/db/` file changes: `db.helper.SQLiteHelper` is used as-is.

## Acceptance Criteria
- `rg -n "db: SQLiteHelper \| None = None" scripts/rag/ingestion` returns no hit, or returns one hit
  with a comment naming the production caller that passes `None`.
- `uv run mypy scripts` is green at the same file count (516 files, 2026-12-14 baseline) with the
  required-parameter signature; a call site that forgets `db=` fails statically.
- `uv run pytest tests/rag/ingestion -q` is green, and the deleted tests (if Option A2 is taken) are
  replaced by one test that asserts `WebCrawler` raises `RuntimeError` for an HTTP target with an
  empty `rag_db_path` - the guard that already makes the fallback unreachable.
- `uv run pytest tests/rag -q` matches the 1050 passed baseline.

## Testing Expectations
- Update `TestConditionalHeadersDbParameter` (`tests/rag/ingestion/test_crawler_integration.py:640-720`)
  to the new signature: keep the seeded-helper fixture (`:643-663`) and the "not closed by lookup" and
  "query error absorbed" cases unchanged; the parity case `test_db_parameter_returns_same_headers_as_per_call`
  (`:665-680`) either becomes a single-path test or is deleted together with branch 3, and that deletion
  is the visible marker that a path was removed rather than renamed.
- Add the negative test that documents the real guard: constructing `WebCrawler` with
  `rag_db_path = ""` and an `http(s)` target raises `RuntimeError` before any request. Extend
  `tests/rag/ingestion/test_crawler_config_validation.py`, which already asserts the facade's
  validation behavior (`:53`).
- Mutation check: after Option A, restore branch 3 (re-add the `with SQLiteHelper(...)` block) and
  confirm nothing in the suite fails - if nothing fails, add a test that counts connections per
  crawl (the crawl currently opens exactly one) so the single-connection invariant is actually pinned.

## Documentation Impact
- `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:89` (Conditional GET bullet) and
  `docs/21_rag/rag_05_01-configuration-reference.md:33`: confirm they describe one session
  connection per crawl and do not imply a per-URL lookup. The configuration reference already says
  `rag_db_path` is "the SQLite path used only to read ETag/Last-Modified for Conditional GET"; that
  stays true.
- `docs/21_rag/rag_05_04-error-handling-reference.md`: if the once-per-fetcher empty-path warning is
  documented as a distinct log class and Option A2 removes it, delete that row in the same change.

## Out of Scope
- Which module owns the stored-freshness read, and whether it should be keyed by `url` or `doc_id` -
  `issues/20261214-215047_ingestrev003_freshness-query-duplication.md`.
- `document_manager.py`, `document_store.py`, `etag_manager.py` - the ingestion batch's allocation.
- The `rag_db_path` parse duplication itself - `issues/20261214-221003_crawlrev003_crawler-config-parse-duplication.md`.
- The `file://` predicate duplication in the crawler (`crawler.py:138-139`,
  `crawl_persister.py:82`), already filed at
  `issues/20261214-215048_ingestrev004_file-url-predicate-sites.md`.

## Dependencies
- Should land after `issues/20261214-221003_crawlrev003_crawler-config-parse-duplication.md`, which
  decides whether `HttpFetcher` receives `rag_db_path` as an explicit value; the required-parameter
  form is easier once the value has one owner.
- Feeds `issues/20261214-221009_crawlrev009_crawl-session-parameter-plumbing.md`: if the crawl session
  (queue, visited set, budget, connection) becomes one object, this function's `db` argument is part
  of what that object carries.
- Pairs with `issues/20261214-215047_ingestrev003_freshness-query-duplication.md` for the freshness-read
  inventory; neither can close the "shared owner" question alone.

## Unresolved Questions
- 不明: is `db=None` kept because a caller outside this repository (a script, an MCP tool, a manual
  crawl) is expected to call `get_conditional_headers` without a session? Nothing under `scripts/` or
  `tests/` does today except the parity test.
- 不明: should an empty `rag_db_path` with HTTP targets stay a startup `RuntimeError`, or is a degraded
  crawl without conditional GET (re-fetch everything) the intended behavior? The facade currently
  refuses the degraded mode, while the fetcher is still written to support it.
- 不明: should the crawler's freshness read join the ingestion-side freshness owner, given it keys on
  `url` while the ingestion reads key on `doc_id`? A single owner needs one key convention, and the
  `documents` schema is not in this batch's scope.
- 不明: what did the empty "(see)" citation at `crawler.py:155` originally point to? It is the only
  remaining trace of why the startup guard was added, and it names nothing.

## AI Implementation Instruction
Change the signature first, then run `uv run pytest tests/rag/ingestion -q`: the failing tests are the
inventory of every place that assumed the fallback. Delete branch 3 and the function-level `SQLiteHelper`
import second, then re-run. Take A1 or A2 explicitly and write which one in the commit message. Do not
touch `fetch_html`'s hop policy (`:229-268`) in the same change - it belongs to
`issues/20261214-221001_crawlrev001_cross-host-hop-policy.md` - and do not edit the SQL statement at
`:338`.

## Traceability
- **Workflow phase**: `python-code-review` (scripts/rag/ingestion crawler review) -> `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-221006
- **Related target files**: `scripts/rag/ingestion/http_fetcher.py`, `scripts/rag/ingestion/orchestrator.py`, `scripts/rag/ingestion/crawler.py`, `tests/rag/ingestion/test_crawler_integration.py`, `tests/rag/ingestion/test_crawler_config_validation.py`, `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`, `docs/21_rag/rag_05_01-configuration-reference.md`
