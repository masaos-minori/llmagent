# Cross-host redirect hops bypass the same-origin policy and the robots check the code claims to run

## Priority
High

## Summary
`HttpFetcher._hop_policy` applies the same-origin rule only when the hop target has the
start host, so a redirect to a *different* public host is followed even with
`skip_external = true`, and the robots check on that hop is vacuous because the hop host's
parser was never fetched. The persisted page is then stored under that cross-host final URL.
The behavior contradicts `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:92`, which lists
"cross-origin" among the refused hops. Decide the intended hop policy in one place, implement
it there, and pin it with tests.

## Background
The crawler disables automatic redirects (`orchestrator.py:113-117`,
`follow_redirects=False`) and resolves each hop itself in `HttpFetcher.fetch_html`
(`http_fetcher.py:122-189`). The gate for following a hop is `_hop_policy`
(`http_fetcher.py:229-268`):

- `:252-254` calls `redirect_allowed(origin, url)` **only when** `url_host == origin_host`.
  A hop to any other host skips that call entirely.
- `crawler_utils.redirect_allowed` (`crawler_utils.py:121-138`) is the function that refuses a
  different host (`:133-134`), so for a cross-host hop the only code that can refuse the hop is
  the address policy `resolve_and_classify` (`:256-265`, public-address or allowlist test) and
  the robots test at `:266-267`.
- `RobotsCache.is_allowed` (`robots.py:112-117`) returns `True` when the host has no cached
  parser. `ensure_host` is called only from `_process_crawl_url_async` for the URL *before*
  the hop (`orchestrator.py:269-275`) and from `crawl_site` for the start host
  (`:135-137`). Nothing calls `ensure_host` for a hop host, so `is_allowed` on a cross-host hop
  answers from an empty cache.
- The accepted hop is then persisted under its own URL: `orchestrator.py:294-327`
  (`final_url = result.final_url`, `self._persister.save_http(final_url, ...)`,
  `visited.add(final_url)`), and `LinkDiscovery` filters only the links found on that page,
  not the page itself.

`skip_external` is never an input to the fetch path: it is read at `crawler.py:92` and passed
only to `LinkDiscovery` (`:105-110`), where it gates outbound links
(`link_discovery.py:118-120`). `config/crawler.toml:76` sets `skip_external = true`.

Documentation states the opposite of the code
(`docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:92`):

> `fetch_html` follows redirects hop by hop, allowing only the start host (plus a single
> http-to-https upgrade) when `skip_external` is on and otherwise requiring every non-start host
> to resolve to a public address. A refused hop (cross-origin, loopback, link-local, reserved,
> multicast, unspecified, or a downgrade) is logged distinctly and enqueues nothing.

and, for robots coverage (`:90`), that `robots.txt` is fetched "lazily via `ensure_host()`
before any other host's first page request". A cross-host hop is exactly a first page request to
another host, and it is not covered.

Existing tests do not cover the case. `tests/rag/ingestion/test_crawler_redirects.py:193-240`
parametrizes the refused-hop cases as loopback, metadata address, RFC1918, named loopback, and
an https-to-http downgrade - every one of them is refused by the address policy or by the
same-host downgrade rule, not by origin. `tests/rag/ingestion/test_crawler_network_policy.py:223-243`
covers a cross-host hop that resolves privately. No test hands a public cross-host target to a
crawl with `skip_external = true`.

## Problem
- One documented policy (`skip_external`) has effect on links but not on redirects, so the
  crawler's cross-origin behavior depends on which path a page arrived by: an outbound link is
  refused, a redirect to the same URL is followed.
- The robots gate is silently weakened by the same shape: the check runs, returns allow, and
  gives the impression that the hop host's rules were respected (`http_fetcher.py:266-267`),
  while `robots.py:115-116` answers from an empty cache.
- A cross-host redirect stores a document under a URL whose host was never checked against
  `robots.txt` and never tested against `skip_external`, and that URL then feeds the chunk and
  ingest stages.
- Because the docs and the code disagree, the next change to either will be judged against the
  wrong reference. This is the kind of divergence `rules/coding.md`-level review is supposed to
  catch before it becomes a security assumption.

## Reason for Change
- This is the only finding in the crawler allocation where a documented safety boundary is not
  implemented; the other crawler issues in this batch (`002`-`012`) are duplication and dead-code
  cleanups that do not change behavior.
