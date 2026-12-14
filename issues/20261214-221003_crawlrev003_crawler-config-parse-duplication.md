# Crawler config is parsed four times with four sets of defaults, and `WebCrawler` keeps eight values no code reads

## Priority
Medium

## Summary
`WebCrawler.__init__` (`crawler.py:73-99`) reads 15 config keys, validates 8 of them as required,
and then never reads 8 of the values it parsed; the same keys are re-read inside
`CrawlOrchestrator` (`orchestrator.py:89-99`), `HttpFetcher` (`http_fetcher.py:75-90`), and
`CrawlPersister` (`crawl_persister.py:51`), each with its own fallback. Parse the crawler config
once, hand each component the values it uses, and delete the unread state.

## Background
`crawler.py:39-48` declares `_REQUIRED_KEYS` (`rag_src_dir`, `crawl_delay`, `max_depth`,
`min_chunk`, `fetch_retry`, `target_urls`, `allowed_private_hosts`, `max_body_bytes`) and raises
one `ValueError` naming every missing key (`:75-79`). Then:

Parsed and never read again inside `crawler.py` (verified by `rg -n "self\._<name>" scripts/rag/ingestion/crawler.py`,
each name appearing only on its assignment line):

| Attribute | Line | Consumed by |
|---|---|---|
| `self._rag_src_dir` | `:80` | nothing - `CrawlPersister` re-reads `rag_src_dir` (`crawl_persister.py:51`) |
| `self._crawl_delay` | `:81` | nothing - `CrawlOrchestrator` re-reads `crawl_delay` (`orchestrator.py:90`) |
| `self._fetch_retry` | `:84` | nothing - `HttpFetcher` re-reads `fetch_retry` (`http_fetcher.py:75`) |
| `self._fetch_timeout` | `:85` | nothing - re-read at `orchestrator.py:89` and `http_fetcher.py:76` |
| `self._concurrency` | `:86` | nothing - re-read at `orchestrator.py:92` |
| `self._max_pages` | `:87` | nothing - re-read at `orchestrator.py:93` |
| `self._sqlite_timeout` | `:96` | nothing - re-read at `orchestrator.py:96` and `http_fetcher.py:77` |
| `self._sqlite_busy_timeout_ms` | `:97-99` | nothing - re-read at `orchestrator.py:97-99` and `http_fetcher.py:78-80` |

The other seven parsed values *are* used (`_rag_db_path` at `:159`, `_max_depth` at `:108`,
`_min_chunk` at `:103`, `_skip_nofollow` at `:106`, `_skip_external` at `:107`, `_respect_robots`
at `:104`, `_target_urls` at `:135` and `:157`), which is why the dead half is easy to miss: the
constructor looks uniform.

Each component re-reads with a different fallback, and four of them contradict the
required-key contract:

| Key | `crawler.py` contract | Component default |
|---|---|---|
| `crawl_delay` | required (`:81`, `cfg["crawl_delay"]`) | `config.get("crawl_delay", 0)` (`orchestrator.py:90`) |
| `max_depth` | required (`:82`) | `config.get("max_depth", 0)` (`orchestrator.py:91`) |
| `rag_src_dir` | required (`:80`) | `config.get("rag_src_dir", "rag-src")` (`crawl_persister.py:51`) |
| `fetch_retry` | required (`:84`) | `config.get("fetch_retry", 3)` (`http_fetcher.py:75`) |
| `allowed_private_hosts`, `max_body_bytes` | required (`:46-47`) | `config.get(..., ())` and `_DEFAULT_MAX_BODY_BYTES` (`http_fetcher.py:85-90`, `:45`) |

The required-key error only fires when the object built is a `WebCrawler`. Tests build the
components directly with partial dicts - `tests/rag/ingestion/test_crawler_network_policy.py:42-51`
(`fetch_config` supplies five keys and omits `allowed_private_hosts` and `max_body_bytes`),
`tests/rag/ingestion/test_robots.py:445-451` (a five-key dict with no `rag_db_path`) - so the
fallbacks are the values real call sites see, and they are the ones a future config change has to
be reconciled against.

