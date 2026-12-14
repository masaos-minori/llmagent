# The robots policy is enforced at three sites with three preconditions, and the cache reaches the orchestrator through a private attribute

## Priority
Medium

## Summary
`RobotsCache` is constructed in `crawler.py:104`, handed only to `LinkDiscovery` (`:105-110`), and then
recovered inside `CrawlOrchestrator.crawl_site` by `getattr(self._link_discovery, "_robots_cache", None)`
(`orchestrator.py:135`) before being threaded as an explicit argument through five more signatures. The
policy itself is enforced in three places with different preconditions: an enqueue-time check that never
loads a host (`link_discovery.py:78-81`), a fetch-time check that does load it (`orchestrator.py:269-275`),
and a hop-time check that never loads it (`http_fetcher.py:266-267`). Give the orchestrator the cache as a
collaborator it is given, and state each enforcement site's precondition in one place.

## Background
Construction and wiring (verified 2026-12-14):

```
crawler.py:104      robots_cache = RobotsCache(self._USER_AGENT) if self._respect_robots else None
crawler.py:105-110  LinkDiscovery(..., robots_cache=robots_cache)          # the only injection
orchestrator.py:135 robots_cache = getattr(self._link_discovery, "_robots_cache", None)
orchestrator.py:137 await robots_cache.fetch_host(origin, client)          # start host
```

`LinkDiscovery` stores it as `self._robots_cache` (`link_discovery.py:42`) and `CrawlOrchestrator`
never receives it as a constructor input - `orchestrator.py:75-99` takes `http_fetcher`,
`link_discovery`, `persister`, and the config dict. The `getattr` with a `None` default is the only way
the orchestrator can find the collaborator its own composition root created.

From there the value is passed by hand through the crawl loop:

| Carrier | Signature |
|---|---|
| `orchestrator.py:214` | `_drain_queue(..., robots_cache: RobotsCache \| None)` |
| `orchestrator.py:239` | passed again when a fetch task is created |
| `orchestrator.py:166` | passed from the crawl loop |
| `orchestrator.py:258` | `_process_crawl_url_async(..., robots_cache: RobotsCache \| None)` |
| `orchestrator.py:338` | `_discover_links_of_unchanged_page(..., robots_cache: RobotsCache \| None)` |
| `http_fetcher.py:101` | `fetch_html(..., robots_cache: RobotsCache \| None = None)` |
| `http_fetcher.py:233` | `_hop_policy(..., robots_cache: RobotsCache \| None = None)` |

The three enforcement sites and what each one assumes:

| Site | Check | Does it load the host's parser first? |
|---|---|---|
| `link_discovery.py:78-81` | `if self._robots_cache is not None and not self._robots_cache.is_allowed(next_url)` | No - enqueue-time only |
| `orchestrator.py:269-275` | `await robots_cache.ensure_host(url_origin, client)` then `if not robots_cache.is_allowed(url)` | Yes |
| `http_fetcher.py:266-267` | `if robots_cache is not None and not robots_cache.is_allowed(url)` | No - hop path never calls `ensure_host` |

`is_allowed` answers `True` when a host has no cached parser (`robots.py:112-117`), so sites 1 and 3 are
allow-by-default by construction. That is safe at enqueue time only because site 2 re-checks every URL
before its request; it is not safe on a hop, which is the behavior question already filed at
`issues/20261214-221001_crawlrev001_cross-host-hop-policy.md`.

`docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:90` documents this shape as intended - "a disallowed
URL is refused at fetch time, before any request for it, with a distinct log; enqueue-time filtering
remains as a pre-filter" - so the redundancy of site 1 is a recorded decision, not an accident. What the
documentation does not record is the private-attribute retrieval or the number of carriers.

Tests pin the wiring and each site:

- `tests/rag/ingestion/test_robots.py:514-553` (`TestCrawlerWiring`): `test_respect_robots_false_injects_none`,
  `test_respect_robots_true_injects_cache`, `test_respect_robots_unset_defaults_none`, and `:549`
  `assert cache._user_agent == WebCrawler._USER_AGENT`.
- `tests/rag/ingestion/test_robots.py:313-363` (`TestLinkDiscoveryRobots`): the enqueue pre-filter,
  including `test_none_cache_preserves_behavior`.
