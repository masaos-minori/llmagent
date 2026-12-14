# Two redirect loops keep their own status set, hop cap, URL normalization, and origin test

## Priority
Medium

## Summary
The crawler resolves redirects in two independent loops - the page loop in `HttpFetcher` and the
`robots.txt` loop in `RobotsCache` - and each carries its own copy of the machinery: identical
`_REDIRECT_STATUS` sets (`http_fetcher.py:33`, `robots.py:38`), a hop cap spelled twice with different
names (`_MAX_REDIRECT_HOPS = 8`, `http_fetcher.py:36`; `_MAX_ROBOTS_HOPS = 8`, `robots.py:41`), three
different hop-target normalizations, and two different notions of "same origin" (`crawler_utils.same_origin`
compares `netloc`, `http_fetcher._hop_policy` compares `hostname`). Consolidate the hop vocabulary into one
place before the two loops diverge further.

## Background
The hop machinery as it stands (verified 2026-12-14):

| Concern | Page loop (`http_fetcher.py`) | Robots loop (`robots.py`) |
|---|---|---|
| Redirect statuses | `:33` `frozenset({301, 302, 303, 307, 308})` | `:38` `frozenset({301, 302, 303, 307, 308})` (identical) |
| Hop cap | `:36` `_MAX_REDIRECT_HOPS = 8`, comment "Hard bound on redirect hops" | `:41` `_MAX_ROBOTS_HOPS = 8`, comment "Same hop bound as the page-fetch path" (`:39-40`) |
| Loop | `fetch_html` (`:122-189`) | `ensure_host` (`:81-107`) |
| Target resolution | `_redirect_target` (`:298-305`): `urljoin`, then `urldefrag`, then `rstrip("/")` | `_hop_target` (`:141-155`): `str(urljoin(...))` only |
| Origin test | `:120` and `:248`: `urlparse(origin).hostname if origin else None` compared to `urlparse(url).hostname` (`:249`) | none - a hop is judged only by the address policy (`:83`) |
| Cap-exceeded outcome | `FetchFailed()` plus a distinct log | `_disallow_all_parser()` (`:104-107`) |

`crawler_utils.normalize_url` (`:109-112`) is exactly `_redirect_target`'s body:

```
109  def normalize_url(url: str) -> str:
110      """Normalize a URL by stripping the fragment and trailing slash."""
111      url, _ = urldefrag(url)
112      return url.rstrip("/")
```

so `http_fetcher.py:303-305` is `normalize_url(urljoin(current_url, location))` written inline, while
`robots.py:153` is the same join without the defrag and without the trailing-slash strip.

Two origin tests coexist:

```
crawler_utils.py:115-118   same_origin: p1.scheme == p2.scheme and p1.netloc == p2.netloc
http_fetcher.py:248-249    origin_host = urlparse(origin).hostname; url_host = urlparse(url).hostname
```

`netloc` includes the port and any userinfo; `hostname` does not. For `http://example.com:8080/a` a hop to
`http://example.com/b` is "different origin" under `same_origin` and "same host" under `_hop_policy`.
`crawler_utils.redirect_allowed` (`:121-138`) compares hostnames (`:131-134`), so the package has one
helper that uses `netloc` and two that use `hostname`.

Origin derivation is also spelled twice in the orchestrator, with different inputs:

```
131  parsed_start = urlparse(normalize_url(start_url))   # hop anchor: normalized
132-133  origin = f"{parsed_start.scheme}://{parsed_start.netloc}"
270-271  parsed_url = urlparse(url); url_origin = f"{parsed_url.scheme}://{parsed_url.netloc}"   # per-URL robots key: raw
```

`orchestrator.py:270-273` passes the raw form to `ensure_host` and `is_allowed`, while the hop anchor it
hands to `fetch_html` (`:283`) is the normalized form - so the same host can be keyed two different ways
depending on which path reached it.

The link side computes the same join twice per anchor: `LinkDiscovery.enqueue_links` calls
`should_enqueue_link` (`link_discovery.py:56-57`), which computes
`normalize_url(urljoin(current_url, str(href)))` at `:66`, and then `enqueue_links` recomputes
`normalize_url(urljoin(current_url, href))` at `:59-60` to put it in the queue.