The mechanism is a stringly-typed contract: `crawler.py:102`, `:112`, and `:119` pass the whole
`self.config` dict (`config: dict`, untyped values) into `HttpFetcher`, `CrawlPersister`, and
`CrawlOrchestrator`. A key-name typo in a component is a silent default, not a type error, and
mypy cannot see it.

Two tests assert the dead state itself: `tests/rag/ingestion/test_crawler_integration.py:443`
(`assert crawler._max_pages == 200`) and `tests/rag/ingestion/test_crawler_config_validation.py:53`
(`assert crawler._target_urls == []`), and `_REQUIRED_KEYS` is imported by
`tests/rag/ingestion/test_crawler_config_validation.py:12`.

The repository already has a precedent for validating key equality without sharing a parse:
`config/crawler.toml:7-11` records that its capacity keys must equal `config/ingester.toml` and
that "Equality is checked by `scripts/shared/config_validator.py` and
`tests/rag/test_config_resolution.py`, not by a cross-file read at run time."

## Problem
- Eight parsed values are dead state on the facade a newcomer reads first, so the facade appears to
  own settings it does not use, while the settings that actually apply live inside the components.
- Four required keys have component-level defaults that disagree with the "required" label. If a
  config file loses `crawl_delay`, the outcome depends on which object was constructed: `WebCrawler`
  raises, `CrawlOrchestrator` silently crawls with a 0 s delay.
- Changing one setting means editing up to four modules. `fetch_timeout` alone is read at
  `crawler.py:85`, `orchestrator.py:89`, and `http_fetcher.py:76`, and only two of the three
  actually affect a request.
- `rag_src_dir`'s `"rag-src"` fallback (`crawl_persister.py:51`) can write crawl artifacts to a
  process-relative directory for any caller that builds `CrawlPersister` without the key - the
  opposite of the required-key posture `crawler.py:39-48` states.

## Reason for Change
- The same review batch already filed config-duplication items in two other allocations, and each
  ended up needing a single owner rather than another copy; the crawler allocation is the remaining
  one, and it is the one where the copies disagree today.
- `issues/20261214-221004_crawlrev004_max-depth-bound-owners.md` cannot be settled while
  `max_depth` is read independently by `crawler.py:82`, `crawler.py:108`, and `orchestrator.py:91`:
  one bound with three reads has no single place to state its meaning.
- `issues/20261214-221006_crawlrev006_conditional-header-dead-fallback.md` tracks a dead defensive
  path in `HttpFetcher` that exists because `rag_db_path` is parsed separately in two modules that
  happen to read the same file.

## Implementation Intent
- Option A (recommended) - parse once and pass values: keep the single validation point in
  `crawler.py`, and construct components with explicit keyword arguments instead of the config dict
  (`HttpFetcher(fetch_retry=..., fetch_timeout=..., rag_db_path=..., sqlite_timeout=...,
  sqlite_busy_timeout_ms=..., allowed_private_hosts=..., max_body_bytes=...)`,
  `CrawlOrchestrator(fetch_timeout=..., crawl_delay=..., max_depth=..., concurrency=...,
  max_pages=..., rag_db_path=..., sqlite_timeout=..., sqlite_busy_timeout_ms=...)`,
  `CrawlPersister(rag_src_dir=...)`). Delete the eight unread attributes and the four component-side
  `.get` fallbacks for required keys.
- Option B - parse once into a frozen dataclass (for example `CrawlerConfig` next to
  `_REQUIRED_KEYS`) built from `crawler.toml`, and pass that object to the components. This keeps
  the call sites short and makes the required/optional split a type instead of a comment.