- `tests/rag/ingestion/test_robots.py:366-411` (`TestOrchestratorEagerFetch`): the start-host eager
  fetch, reached through the private attribute - `:400` does `disc._robots_cache.fetch_host = spy_fetch`.
- `tests/rag/ingestion/test_robots.py:413-513` (`TestOrchestratorRobotsGuard`): `test_start_url_disallowed_is_never_requested`,
  `test_external_host_robots_ensured_once_before_url`, `test_policy_off_takes_no_robots_action`.
- `tests/rag/ingestion/test_robots.py:50-63`: `test_is_allowed_unknown_host_returns_true` pins the
  allow-by-default answer.

The mechanism is opt-in and off by default (`config/crawler.toml:76` `respect_robots = false`, recorded
as a decision at `docs/21_rag/rag_05_01-configuration-reference.md:37`), yet the seven carriers of
`robots_cache: RobotsCache | None` are in every crawl's signature chain whether the policy is on or off.

Naming: production calls `fetch_host` once (`orchestrator.py:137`) and `ensure_host` once
(`orchestrator.py:272`) in the same method family, while all of `tests/rag/ingestion/test_robots.py`
`TestRobotsCache` exercises `fetch_host` (`:64-142`, `:303-311`). `fetch_host` is a one-line delegate
to `ensure_host` (`robots.py:109-110`), a delegation shape settled by ragrev014 and recorded in the
module docstring (`robots.py:8-11`); this issue does not re-open it, only which name a call site uses.

## Problem
- `orchestrator.py:135` is a private-attribute read across a collaborator boundary, guarded by a
  `getattr` default so it cannot fail loudly. If `LinkDiscovery.__init__` renames `_robots_cache`, or
  the orchestrator is constructed with a `LinkDiscovery` that was built without a cache, the start-host
  eager fetch silently becomes a no-op and the crawl proceeds with allow-by-default answers - the exact
  failure the eager fetch exists to prevent (`docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:90`,
  "eagerly for the start host").
- Three enforcement sites with three different preconditions, only one of which loads the parser, make
  `is_allowed`'s contract unreadable at the call site: the same call is authoritative at
  `orchestrator.py:273` and vacuous at `http_fetcher.py:266` and `link_discovery.py:78`. The vacuity is
  the root of the hop-policy finding in `001`.
- Five threaded parameters carry one collaborator through the loop, so every new crawl-stage function
  must remember to add `robots_cache` to its signature - the same class of plumb duplication already
  filed for the crawl session (`009`).
- The eager-start-host fetch is reachable only through the composition in `crawl_site`; a caller that
  uses `CrawlOrchestrator` with a `LinkDiscovery` built elsewhere (which the tests at
  `tests/rag/ingestion/test_robots.py:428-454` do) depends on the private attribute continuing to exist.
- Two names for the same operation are live in production code (`fetch_host` at `orchestrator.py:137`,
  `ensure_host` at `:272`), which invites a future call site to pick the wrong one for the wrong reason.

## Reason for Change
- `issues/20261214-221001_crawlrev001_cross-host-hop-policy.md` cannot be resolved without deciding
  which site owns the robots decision for a hop: the fix it needs (loading the hop host's parser) lands
  in one of these three sites, and picking the site is this issue's job.
- `issues/20261214-221009_crawlrev009_crawl-session-parameter-plumbing.md` proposes one object for the
  per-crawl state; `robots_cache` is one of the values that object should carry instead of being passed
  five times, so the two issues must be decided in the same direction.
- Cross-module private-attribute access is the same boundary violation this review has filed elsewhere
  (`issues/20261214-174010_mcpsrvrev010_replace-dedup-getattr.md`); here it is done through a
  `getattr` default, which hides the violation from mypy as well as from a reader.

## Implementation Intent
- Give `CrawlOrchestrator` the cache as a constructor input (`crawler.py:104` already has the value and
  already constructs both objects), delete the `getattr` at `orchestrator.py:135`, and let the eager
  start-host fetch depend on a named, typed collaborator.
- Reduce the carriers to the calls that need them: with a constructor field, `robots_cache` no longer has
  to appear in `_drain_queue` (`:214`), `_process_crawl_url_async` (`:258`), or
  `_discover_links_of_unchanged_page` (`:338`) - the orchestrator's own loop can read `self._robots_cache`.
- Keep the `HttpFetcher` parameters only if the fetch path genuinely needs the cache per call; if the
  fetcher is built per crawl (`crawler.py:102`), the cache can equally be a `HttpFetcher` constructor
  field, which removes the last two carriers (`http_fetcher.py:101`, `:233`). Decide this together with
  `009`, not twice.
- Write the precondition of each enforcement site into `robots.py`'s module docstring (or a short comment
  above each call): which sites may answer allow-by-default, and which site guarantees the parser is
  loaded first. `is_allowed`'s docstring does not exist today (`robots.py:112-117`).
