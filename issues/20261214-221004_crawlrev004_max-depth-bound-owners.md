# One depth bound is enforced by three different operators and one of them can never fire

## Priority
Medium

## Summary
The crawler's `max_depth` bound is expressed at three sites with two different operators:
`link_discovery.py:53` (`depth >= self._max_depth`) stops enqueuing, `orchestrator.py:341`
(`depth >= self._max_depth`) stops the not-modified discovery refetch, and `orchestrator.py:220`
(`depth > self._max_depth`) skips a queued URL at dequeue time. Because the enqueue-side bound caps
every queued depth at `max_depth`, the dequeue condition is unreachable for any non-negative
`max_depth`, and it only ever fires for a negative `max_depth` - a value nothing validates. The same
value is parsed twice, once as a required key and once with a fallback default of `0`. Name one owner
of the bound and remove the guard that cannot fire.

## Background
The three reads of the bound, and how a URL reaches them:

| Site | Condition | Effect |
|---|---|---|
| `orchestrator.py:111` | `queue.put_nowait((normalize_url(start_url), 0))` | every crawl starts at depth 0 |
| `link_discovery.py:53` | `if depth >= self._max_depth: return` | a page at `depth == max_depth` contributes no links; links are queued at `depth + 1` (`:61`) |
| `orchestrator.py:220` | `if url in visited or depth > self._max_depth: continue` | would drop a queued URL deeper than the bound |
| `orchestrator.py:341` | `if depth >= self._max_depth: return` | a not-modified page at the depth limit gets no discovery refetch, as `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:89` states |

Unreachability argument: the only two ways a URL enters the queue are the depth-0 seed
(`orchestrator.py:111`) and `LinkDiscovery.enqueue_links`, which runs `queue.put_nowait((next_url,
depth + 1))` (`link_discovery.py:61`) only after the `depth >= max_depth` early return at `:53`. So
the queue can only hold depths `0..max_depth`, and `depth > self._max_depth` is false for every
dequeued URL whenever `max_depth >= 0`. The only input that reaches it is `max_depth < 0`, which
`crawler.py:82` (`int(cfg["max_depth"])`) accepts: `_REQUIRED_KEYS` validation (`:39-48`, `:75-79`)
checks presence, not sign.

The value itself is read from the config dict twice:

- `crawler.py:82` `self._max_depth: int = int(cfg["max_depth"])` (required key, `:42`), passed to
  `LinkDiscovery` at `:108`.
- `orchestrator.py:91` `self._max_depth: int = int(config.get("max_depth", 0))` (fallback `0`), used
  at `:220` and `:341`.

`LinkDiscovery.__init__` keeps its own copy (`link_discovery.py:36`, `:41`), so the crawler holds the
same number in three objects.

Tests pin the enqueue-side and discovery-side boundaries and the depth-0 case:

- `tests/rag/ingestion/test_crawler_retry_boundary.py:300-310`
  (`test_enqueue_links_respects_max_depth`: "Depth cap unchanged: at depth == max_depth no link is
  enqueued").
- `tests/rag/ingestion/test_crawler_integration.py:936-953`
  (`test_304_at_depth_limit_makes_no_extra_request`, `max_depth=0`: the start page is fetched and no
  discovery request is made).
- `tests/rag/ingestion/test_crawler_integration.py:900` and `:975` build crawls with `max_depth=1`;
  `test_robots.py:382`, `:428-450`, `:520` build orchestrators with `max_depth` 0 and 2.

The documented meaning is stated in units the code does not use:
`docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:35` says the crawl runs "within the same origin
up to `max_depth` levels", while the code fetches depths `0..max_depth` inclusive - that is
`max_depth + 1` levels. `orchestrator.py:102` repeats the same phrasing in the method docstring.
`config/crawler.toml:49-50` marks the shipped value with an explicit open marker: "Unvalidated
heuristic, pending performance tuning - no recorded rationale found via git history or originating
issues (NC-035)."

## Problem
- A reader who wants to change the crawl depth has to reason about three conditions in two modules,
  two of which use a different operator for the same quantity, and cannot tell which one is the
  enforcement point.
- The unreachable dequeue guard hides the real semantics: it looks like a second safety net, so the
  enqueue-side bound reads as if it were optional. Dead guards at a policy boundary are how an
  intended boundary stops being maintained.
- A negative `max_depth` silently produces a crawl that fetches nothing (the dequeue guard drops the
  depth-0 start URL), and nothing reports the misconfiguration - the required-key error only fires
  when the key is absent.
- The two parses can diverge for any caller that builds `CrawlOrchestrator` without the key
  (`orchestrator.py:91` defaults to `0`, which makes the crawl fetch the start page and nothing
  else), while `LinkDiscovery` would have been constructed with a different `max_depth`
  (`link_discovery.py:36` also defaults to `0`, independently).
- The docstring and doc phrasing ("`max_depth` levels") understates the depth the crawler actually
  visits by one, so an operator reading either will size their crawl wrong.

## Reason for Change
- `issues/20261214-221003_crawlrev003_crawler-config-parse-duplication.md` explains why this issue
  needs a single authoritative read first: while `max_depth` is read at `crawler.py:82`,
  `crawler.py:108`, and `orchestrator.py:91`, a boundary has no single place to state its meaning.
- The depth bound is one of the two documented safety bounds of the crawler (`max_depth` for
  traversal, `max_pages` for persistence), and `max_pages` already has a single owner pair
  (`orchestrator.py:93` plus `_CrawlBudget` at `:95-97` and `:108-110`). This issue brings
  `max_depth` to the same shape.
- The heuristic value itself is already tracked by the NC-035 marker in `config/crawler.toml:49-50`;
  this issue does not re-open the value, only the number of places that decide it.

## Implementation Intent
- Option A (recommended) - state the bound once: add one predicate to `crawler_utils.py`, for example
  `depth_within_bound(depth: int, max_depth: int) -> bool`, whose docstring records the inclusive
  semantics (a URL at `depth == max_depth` is fetched and persisted; it contributes no links), and
  call it from `link_discovery.py:53`, `orchestrator.py:220`, and `orchestrator.py:341`. The three
  operators become one, and the inclusive rule becomes testable as a function.
- Option B (smaller) - keep the two live conditions and remove the dead one: delete
  `depth > self._max_depth` from `orchestrator.py:220`, add a comment at `link_discovery.py:53`
  naming it the single enforcement point, and reject a negative `max_depth` in the `crawler.py`
  config validation so the invariant ("no queued depth exceeds `max_depth`") is guaranteed by
  validation instead of by argument.
- Under either option, add validation that `max_depth >= 0` where config is validated
  (`crawler.py:75-79` shape), so the argument in the Background section does not have to be
  re-derived by the next reviewer.
- Do not change which depths are fetched or persisted: the current behavior (fetch depths
  `0..max_depth` inclusive) is the behavior the tests pin.

## Target Files or Areas
- `scripts/rag/ingestion/orchestrator.py` (`:220`, `:341`, `:102` docstring)
- `scripts/rag/ingestion/link_discovery.py` (`:36`, `:41`, `:53`, `:61`)
- `scripts/rag/ingestion/crawler.py` (`:82`, `:108`, validation block `:75-79`)
- `scripts/rag/ingestion/crawler_utils.py` (only if Option A adds the predicate)
- `tests/rag/ingestion/test_crawler_retry_boundary.py` (`:287-310`), `tests/rag/ingestion/test_crawler_integration.py` (`:854-980`), `tests/rag/ingestion/test_robots.py` (`:428-454`)
- `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` (`:35`, `:39-46`), `docs/21_rag/rag_05_01-configuration-reference.md` (`:33`)

## Required Changes
- Exactly one expression of the depth bound exists per path (enqueue, fetch, discovery refetch), and
  each names the same rule.
- `rg -n "max_depth" scripts/rag/ingestion` no longer shows a comparison operator with a different
  boundary convention, or carries a comment stating which site enforces the bound and why the others
  cannot exceed it.
- A `max_depth` value below zero is rejected with the same one-`ValueError`-naming-every-problem
  shape `crawler.py:75-79` uses today, or the dead guard remains with a comment proving it is
  unreachable.
- `LinkDiscovery`'s default `max_depth: int = 0` (`link_discovery.py:36`) either stays with a stated
  reason or is removed so the value must be supplied.

## Constraints
- Behavior-preserving for `max_depth >= 0`: every test listed in the Background must pass unmodified.
  `test_enqueue_links_respects_max_depth` and `test_304_at_depth_limit_makes_no_extra_request` are
  the boundary contract.
- Do not change the shipped `max_depth = 3` (`config/crawler.toml:51`) or resolve NC-035 here; the
  value's rationale is an open, already-recorded question.
- Do not change `max_pages` or `SCHEDULED_BUDGET_MULTIPLIER` semantics (recorded values:
  `issues/20261214-215050_ingestrev006_capacity-guard-inactive-production.md` and
  `docs/21_rag/rag_05_01-configuration-reference.md:36`).
- Do not make the bound exclusive (skipping depth `== max_depth`): that would remove the deepest
  page from every crawl and is a behavior change, not a cleanup.
- The `max_depth` fallback at `orchestrator.py:91` may only be deleted together with
  `issues/20261214-221003_crawlrev003_crawler-config-parse-duplication.md`, which owns the config
  read shape.

## Acceptance Criteria
- `rg -n "depth > self\\._max_depth" scripts/rag/ingestion` returns no hit, or returns one hit whose
  surrounding comment states why it cannot fire.
- A test asserts the boundary as a decision rather than as a side effect: with `max_depth = 1`, the
  depth-1 page is fetched and persisted and contributes no links; with `max_depth = 0`, only the
  start page is fetched.
- A test asserts a negative `max_depth` raises `ValueError` (or asserts the guard's behavior
  explicitly if the guard is kept).
- `uv run pytest tests/rag/ingestion -q` is green and `uv run pytest tests/rag -q` matches the
  2026-12-14 baseline of 1050 passed.

## Testing Expectations
- Extend `tests/rag/ingestion/test_crawler_retry_boundary.py` (it already constructs
  `LinkDiscovery(skip_external=True, max_depth=2)` at `:287`) with the depth-0 and depth-2 boundary
  cases so the operator choice is pinned for both `LinkDiscovery` and the orchestrator paths.
- Add a config-validation case to `tests/rag/ingestion/test_crawler_config_validation.py` for
  `max_depth = -1`.
- If Option A adds a predicate, unit-test it directly (`depth_within_bound(max_depth, max_depth)`
  and `depth_within_bound(max_depth + 1, max_depth)`) - the point of the option is that the rule
  becomes directly testable.
- Mutation check: flip `link_discovery.py:53` to `>` and confirm a boundary test fails; if no test
  fails, the boundary is not yet pinned.

## Documentation Impact
- `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:35` and `orchestrator.py:102`: state the
  visited depth range in the terms the code uses (`0..max_depth` inclusive) instead of "`max_depth`
  levels", or state "`max_depth` levels" only if the exclusive reading is what the code will
  implement.
- `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:39-46` and
  `docs/21_rag/rag_05_01-configuration-reference.md:33`: confirm the depth-bound description matches
  the single owner after the change, and record that a negative value is rejected.
- `config/crawler.toml:49-50`: keep the NC-035 marker unchanged; add nothing about the boundary
  semantics there, which belong in the pipeline doc.

## Out of Scope
- The config parse duplication itself and the `orchestrator.py:91` fallback - `issues/20261214-221003_crawlrev003_crawler-config-parse-duplication.md`.
- The value of `max_depth` and its unrecorded rationale (NC-035, `config/crawler.toml:49-50`).
- `skip_external`'s scope and the redirect hop policy - `issues/20261214-221001_crawlrev001_cross-host-hop-policy.md`.
- `max_pages`, the scheduling headroom multiplier, and the capacity-gate keys.

## Dependencies
- Depends on the decision in `issues/20261214-221003_crawlrev003_crawler-config-parse-duplication.md`
  about whether components receive explicit values; the single owner of `max_depth` is that issue's
  output for this key.
- `link_discovery.py` is also the subject of
  `issues/20261214-221011_crawlrev011_merge-crawler-wrapper-modules.md`'s neighborhood review; that
  issue does not move `link_discovery.py`, so the two can land in either order.
- No dependency on `scripts/db/`, `scripts/shared/`, or `scripts/mcp_servers/`; no config key added.

## Unresolved Questions
- 不明: is "up to `max_depth` levels" (`docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:35`)
  meant to include the page at depth `max_depth`? Today it does, and that is what the tests assert,
  but the phrasing reads exclusive and no document states the inclusive rule.
- 不明: should a page at the depth limit be persisted at all, or only used for nothing (it currently
  is fetched, extracted, and saved, while contributing no links)? That is a product decision about
  what the deepest level is for.
- 不明: should a negative `max_depth` be rejected at config load, or should it keep today's effect
  of a crawl that fetches nothing? No document or test states an intent.
- 不明: does the crawler need a per-target depth override (the targets file format parsed by
  `crawler_utils.parse_target_urls`, `crawler_utils.py:294-322`, carries `lang` hints but no depth)?
  If such an override is planned, the single owner should be designed for it now.

## AI Implementation Instruction
State which option was taken before editing. If Option A, add the predicate to `crawler_utils.py`
first and give it a docstring that states the inclusive rule, then replace the three conditions one
at a time, running `uv run pytest tests/rag/ingestion -q` after each replacement. If Option B, delete
`depth > self._max_depth` first and confirm the whole ingestion suite still passes - that green run
is the proof the guard was dead. Do not touch `link_discovery.py`'s nofollow, external, or robots
filters in the same change; they belong to
`issues/20261214-221008_crawlrev008_robots-cache-plumbing.md`.

## Traceability
- **Workflow phase**: `python-code-review` (scripts/rag/ingestion crawler review) -> `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-221004
- **Related target files**: `scripts/rag/ingestion/orchestrator.py`, `scripts/rag/ingestion/link_discovery.py`, `scripts/rag/ingestion/crawler.py`, `scripts/rag/ingestion/crawler_utils.py`, `tests/rag/ingestion/test_crawler_retry_boundary.py`, `tests/rag/ingestion/test_crawler_integration.py`, `tests/rag/ingestion/test_crawler_config_validation.py`, `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`, `config/crawler.toml`