Tests that pin today's shape: `tests/rag/ingestion/test_robots.py:216-269`
(`test_cross_host_robots_hop_refused_when_target_resolves_private`,
`test_cross_host_robots_hop_followed_when_target_is_public`), `:270-302`
(`test_robots_redirect_without_location_disallows_all`, `test_robots_redirect_chain_over_the_hop_cap_disallows_all`),
and `tests/rag/ingestion/test_crawler_redirects.py:193-240` plus `tests/rag/ingestion/test_crawler_network_policy.py:223-243`
for the page loop. Both cap tests assert "over the cap" behavior independently, so the two constants can
drift today without any test noticing.

## Problem
- The hop-count bound is one policy with two names and two constants. Changing the crawler's hop bound
  means editing two files, and a change to only one produces two different crawl behaviors for one URL: a
  page chain followed for 8 hops while its `robots.txt` chain is refused at 8 (or vice versa), each with a
  different failure outcome (`FetchFailed` vs "disallow all").
- Two requests' worth of hop budget exist per URL: the page loop may consume 8 hops and the robots loop may
  consume another 8 for the same host, so the effective bound on outbound requests is not the number the
  code names.
- The two target normalizations produce different strings for the same `Location`. A `Location: /a/#frag`
  or `Location: /a/` is normalized in the page loop and left as-is in the robots loop, so the hop that gets
  logged, pinned, and judged is not the same URL string in the two loops - and only the page loop's form is
  what `normalize_url` promises for queue and persist keys.
- `same_origin`'s `netloc` comparison and `_hop_policy`'s `hostname` comparison disagree on ports, so the
  rule applied to a hop depends on which function the call site chose. `001`'s hop-policy decision has to
  pick one, and today neither is documented as the crawler's origin definition.
- `_MAX_ROBOTS_HOPS`'s own comment ("Same hop bound as the page-fetch path") is a comment asserting a
  coupling that the code does not enforce - the classic marker of a duplication that will drift.
- `LinkDiscovery` does the join and normalize twice per anchor, and the two copies must stay in sync for
  the enqueue decision to match the enqueued value; nothing tests that they agree.

## Reason for Change
- `issues/20261214-221001_crawlrev001_cross-host-hop-policy.md` records itself as depending on this
  decision order in reverse: its `Constraints` keep `_MAX_REDIRECT_HOPS` as-is and defer consolidation here,
  and here the consolidation is only safe once the allowed-hop set is decided. Both issues point at the same
  code, so this one must land second.
- `issues/20261214-221008_crawlrev008_robots-cache-plumbing.md` establishes that the robots loop is reached
  with the cache carried by hand; once the wiring is fixed, the shared hop vocabulary has an obvious home
  next to the shared policy point (`crawler_utils.resolve_and_classify`, which both loops already call).
- The constant-duplication class is the one this review has filed across every allocation
  (`issues/20261214-102123_replrev005_single-source-reserved-commands.md`,
  `issues/20261214-204007_piprev007_single-source-rrf-k.md`); the crawler's two copies are the pair with a
  security-relevant behavior difference.

## Implementation Intent
- Move the hop vocabulary into `crawler_utils.py` next to `redirect_allowed` (`:121-138`): one
  `REDIRECT_STATUSES` frozenset, one `MAX_REDIRECT_HOPS`, and one `resolve_redirect_target(current_url,
  location)` built from `urljoin` + `normalize_url`. Have `http_fetcher.py:33,36,298-305` and
  `robots.py:38,41,141-155` use them.
- Make the hop-target normalization identical in both loops by construction (call the shared resolver), and
  state in `normalize_url`'s docstring whether it is the canonical form for hop targets, queue entries, and
  persisted URLs - that is the question its current one-line docstring leaves open.
- Pick one origin test. Either `same_origin` compares hostnames (matching `redirect_allowed` and
  `_hop_policy`, and making port changes a same-origin hop) or the hop policy compares `netloc` (making a
  port change a cross-origin hop). Then delete the inline `urlparse(origin).hostname` pair at
  `http_fetcher.py:120` and `:248` in favor of the chosen helper.
- Compute the join once in `LinkDiscovery`: have `should_enqueue_link` return the resolved URL (or `None`)
  so `enqueue_links` enqueues the value the decision was made on (`link_discovery.py:56-60`, `:66`).