- Add `is_allowed`'s missing docstring in the same change; it is the method all three sites consult and
  it is the only public method in the module with no docstring.

## Target Files or Areas
- `scripts/rag/ingestion/orchestrator.py` (`:75-99`, `:135-137`, `:166`, `:214`, `:239`, `:258`, `:265-275`, `:338`)
- `scripts/rag/ingestion/crawler.py` (`:104-110`)
- `scripts/rag/ingestion/link_discovery.py` (`:37`, `:42`, `:78-81`)
- `scripts/rag/ingestion/http_fetcher.py` (`:101`, `:178`, `:233`, `:266-267`)
- `scripts/rag/ingestion/robots.py` (`:50-63`, `:112-117`)
- `tests/rag/ingestion/test_robots.py` (`:366-411`, `:413-513`, `:514-553`)

## Required Changes
- `rg -n "getattr\\(" scripts/rag/ingestion/orchestrator.py` returns no hit, and no module reads another
  module's leading-underscore attribute.
- `rg -c "robots_cache" scripts/rag/ingestion/orchestrator.py` drops materially from today's count, or a
  comment states why each remaining carrier is per-call rather than per-collaborator.
- `is_allowed` has a docstring that states the allow-by-default rule and which caller is responsible for
  loading the parser first.
- The eager start-host fetch either runs from an injected collaborator or is removed with a documented
  reason; it cannot continue to depend on an attribute lookup with a `None` fallback.

## Constraints
- Do not change the outcome table (`robots.py:65-107`, `:157-177`) or the fail-closed rows: 200 parses,
  404/other 4xx allow all, 401/403/5xx/transport error/malformed body disallow all. Those rows are
  recorded at `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:90` and
  `docs/21_rag/rag_05_01-configuration-reference.md:37` and are asserted by
  `tests/rag/ingestion/test_robots.py:78-142`.
- Do not remove `fetch_host` or change its signature - the delegation to `ensure_host` is the landed
  ragrev014 decision (`robots.py:8-11`).
- Do not pass the configured `allowed_private_hosts` to `RobotsCache` in this change: keeping the empty
  default there is documented as intentional (`docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:90`,
  `docs/21_rag/rag_05_01-configuration-reference.md:34`), and changing it is a security-posture decision.
- Keep the enqueue pre-filter (`link_discovery.py:78-81`) unless `001`'s decision moves it; it is a
  documented design element (`docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:90`).
- Keep `respect_robots` opt-in and its `false` default; do not enable it while reshaping the wiring.
- `tests/rag/ingestion/test_robots.py:400` currently patches through the private attribute
  (`disc._robots_cache.fetch_host = spy_fetch`); when the injection changes, update the seam rather than
  deleting the assertion it makes ("fetch called before the loop when a cache is present").

## Acceptance Criteria
- `rg -n "getattr\\(" scripts/rag/ingestion` reports no hit.
- `rg -n "_robots_cache" scripts/rag/ingestion/orchestrator.py` reports either no hit (constructor field
  named differently) or only reads of the orchestrator's own field, never another object's.
- `uv run pytest tests/rag/ingestion/test_robots.py -q` is green with the wiring tests
  (`TestCrawlerWiring`, `TestOrchestratorEagerFetch`) still asserting the eager start-host fetch happens
  before the BFS loop.
- `uv run mypy scripts` is green at 516 files (2026-12-14 baseline), and `uv run pytest tests/rag -q`
  matches 1050 passed.

## Testing Expectations
- Add one test that the old wiring could not express: constructing `CrawlOrchestrator` with a
  `LinkDiscovery` built without a cache and `respect_robots` on must fail loudly (or log a distinct
  message), instead of silently skipping the eager fetch. That test is the regression guard for the
  `getattr` default.
