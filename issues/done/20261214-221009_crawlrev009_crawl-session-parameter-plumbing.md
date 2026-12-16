# The crawl loop threads ten to twelve arguments through three functions for state one crawl owns

## Priority
Medium

## Summary
`CrawlOrchestrator` runs one crawl by passing the same per-crawl values by hand:
`_drain_queue_to_tasks` takes 10 parameters (`orchestrator.py:203-215`), `_process_crawl_url_async` takes
12 (`:245-259`), and `_discover_links_of_unchanged_page` takes 7 (`:330-339`), and eight of those values
are the same set - queue, visited set, client, semaphore, session connection, budget, origin, robots
cache. The module already models one of them as a per-crawl object (`_CrawlBudget`, `:53-59`). Model the
rest the same way: one crawl-session object built in `crawl_site` and read by the loop.

## Background
The per-crawl state is created as locals in `crawl_site` (`orchestrator.py:103-127`):
`sem` (`:103`), `queue` (`:104`), `visited` (`:105`), `pending` (`:106`), `budget` (`:107-110`), the
`session_db` connection (`:119-127`), and `origin` (`:131-133`). From there it is passed by hand:

```
203  def _drain_queue_to_tasks(self, queue, visited, start_url, hint_lang, client, sem,
                               session_db, budget, origin, robots_cache) -> set[asyncio.Task]:
227      self._process_crawl_url_async(...)          # the same values, re-listed
245  async def _process_crawl_url_async(self, url, depth, start_url, hint_lang, queue, client,
         sem, session_db, budget, visited, origin, robots_cache) -> None:
287      await self._discover_links_of_unchanged_page(url, depth, start_url, queue, client, origin, robots_cache)
330  async def _discover_links_of_unchanged_page(self, url, depth, start_url, queue, client,
         origin, robots_cache) -> None:
```

The overlap: `queue`, `visited`, `budget`, `session_db`, `origin`, `robots_cache`, `client`, `sem`,
`start_url`, and `hint_lang` each appear in two or three signatures. Only `url`, `depth`, and
`start_url` are genuinely per-URL arguments.

Positional-order risk is real here: `_drain_queue_to_tasks` orders them `..., session_db, budget, origin,
robots_cache` (`:211-214`) while `_process_crawl_url_async` orders the same group `..., session_db,
budget, visited, origin, robots_cache` (`:254-258`) - `visited` sits in a different slot in the two
signatures, so the two call sites cannot be copied from each other.

The values are not read-only: `budget.persisted` is incremented in `_process_crawl_url_async` (`:326`),
`visited` is mutated in `_drain_queue_to_tasks` (`:224`) and again at `:327`, and `queue` receives new
entries through `LinkDiscovery.enqueue_links` (`:328`, `link_discovery.py:61`). So three functions share
mutable state that has no named owner - `_CrawlBudget` is the only piece of that state that is a type.

Annotations are inconsistent for the same object: `queue: asyncio.Queue` at `:205` and `:251` (bare),
`queue: asyncio.Queue[tuple[str, int]]` at `:335`. The bare form loses the `(url, depth)` contract that
`004` and `006` both depend on when reasoning about what the queue can contain.

The state is also what makes the loop unbounded-safe: `budget.max_scheduled` stops the dequeue
(`:221-222`), `budget.max_persist` stops the loop (`:141-146`), `visited` stops re-fetching (`:220`), and
`sem` bounds concurrency. Four of the loop's safety bounds therefore have no single place in the code
where a reviewer can see them together.

## Problem
- Adding one per-crawl value means editing three signatures and two call sites, and every such edit is a
  positional re-ordering of a 10-12 argument list - the exact shape where a silent swap is easiest to
  make and hardest to see. `visited`'s different slot in the two signatures shows the hazard is not
  hypothetical.
- The mutable shared state has no owner: a reader cannot tell whether `budget` or `visited` is per-URL,
  per-host, or per-crawl, and only `budget` is even expressible as a type. That is why `004`'s depth-bound
  argument ("no queued depth exceeds `max_depth`") has to be reconstructed rather than read.
- Bare `asyncio.Queue` annotations at `:205` and `:251` mean mypy cannot check that only
  `(url, depth)` pairs enter the queue, so a future enqueue of a different tuple shape would be a runtime
  unpacking error in `_drain_queue_to_tasks` (`:219`).
- Safety bounds are scattered across locals in `crawl_site` and guards in the helpers, so the loop's
  termination guarantees (persist cap, schedule cap, visited dedup, depth bound) are visible only by
  reading 200 lines.
- Test doubles must reconstruct all of it: `tests/rag/ingestion/test_robots.py:428-454` builds a full
  orchestrator with mocked fetcher/persister just to exercise one guard, and
  `tests/rag/ingestion/test_crawler_integration.py` constructs complete config dicts for the same reason.