- The hop policy is already the subject of a landed change (`issues/done/` ragrem008, recorded in
  `http_fetcher.py:103-116` and `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:91`), which
  closed the same-host bypass for the address policy but left the origin comparison reachable
  only on the same-host branch.
- The fix is a precondition for `issues/20261214-221010_crawlrev010_hop-constants-normalization-duplication.md`:
  that issue consolidates the two hop loops, and consolidating them is only safe once the allowed
  hop set is decided.

## Implementation Intent
- Decide the intended rule first. Two coherent options:
  - Option A - honor `skip_external` on hops: give `HttpFetcher` the same-origin input
    (a constructor argument alongside `_allowlist` and `_max_body_bytes`, `http_fetcher.py:74-93`)
    and in `_hop_policy` require `same_origin(url, origin)` (or the single http-to-https upgrade
    `redirect_allowed` already permits) whenever the host differs, refusing the hop with the
    existing distinct `refused redirect hop` log (`:181`).
  - Option B - keep the behavior and make it explicit: state in the config comment, the code
    docstring, and `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:92` that `skip_external`
    gates links only, that cross-host hops are permitted subject to the address policy, and add
    the robots coverage the docs already promise by calling `ensure_host` for the hop host before
    the hop request in `_hop_policy`.
- Either way, make the robots check non-vacuous on a hop: the hop host's parser must be loaded
  before `is_allowed` is consulted, or the call must be removed and the coverage documented as
  "page-request only".
- Keep the refusal outcome shape unchanged: `FetchFailed()` plus the distinct log, nothing
  persisted, nothing enqueued (`orchestrator.py:291-293`).

## Target Files or Areas
- `scripts/rag/ingestion/http_fetcher.py` (`_hop_policy`, `fetch_html`, `__init__`)
- `scripts/rag/ingestion/crawler.py` (wiring of `skip_external` if Option A is chosen)
- `scripts/rag/ingestion/robots.py` (`ensure_host` coverage for hop hosts)
- `scripts/rag/ingestion/orchestrator.py` (origin anchor, `:129-137`)
- `tests/rag/ingestion/test_crawler_redirects.py`, `tests/rag/ingestion/test_crawler_network_policy.py`
- `config/crawler.toml` (`skip_external` comment), `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`

## Required Changes
- The set of hops the crawler will follow is decided by one function, and that function's
  docstring states the rule the tests assert.
- `redirect_allowed` is either used for every hop or documented as same-host-only, with the
  cross-host decision named explicitly at the call site.
- A hop that the policy refuses is logged with a reason that names the refused rule
  (`same-host downgrade refused`, `non-public destination`, `robots denied`, plus a new distinct
  reason if Option A adds one).
- `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:90-92` describe the rule the code
  implements, including whether `skip_external` covers redirects.

## Constraints
- Do not change the address policy itself (`crawler_utils.resolve_and_classify`,
  `crawler_utils.py:171-206`) or the pinning mechanism (`pinned_url`, `:209-219`); the
  rebinding-guard behavior is pinned by `tests/rag/ingestion/test_crawler_network_policy.py:246-281`
  and by ADR-level fail-closed policy in `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:91`.
- Do not change `RobotsCache`'s default empty allowlist: `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:90`
  and `docs/21_rag/rag_05_01-configuration-reference.md:34` record it as an accepted design
  decision, and `issues/done/` ragrev014 fixed the delegation shape of `fetch_host`.
- Keep `_MAX_REDIRECT_HOPS` (`http_fetcher.py:36`) and the existing hop-loop bound behavior;
  constant consolidation belongs to
  `issues/20261214-221010_crawlrev010_hop-constants-normalization-duplication.md`.
- Refusal must stay fail-closed: no persist, no enqueue, no request to a refused hop target.

## Acceptance Criteria
- `rg -n "redirect_allowed" scripts/rag/ingestion` shows the call either inside the
  cross-host branch of `_hop_policy` (Option A) or a docstring that states it is same-host-only
  (Option B); the call site and the stated scope agree.
- A test exists that follows a public cross-host redirect with `skip_external = true` and asserts
  the chosen outcome (refused, or followed-and-persisted), and a test exists that asserts
  `ensure_host` ran for the hop host when robots enforcement is on.
- `rg -n "cross-origin" docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` reads consistently
  with the new test names.
- `uv run pytest tests/rag/ingestion -q` stays green, and the new tests fail against the
  pre-change implementation.