- Keep `test_robots.py:413-513` (`TestOrchestratorRobotsGuard`) unchanged in substance: the observable
  behavior (refusal before request, one `ensure_host` per host, no robots action when the policy is off)
  is the contract being preserved.
- Mutation check: with the new injection, delete the eager fetch call at `orchestrator.py:136-137` and
  confirm `TestOrchestratorEagerFetch` fails; if it passes, the test does not actually pin the eager
  fetch.
- Run `uv run pytest tests/rag/ingestion -q` after each signature change rather than batching: the
  carrier parameters are used by enough call sites that a batched edit hides which one broke.

## Documentation Impact
- `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:90`: confirm the sentence about eager start-host
  loading and per-host lazy loading still describes where the code does it after the injection change.
- `docs/21_rag/rag_05_03-logging.md`: the distinct "robots disallowed" log
  (`orchestrator.py:274`) and the "refused destination" log (`robots.py:85-87`) keep their names; if a
  new loud failure is added (missing cache with the policy on), it needs a row there.
- `docs/21_rag/rag_05_01-configuration-reference.md:34,37`: unchanged, but re-read to confirm the
  allowlist-ownership statement still matches the code.

## Out of Scope
- Whether a cross-host redirect hop must load the hop host's `robots.txt` before `is_allowed` is
  consulted - `issues/20261214-221001_crawlrev001_cross-host-hop-policy.md` decides the rule; this issue
  only decides who carries the cache.
- Consolidating `_REDIRECT_STATUS` / `_MAX_ROBOTS_HOPS` with the page-fetch copies and the three hop-URL
  normalizations - `issues/20261214-221010_crawlrev010_hop-constants-normalization-duplication.md`.
- The crawl-session state object itself (queue, visited set, budget, connection) -
  `issues/20261214-221009_crawlrev009_crawl-session-parameter-plumbing.md`.
- Giving `RobotsCache` the configured allowlist (a documented fail-closed design choice).

## Dependencies
- Should land after `issues/20261214-221003_crawlrev003_crawler-config-parse-duplication.md`, because
  constructor injection of a config-derived value is easier once components receive values rather than
  the config dict.
- Interlocks with `issues/20261214-221009_crawlrev009_crawl-session-parameter-plumbing.md`: the same
  five carriers are in both issues' scope, so whichever lands first should state the direction the other
  follows.
- Sets up `issues/20261214-221001_crawlrev001_cross-host-hop-policy.md`'s implementation site (which of
  the three enforcement points gets the hop-time coverage).

## Unresolved Questions
- 不明: is `LinkDiscovery` meant to own the robots cache (with the orchestrator reading it), or is the
  cache a crawl-level collaborator both receive? The composition root passes it to one object only, which
  is why `orchestrator.py:135` exists at all.
- 不明: is the enqueue pre-filter still wanted once fetch-time enforcement exists? It is documented as
  intended, but it costs a `can_fetch` call per link and can only answer allow-by-default for hosts that
  are not loaded yet.
- 不明: should `HttpFetcher` hold the cache as a constructor field, given it is already constructed per
  crawl at `crawler.py:102`? The per-call parameter shape suggests the fetcher was meant to stay
  policy-free; no document states that intent.
- 不明: which name should new call sites use - `ensure_host` or `fetch_host`? Production uses both, and
  the test suite exercises almost exclusively the alias, which keeps the alias load-bearing in practice
  even though it is documented as a delegator.

## AI Implementation Instruction
Add the constructor parameter to `CrawlOrchestrator` first and pass it from `crawler.py`, then delete the
`getattr` line and run `uv run pytest tests/rag/ingestion/test_robots.py -q`: `TestOrchestratorEagerFetch`
and `TestOrchestratorRobotsGuard` are the tests that tell you whether the injection is wired correctly.
Only after those are green, remove the carrier parameters one function at a time, running the same file
after each. Do not change any robots outcome-table code in this issue; if a change there looks necessary,
stop and file it under `001` instead.

## Traceability
- **Workflow phase**: `python-code-review` (scripts/rag/ingestion crawler review) -> `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-221008
- **Related target files**: `scripts/rag/ingestion/orchestrator.py`, `scripts/rag/ingestion/crawler.py`, `scripts/rag/ingestion/link_discovery.py`, `scripts/rag/ingestion/http_fetcher.py`, `scripts/rag/ingestion/robots.py`, `tests/rag/ingestion/test_robots.py`, `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`