- Preserve the distinct failure outcomes: the page loop still yields `FetchFailed` + its log, the robots loop
  still stores `_disallow_all_parser()` (`robots.py:104-107`); consolidating the constants must not unify the
  two outcomes.

## Target Files or Areas
- `scripts/rag/ingestion/crawler_utils.py` (`:109-118`, `:121-138`, new shared hop vocabulary)
- `scripts/rag/ingestion/http_fetcher.py` (`:33`, `:36`, `:120`, `:229-268`, `:298-305`)
- `scripts/rag/ingestion/robots.py` (`:38`, `:41`, `:81-107`, `:141-155`)
- `scripts/rag/ingestion/link_discovery.py` (`:44-81`)
- `scripts/rag/ingestion/orchestrator.py` (`:131-133`, `:270-271`)
- `tests/rag/ingestion/test_crawler_redirects.py`, `tests/rag/ingestion/test_crawler_network_policy.py`, `tests/rag/ingestion/test_robots.py`

## Required Changes
- `rg -n "301, 302, 303, 307, 308" scripts/rag/ingestion` returns exactly one hit, and
  `rg -n "_MAX_REDIRECT_HOPS|_MAX_ROBOTS_HOPS" scripts/rag/ingestion` returns one constant definition plus
  its two uses.
- No `urldefrag` call remains in `http_fetcher.py` or `robots.py`: normalization happens in the shared
  helper only.
- The crawler names one origin comparison in code, and the two functions that today disagree
  (`same_origin`, `_hop_policy`'s inline hostname test) are reduced to it.
- `LinkDiscovery` performs `urljoin` + `normalize_url` once per anchor.

## Constraints
- Do not change which hops are allowed or refused - that is `001`'s decision and it must land first; this
  issue may only express the existing rule with shared parts.
- Keep the page loop's `FetchFailed` outcome and the robots loop's disallow-all outcome, and keep their
  distinct log lines (`docs/21_rag/rag_05_04-error-handling-reference.md` documents distinct refusal
  classes; `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:91-92`).
- Do not change the hop cap's value here (8 in both loops) unless `001` decided a value change as part of
  its rule; changing a bound and consolidating a constant in one commit makes a behavior regression
  unattributable.
- Keep `robots.py`'s cache keyed by host (`:76-79`) - normalization of the *requested* URL must not change
  the *cache key*, or a host's parser would be fetched twice.
- `tests/rag/ingestion/test_robots.py:216-302` (hop refusal, hop follow, missing `Location`, cap exceeded)
  must stay green with unchanged assertions; they are the robots-side characterization.
- Keep the address policy (`crawler_utils.resolve_and_classify`, `:171-206`) and `pinned_url` (`:209-219`)
  untouched, per `001`'s constraints.

## Acceptance Criteria
- `rg -c "urljoin" scripts/rag/ingestion/robots.py` and `rg -c "urljoin" scripts/rag/ingestion/http_fetcher.py`
  each report the shared resolver's single call (or zero, if the resolver lives in `crawler_utils` and both
  loops call it), and `rg -n "urldefrag" scripts/rag/ingestion` reports only `crawler_utils.py`.
- A unit test asserts the shared target resolver's output for a fragment-bearing and a trailing-slash
  `Location`, for both loops.
- A test asserts the hop cap behaves the same in both loops - for example that a 9-hop chain produces
  `FetchFailed` on the page path and disallow-all on the robots path, with the same hop count consumed.
- `uv run pytest tests/rag/ingestion -q` green; `uv run pytest tests/rag -q` matches the 1050-passed
  baseline; `uv run mypy scripts` green at 516 files.

## Testing Expectations
- Add the normalization unit tests to `tests/rag/ingestion/test_crawler_network_policy.py` or a new
  `tests/rag/ingestion/test_crawler_utils_hops.py`: `Location: /a/#frag` and `Location: /a/` resolve to the
  same string in both loops after the change and to different strings before it - the failing-then-passing
  sequence is the evidence the divergence existed.
- Add a cap-parity test that walks a 9-link chain for a page and for `robots.txt` and asserts both loops
  stop at the same hop count. Today no test compares the two caps.
- Add one test for the origin decision with a port: a hop from `http://example.com:8080/a` to
  `http://example.com/b` produces the chosen answer. Whatever `001` decided for cross-host hops, the port
  case is the one that reveals which origin helper the code actually used.