## Testing Expectations
- Add to `tests/rag/ingestion/test_crawler_redirects.py`: a `pytest.param` case for a public
  cross-host target (start `https://example.com/start`, target `https://other.example/page`) in
  the existing parametrized refusal table if Option A is chosen, or a named test asserting the
  follow-and-persist behavior if Option B is chosen. Reuse the existing `stub_dns` fixture and
  the path-based `respx` routing pattern at `:179-191`, because the connection is pinned to the
  judged address.
- Add a robots case: seed `RobotsCache` so the hop host has no parser, force a cross-host hop,
  and assert either a refusal or an `ensure_host` call for the hop host (extend the style of
  `tests/rag/ingestion/test_robots.py:362-395`).
- Characterization guard: keep `test_crawler_redirects.py:242-279`
  (`test_same_host_upgrade_followed_and_persisted_under_final_url`) green - the http-to-https
  upgrade must survive whichever option is chosen.
- Run `uv run pytest tests/rag/ingestion -q` and then `uv run pytest tests/rag -q`; the
  baseline recorded 2026-12-14 is 1050 passed for `tests/rag`.

## Documentation Impact
- `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`: the "Robots.txt Policy" bullet (`:90`)
  and the "Redirect Handling" bullet (`:92`) must state the hop rule that is actually enforced,
  including which host's `robots.txt` is fetched before a hop.
- `docs/21_rag/rag_05_01-configuration-reference.md`: the `skip_external` row must say whether
  the flag gates redirects as well as links.
- `config/crawler.toml:76`'s comment must match the flag's real scope.

## Out of Scope
- Consolidating `_REDIRECT_STATUS`, the hop-count constants, and the three hop-URL normalization
  spellings - `issues/20261214-221010_crawlrev010_hop-constants-normalization-duplication.md`.
- Giving `RobotsCache` the configured allowlist. The empty default is documented as intentional
  at `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:90` and
  `docs/21_rag/rag_05_01-configuration-reference.md:34`.
- Removing the `RobotsCache.fetch_host` alias for `ensure_host` - the delegation shape is the
  landed ragrev014 decision.
- Robots enforcement at enqueue time (`link_discovery.py:127-130`) - this issue covers the
  request-time path only.

## Dependencies
- Should land before `issues/20261214-221010_crawlrev010_hop-constants-normalization-duplication.md`
  (that consolidation needs the final hop rule), and before
  `issues/20261214-221009_crawlrev009_crawl-session-parameter-plumbing.md` if the chosen option
  adds a new input to `_hop_policy`.
- No dependency on `scripts/db/`, `scripts/shared/`, or `scripts/mcp_servers/`; no schema change.
- `config/crawler.toml` is `ConfigLoader.restrict_to("crawler.toml")`-scoped
  (`crawler.py:222-224`), so a new config key would need the same treatment as `max_body_bytes`.

## Unresolved Questions
- 不明: is `skip_external` intended to gate redirect hops, or only discovered links? The code
  says links only, the doc says both, and no test pins either reading.
- 不明: is a crawl of a site that redirects to a CDN or documentation host on a different domain
  an intended use of this crawler? If yes, Option A would break real target sites listed in
  `config/crawler.toml:80-90`, so the decision needs owner input rather than a code reading.
- 不明: should a hop host's `robots.txt` be fetched (costing one request per hop host), or is the
  page-request-only coverage deliberate and only the docstring wrong?
- 不明: which reason string should the new refusal use, given `docs/21_rag/rag_05_04-error-handling-reference.md`
  documents distinct log classes for each refusal?

## AI Implementation Instruction
Read `http_fetcher.py:229-268` and `crawler_utils.py:121-138` again before editing, and write
down in the commit message which option was taken and which test proves it. Implement the chosen
rule inside `_hop_policy` only - do not add a second origin check in `fetch_html` or in
`orchestrator.py`. Add the new test case first, confirm it fails against the current
implementation, then make it pass, and re-run the existing redirect and network-policy suites
unchanged. Do not touch `resolve_and_classify`, `pinned_url`, or the `_request_with_retry`
retry semantics.

## Traceability
- **Workflow phase**: `python-code-review` (scripts/rag/ingestion crawler review) -> `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-221001
- **Related target files**: `scripts/rag/ingestion/http_fetcher.py`, `scripts/rag/ingestion/crawler.py`, `scripts/rag/ingestion/robots.py`, `scripts/rag/ingestion/orchestrator.py`, `tests/rag/ingestion/test_crawler_redirects.py`, `tests/rag/ingestion/test_crawler_network_policy.py`, `config/crawler.toml`, `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`