- Option C - if neither refactor is wanted: delete only the eight unread attributes and add one
  test that asserts each component's effective value equals the `WebCrawler`-parsed value for every
  key in `_REQUIRED_KEYS`, in the style of `tests/rag/test_config_resolution.py`. Option C removes
  the dead state but keeps the four defaults.
- Whichever option is chosen, each required key keeps exactly one `.get`-free read.

## Target Files or Areas
- `scripts/rag/ingestion/crawler.py` (`:39-48`, `:73-120`)
- `scripts/rag/ingestion/orchestrator.py` (`:75-99`)
- `scripts/rag/ingestion/http_fetcher.py` (`:45`, `:74-93`)
- `scripts/rag/ingestion/crawl_persister.py` (`:50-55`)
- `tests/rag/ingestion/test_crawler_integration.py` (`:443`), `tests/rag/ingestion/test_crawler_config_validation.py`, `tests/rag/ingestion/test_crawler_network_policy.py` (`:42-51`), `tests/rag/ingestion/test_robots.py` (`:439-454`)
- `docs/21_rag/rag_05_01-configuration-reference.md` (only if a documented default changes)

## Required Changes
- No config key that `crawler.py` declares required is re-read with a fallback inside a component.
- `WebCrawler` holds no attribute that no line of `crawler.py` reads.
- Component constructors name the settings they consume, so `rg -n 'config\.get\("' scripts/rag/ingestion`
  no longer shows crawler settings being pulled out of a passed-around dict in three modules.
- The required-key error message keeps its current shape (one `ValueError`, every missing key named),
  which `tests/rag/ingestion/test_crawler_config_validation.py` asserts.

## Constraints
- Effective values must not change for the shipped `config/crawler.toml`: every value that today
  resolves to `1.5`, `3`, `200`, `15`, `30`, `30000`, `2097152` must resolve to the same value after
  the change. `docs/21_rag/rag_05_01-configuration-reference.md` documents those operational values.
- Do not change `config/crawler.toml` values, and do not add a key: capacity-key equality there is
  governed by `scripts/shared/config_validator.py` and the SHARED-006 confirmation recorded in that
  file's own comment (`config/crawler.toml:7-11`, and the dormant-gate decision in
  `issues/20261214-215050_ingestrev006_capacity-guard-inactive-production.md`).
- Keep `_DEFAULT_MAX_BODY_BYTES` (`http_fetcher.py:45`) as the documented rollback default - the
  ragrem008 plan made the key required precisely so an old config file keeps running; that is
  recorded in the comment at `http_fetcher.py:82-84`.
- Do not remove `_REQUIRED_KEYS` or weaken its validation.
- Constructor-signature changes are allowed only for the four crawler components; no `scripts/db/`,
  `scripts/shared/`, or `scripts/mcp_servers/` file is in scope.

## Acceptance Criteria
- `rg -n "self\._(rag_src_dir|crawl_delay|fetch_retry|fetch_timeout|concurrency|max_pages|sqlite_timeout|sqlite_busy_timeout_ms) " scripts/rag/ingestion/crawler.py` shows
  no assignment left for the eight names, or shows that each is passed to a component on the same
  line it is parsed.
- `rg -c "config\.get\(" scripts/rag/ingestion/orchestrator.py scripts/rag/ingestion/http_fetcher.py scripts/rag/ingestion/crawl_persister.py`
  reports either zero or only keys that `crawler.py` treats as optional.
- `uv run mypy scripts` stays green at the same file count (516 files, measured 2026-12-14), and a
  missing-key test still raises `ValueError`.
- `uv run pytest tests/rag/ingestion -q` is green.

## Testing Expectations
- Keep `tests/rag/ingestion/test_crawler_config_validation.py` as the contract test for the
  required-key error, and extend it with one case per component asserting the component's effective
  value equals the parsed value, so the four defaults cannot come back (this replaces
  `test_crawler_integration.py:443`, which asserts a dead attribute).
- Update `tests/rag/ingestion/test_crawler_network_policy.py:42-51` and
  `tests/rag/ingestion/test_robots.py:445-451` fixtures to the new constructor form; keep their
  values identical so behavior coverage does not shift with the signature change.