- Keep `test_crawler_redirects.py`'s parametrized refusal table (`:193-240`) unchanged in content; if a new
  reason string appears, that is `001`'s change, not this one.

## Documentation Impact
- `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:91-92`: the "Address Policy At The Request Boundary"
  and "Redirect Handling" bullets describe the hop loop; after consolidation, confirm they describe one hop
  vocabulary and the hop bound they name matches the single constant.
- `docs/21_rag/rag_05_01-configuration-reference.md`: no config key changes; confirm nothing there claims a
  per-loop hop bound.
- `docs/21_rag/rag_05_04-error-handling-reference.md`: confirm the refusal log classes still map one-to-one
  to the two loops' outcomes.

## Out of Scope
- Which hops are allowed, and whether `skip_external` gates redirects - `issues/20261214-221001_crawlrev001_cross-host-hop-policy.md`.
- Whether the robots cache is injected or carried - `issues/20261214-221008_crawlrev008_robots-cache-plumbing.md`.
- The `max_depth` bound owners - `issues/20261214-221004_crawlrev004_max-depth-bound-owners.md`.
- The `file://` predicate duplication, and the artifact-name collision decision that added the `hash8`
  suffix - already covered by `issues/20261214-215048_ingestrev004_file-url-predicate-sites.md` and the
  recorded outcome at `issues/done/` crawl001 (`20261106-073205_crawl001_crawler-output-filename-uniqueness.md`).
- HTTP client configuration (timeouts, `follow_redirects=False`) and the User-Agent / header constants -
  `issues/20261214-221013_crawlrev013_user-agent-headers-duplication.md`.

## Dependencies
- Must land after `issues/20261214-221001_crawlrev001_cross-host-hop-policy.md`: consolidating the hop loop
  parts before the allowed-hop set is decided bakes in the wrong rule.
- Pairs with `issues/20261214-221008_crawlrev008_robots-cache-plumbing.md`; the shared vocabulary's home
  (`crawler_utils`) is where the robots policy point already lives, so the two changes touch the same
  neighborhood.
- No dependency on `scripts/db/`, `scripts/shared/`, `scripts/mcp_servers/`, or config files.

## Unresolved Questions
- 不明: what is the crawler's canonical definition of "same origin" - `scheme + netloc` (`same_origin`,
  `orchestrator.py:132`), or `scheme + hostname` (`redirect_allowed`, `_hop_policy`)? The package uses both
  and `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:92` names neither.
- 不明: is one hop budget per URL intended, or one per request type? Today a URL can spend 8 page hops and
  8 robots hops; nothing documents whether that is acceptable load against an external site.
- 不明: should `normalize_url`'s trailing-slash strip apply to hop targets at all? It is the rule for queue
  and persist keys (`orchestrator.py:111`, `link_discovery.py:59-60`), but stripping `/` from a redirect
  target changes the request that is actually sent, which is a wire-level behavior the defrag does not have.
- 不明: is the difference between the two loops' hop-cap *outcomes* (`FetchFailed` vs disallow-all)
  intentional policy, or an accident of the two loops being written separately? Both are documented as
  fail-closed, so consolidation must not flatten them; the intent behind the difference is not recorded.

## AI Implementation Instruction
Add the shared vocabulary to `crawler_utils.py` first and make `http_fetcher.py` use it, running
`uv run pytest tests/rag/ingestion/test_crawler_redirects.py tests/rag/ingestion/test_crawler_network_policy.py -q`;
then make `robots.py` use it and run `uv run pytest tests/rag/ingestion/test_robots.py -q`. Changing the
robots loop second matters: its tests are the ones that will show whether normalization changed a requested
URL string. Resolve the origin test last, as its own commit, because it is the part that can change which
hops are allowed - if `001` has not landed, stop after the constant and normalization consolidation.

## Traceability
- **Workflow phase**: `python-code-review` (scripts/rag/ingestion crawler review) -> `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-221010
- **Related target files**: `scripts/rag/ingestion/crawler_utils.py`, `scripts/rag/ingestion/http_fetcher.py`, `scripts/rag/ingestion/robots.py`, `scripts/rag/ingestion/link_discovery.py`, `scripts/rag/ingestion/orchestrator.py`, `tests/rag/ingestion/test_crawler_redirects.py`, `tests/rag/ingestion/test_crawler_network_policy.py`, `tests/rag/ingestion/test_robots.py`