## Reason for Change
- `issues/20261214-221008_crawlrev008_robots-cache-plumbing.md` and this issue share the same carriers:
  `robots_cache` is one of the threaded values, and whichever issue lands first should state whether the
  answer is a session object or constructor injection - the two must not both add a parameter.
- `issues/20261214-221006_crawlrev006_conditional-header-dead-fallback.md` shows what an unowned
  per-crawl value costs: `session_db` may be `None` or not depending on a key parsed in three modules, and
  `get_conditional_headers` grew a fallback to cover both.
- `issues/20261214-221003_crawlrev003_crawler-config-parse-duplication.md` produces the input for this
  object: a per-crawl session built from config is only expressible once config arrives as values rather
  than as a dict.
- `_CrawlBudget` (`:53-59`, introduced by raging009 for the scheduling bound) is the repository's own
  precedent for "per-crawl state gets a dataclass".

## Implementation Intent
- Option A (recommended) - one crawl-session object: add a dataclass (for example `_CrawlSession`) that
  holds `queue`, `visited`, `budget`, `origin`, `sem`, `session_db`, and the resolved config values
  already in `crawl_site`, with the typed queue (`asyncio.Queue[tuple[str, int]]`). `_drain_queue_to_tasks`
  and `_process_crawl_url_async` then take `(session, url, depth)` plus what is genuinely per-URL, and
  `_discover_links_of_unchanged_page` takes `(session, url, depth)`.
- Keep `start_url` and `hint_lang` where they are used rather than putting them in the session if the
  only users are `LinkDiscovery.enqueue_links` and the language resolver call - the goal is to stop
  re-listing the same group, not to collect everything.
- Option B - constructor injection: with `003`'s explicit-value constructors, move the values that never
  change during a crawl (`sem`? no - it is per-crawl; `origin`? no - it is derived from the start URL)
  and instead inject the ones that are crawl-independent, leaving only `queue`/`visited`/`budget` as
  locals. This option reduces the argument lists without introducing a new type.
- Under either option, annotate the queue consistently as `asyncio.Queue[tuple[str, int]]` at every
  signature.
- Do not merge this with the robots-cache decision twice: if `008` injects the cache into the
  orchestrator, the session object should hold a reference to it, not re-pass it.

## Target Files or Areas
- `scripts/rag/ingestion/orchestrator.py` (`:53-59`, `:103-201`, `:203-243`, `:245-328`, `:330-352`)
- `scripts/rag/ingestion/link_discovery.py` (`:44-61`, the queue consumer)
- `tests/rag/ingestion/test_robots.py` (`:413-513`), `tests/rag/ingestion/test_crawler_integration.py`
- `tests/rag/ingestion/test_crawler_retry_boundary.py`

## Required Changes
- No orchestrator helper takes more than about five parameters, and no per-crawl value appears in three
  signatures.
- Every `asyncio.Queue` annotation in the module carries its item type.
- `_CrawlBudget` stays (or is absorbed into the session object with its fields preserved), and the loop's
  four bounds - persist cap, schedule cap, visited dedup, depth bound - are readable in one place.
- `crawl_site` keeps ownership of opening and closing the session connection (`:119-127`) on every exit
  path; that must remain visible in one function.

## Constraints
- Behavior-preserving: the BFS order, the `asyncio FIRST_COMPLETED` loop (`:148-166`), the
  `2 * max_pages` scheduling bound (`SCHEDULED_BUDGET_MULTIPLIER`, `:49`, a recorded value that must not
  be re-litigated), and the persisted-count semantics (`budget.persisted` incremented only after a
  successful save at `:326`) must not change.
- The session connection lifecycle is pinned: one `SQLiteHelper(...).open(reuse_connection=True,
  row_factory=True)` per `crawl_site` and a close on every exit path
  (`orchestrator.py:119-127`; `tests/rag/ingestion/test_crawler_integration.py`
  `TestSessionConnectionLifecycle`). A session dataclass must not become a context-managed connection
  holder without re-verifying those tests.
- Task creation must keep passing per-URL values into `asyncio.create_task` (`:227-239`); a shared
  mutable session object read by many concurrent tasks is safe only for the operations that are safe
  today (`Queue`, `set.add`, the budget counter) - state that explicitly in the session object's docstring.
- Do not change `LinkDiscovery.enqueue_links`'s signature (`link_discovery.py:44-52`) in this issue; it is
  the boundary where the queue contract is exercised by
  `tests/rag/ingestion/test_crawler_retry_boundary.py:287-310`.
- Constructor-signature changes are limited to the crawler components, consistent with
  `issues/20261214-221003_crawlrev003_crawler-config-parse-duplication.md`.

## Acceptance Criteria
- `rg -n "asyncio.Queue\\)" scripts/rag/ingestion/orchestrator.py` returns no hit (every annotation is
  parameterized), and the longest parameter list in the module is materially shorter than 12.