- Add one negative test: constructing `HttpFetcher` (or the new config object) without
  `allowed_private_hosts` fails loudly, replacing today's silent empty-tuple default at
  `http_fetcher.py:85-87`.
- Run `uv run pytest tests/rag -q` (1050 passed at the 2026-12-14 baseline) to confirm no
  ingestion-side test depended on the dead attributes.

## Documentation Impact
- `docs/21_rag/rag_05_01-configuration-reference.md`: confirm each crawler key's documented default
  still matches the code after the fallbacks are removed; delete any row that documented a fallback
  that no longer exists.
- `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:52-58` documents the required-key behavior;
  confirm it still describes where validation happens.
- `config/crawler.toml` inline comments: if a key becomes component-supplied rather than
  component-read, keep the comment truthful about which stage reads it.

## Out of Scope
- The `max_depth` owner question - `issues/20261214-221004_crawlrev004_max-depth-bound-owners.md`.
- The `rag_db_path` / session-connection shape - `issues/20261214-221006_crawlrev006_conditional-header-dead-fallback.md`.
- `skip_external`'s scope (links vs redirect hops) - `issues/20261214-221001_crawlrev001_cross-host-hop-policy.md`.
  This issue may pass `skip_external` explicitly to a component, but it does not decide what it gates.
- Capacity/reporting keys in `config/crawler.toml` and their owner file.
- `ConfigLoader` and `scripts/shared/config_validator.py` themselves.

## Dependencies
- Should land before `issues/20261214-221004_crawlrev004_max-depth-bound-owners.md` and
  `issues/20261214-221006_crawlrev006_conditional-header-dead-fallback.md`, both of which assume one
  authoritative read of `max_depth` and `rag_db_path`.
- Interacts with `issues/20261214-221009_crawlrev009_crawl-session-parameter-plumbing.md`: if that
  issue introduces a crawl-session state object, the config object decided here is its input.
- No dependency on shared infrastructure; no config file edit is required.

## Unresolved Questions
- 不明: is `WebCrawler` meant to be a validating facade (parse, validate, distribute) or a thin
  pass-through? The class docstring says "Thin composition facade" (`crawler.py:55-56`) while the
  body parses 15 keys, which reads like the opposite intent.
- 不明: should the optional keys (`fetch_timeout`, `crawl_concurrency`, `max_pages`, `skip_nofollow`,
  `skip_external`, `respect_robots`, `rag_db_path`, `sqlite_timeout`, `sqlite_busy_timeout_ms`) get
  the same required-key treatment, given `config/crawler.toml` ships values for all of them today?
- 不明: is the `"rag-src"` fallback at `crawl_persister.py:51` intentional support for callers that
  build a persister without config, or leftover from when the persister was a module-level function?
  No document names such a caller.

## AI Implementation Instruction
Choose one option and state it in the commit message. Work component by component in the order
`CrawlPersister`, `HttpFetcher`, `CrawlOrchestrator`: for each, replace its `config.get` reads with
explicit constructor arguments supplied from `crawler.py`, run `uv run pytest tests/rag/ingestion -q`,
then delete the matching unread `WebCrawler` attribute. Do not batch all three signature changes into
one edit - the partial-dict test fixtures fail in different ways and each failure is the evidence
that a value moved.

## Traceability
- **Workflow phase**: `python-code-review` (scripts/rag/ingestion crawler review) -> `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-221003
- **Related target files**: `scripts/rag/ingestion/crawler.py`, `scripts/rag/ingestion/orchestrator.py`, `scripts/rag/ingestion/http_fetcher.py`, `scripts/rag/ingestion/crawl_persister.py`, `tests/rag/ingestion/test_crawler_config_validation.py`, `tests/rag/ingestion/test_crawler_network_policy.py`, `docs/21_rag/rag_05_01-configuration-reference.md`