- `uv run mypy scripts` is green at 516 files (2026-12-14 baseline) and now reports the queue item type at
  the enqueue and dequeue sites.
- `uv run pytest tests/rag/ingestion -q` is green, and `uv run pytest tests/rag -q` matches 1050 passed.
- A reviewer can name the four loop bounds from a single function or class body.

## Testing Expectations
- Characterization first: pin the BFS bounds with tests that do not depend on argument shape -
  `test_crawler_integration.py:450-468` (`test_bfs_processes_shallower_depths_first`) and the budget/stop
  cases (`BFS stop: scheduled=%d persisted=%d max_pages=%d` logging) must pass unmodified across the
  refactor.
- Add one test for the queue contract: enqueue a non-`(str, int)` item through a helper and confirm mypy
  (or a runtime assertion in the dequeue path) rejects it. The point of the change is the typed contract,
  so it has to be observable.
- Add one test that the budget is shared, not copied: assert that after a crawl that persists N pages,
  the session object's counter reads N - this is the mutation-sharing behavior that today is only
  implied by `_CrawlBudget` being passed by reference.
- Mutation check: swap two arguments at the `:227-239` task-creation site before the refactor and confirm
  the suite fails; if a swap goes unnoticed, the tests are not positional-safe, which is the argument for
  named fields.

## Documentation Impact
- `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`: the BFS description (concurrency bound,
  scheduling headroom, visited dedup) stays accurate; confirm it still matches after the bounds are named
  in one place.
- `docs/21_rag/rag_05_01-configuration-reference.md:36`: the `max_pages` row describes both the persisted
  cap and the `2 * max_pages` scheduling cap; confirm the wording matches where those live after the
  change.
- No new document.

## Out of Scope
- Config parsing and component constructor shapes - `issues/20261214-221003_crawlrev003_crawler-config-parse-duplication.md`.
- Whether `robots_cache` is a constructor collaborator or a session field - `issues/20261214-221008_crawlrev008_robots-cache-plumbing.md`.
- The `max_depth` bound owner and its operators - `issues/20261214-221004_crawlrev004_max-depth-bound-owners.md`.
- The conditional-header connection contract - `issues/20261214-221006_crawlrev006_conditional-header-dead-fallback.md`.
- The persisted/scheduled budget multipliers and the capacity-gate keys.

## Dependencies
- Should land after `issues/20261214-221003_crawlrev003_crawler-config-parse-duplication.md`: the session
  object's fields come from the values that issue decides how components receive.
- Interlocks with `issues/20261214-221008_crawlrev008_robots-cache-plumbing.md` on the same carriers;
  coordinate the direction, do not duplicate the parameter removal.
- `issues/20261214-221004_crawlrev004_max-depth-bound-owners.md` and
  `issues/20261214-221006_crawlrev006_conditional-header-dead-fallback.md` both read this state; landing
  this issue first gives them one place to state their invariants.

## Unresolved Questions
- 不明: is `hint_lang` per-crawl or per-URL? `crawl_site` receives one `hint_lang` per start URL
  (`orchestrator.py:101`), while `crawler.py:135-141` calls it once per target with that target's own
  hint - so a multi-target crawl has one session per target, not one per run. Whether a session object
  should be per `crawl_site` call or per crawler run is not decided anywhere.
- 不明: should the session object own the SQLite connection (and its close), or must `crawl_site` keep the
  `try/finally` so the close stays visible? `006`'s options depend on the answer.
- 不明: is `visited` intended to dedup across redirect final URLs only, or also across normalized
  variants? `:220` and `:327` add different values (`url` at dequeue, `final_url` after save), which is
  why a redirect can be visited once but enqueued again through another link. No document states the
  intended dedup key.
- 不明: is there a planned second consumer of the crawl-session state (for example a resumable crawl or a
  crawl report), which would justify a named object now? Nothing under `scripts/` consumes it today.

## AI Implementation Instruction
Introduce the session dataclass without changing any call site first - build it in `crawl_site` and pass
it as one extra argument - so the suite stays green at that step. Then delete arguments one at a time from
`_process_crawl_url_async` (12 to fewest), running `uv run pytest tests/rag/ingestion -q` after each, then
`_drain_queue_to_tasks`, then `_discover_links_of_unchanged_page`. Do not reorder arguments instead of
removing them: a reorder hides which value a helper actually needs. If `008` has already landed, reuse its
injected robots cache rather than adding a session field for it.

## Traceability
- **Workflow phase**: `python-code-review` (scripts/rag/ingestion crawler review) -> `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-221009
- **Related target files**: `scripts/rag/ingestion/orchestrator.py`, `scripts/rag/ingestion/link_discovery.py`, `tests/rag/ingestion/test_crawler_integration.py`, `tests/rag/ingestion/test_robots.py`, `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`
