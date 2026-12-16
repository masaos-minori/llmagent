# The crawler User-Agent string is written in three classes and one doc page, and it reaches the robots request only by accident of the caller's client

## Priority
Medium

## Summary
The same User-Agent literal appears in three class bodies - `crawler.py:58`, `orchestrator.py:66`,
`http_fetcher.py:72` - plus a fourth copy quoted in `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:91`.
The request-header dict is duplicated in two of those classes (`crawler.py:60-65`, `orchestrator.py:68-72`),
and one copy of each is never read: `CrawlOrchestrator` is the only class that builds a client
(`orchestrator.py:113-118`, `headers=self._HEADERS`), while `WebCrawler._HEADERS` and
`HttpFetcher._USER_AGENT` have no use site. Meanwhile `RobotsCache` takes the User-Agent as a constructor
argument for `can_fetch` decisions (`robots.py:52-56`) but its own request sends only a `Host` header
(`robots.py:133-136`), so the User-Agent that decides which rules apply is attached to the robots.txt
request only because the caller's `AsyncClient` happens to carry it (`orchestrator.py:114`).

## Background
The three literals, identical character for character (`verified 2026-12-14`,
`rg -n "RAG-bot" scripts tests docs config`):

```
crawler.py:58        _USER_AGENT = "Mozilla/5.0 (compatible; RAG-bot/1.0; +local)"
orchestrator.py:66   _USER_AGENT = "Mozilla/5.0 (compatible; RAG-bot/1.0; +local)"
http_fetcher.py:72   _USER_AGENT = "Mozilla/5.0 (compatible; RAG-bot/1.0; +local)"
docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:91  "Requests carry the recorded crawler User-Agent
                                                          `Mozilla/5.0 (compatible; RAG-bot/1.0; +local)`"
```

`crawler.py` and `orchestrator.py` also carry identical header dicts:

```
crawler.py:60-65        _HEADERS = {"User-Agent": _USER_AGENT, "Accept-Language": "ja,en;q=0.9",
                                    "Accept-Encoding": "gzip, deflate", "Connection": "keep-alive"}
orchestrator.py:68-72   _HEADERS = {the same four entries}
```

Use sites (all of them, from `rg -n "_USER_AGENT|_HEADERS|headers=" scripts/rag/ingestion`):

| Name | Read by |
|---|---|
| `crawler.py:58 _USER_AGENT` | `crawler.py:61` (its own `_HEADERS`) and `crawler.py:104` (`RobotsCache(self._USER_AGENT)`) |
| `crawler.py:60 _HEADERS` | nothing - no `self._HEADERS` reference exists in `crawler.py` |
| `orchestrator.py:66 _USER_AGENT` | `orchestrator.py:69` (its own `_HEADERS`) |
| `orchestrator.py:68 _HEADERS` | `orchestrator.py:114` - `httpx.AsyncClient(headers=self._HEADERS, ...)` |
| `http_fetcher.py:72 _USER_AGENT` | nothing - `fetch_html` sends `extra_headers` from the conditional lookup (`orchestrator.py:279-284`) and `_request_with_retry` sends `req_headers` (`http_fetcher.py:207-209`); neither consults `_USER_AGENT` |

So one of the three User-Agent copies is entirely unused, and one of the two header dicts is entirely
unused. The headers that actually leave the process come from `orchestrator.py:114` alone.

How a page request gets its User-Agent is therefore indirect: the client carries it, and
`fetch_html`'s `extra_headers` (`http_fetcher.py:97-99`, merged into `req_headers`) only add
`If-None-Match` / `If-Modified-Since` from `get_conditional_headers`.

How a robots.txt request gets its User-Agent is indirect twice over. `RobotsCache._request` sends:

```
133              await client.get(
134                  url,
135                  headers={"Host": host_header},
136                  extensions={"sni_hostname": host_header},
137              )
```

`client` is the caller's (`orchestrator.py:137` passes the crawl client to `fetch_host`). httpx merges
client-level and request-level headers, which was verified locally 2026-12-14 with `httpx.MockTransport`:
a client built with `User-Agent: UA-from-client` and a request built with `Host: example.com` produces an
outgoing request carrying `user-agent: UA-from-client`, `accept-language: ja,en;q=0.9`, and
`host: example.com`. Nothing in `robots.py` states that dependency, and no test in this repository
exercises it: every `AsyncClient` in `tests/rag/ingestion/test_robots.py` is constructed without headers
(`:233`, `:256`, `:279`, `:296`), and `:186` asserts only `kwargs["headers"]["Host"] == "example.com"`.

The User-Agent does have a decision role in `robots.py`: `is_allowed` answers through
`RobotFileParser.can_fetch(self._user_agent, url)` (`robots.py:112-117`), and
`docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:66` describes exactly that - "skips any URL whose
path is `Disallow`ned for the crawler user agent". The value for that decision arrives from
`crawler.py:104`. So the crawler knows which User-Agent it is asking robots.txt about, and does not put
that same User-Agent in the robots.txt request itself.

The only test that ties the values together is `tests/rag/ingestion/test_robots.py:549`:

```
549          assert cache._user_agent == WebCrawler._USER_AGENT
```

which compares two of the three literals. There is no test that a request carries the User-Agent, and no
config key for it: `rg -n -i "user_agent|user-agent" config/*.toml` is empty, so the value is
compile-time-only in four places.

## Problem
- Changing the crawler's identity means editing three class bodies and a documentation page, and the one
  test that could notice a mismatch (`test_robots.py:549`) compares two of the three copies - it would
  pass while `http_fetcher._USER_AGENT` drifted, and it cannot notice the documentation copy at all.
- Two dead identifiers (`crawler.py:60`, `http_fetcher.py:72`) answer "where does the request identity
  come from?" with a misleading survey: a reader who greps `_USER_AGENT` finds three plausible owners and
  has to read each class to discover that exactly one is load-bearing.
- The robots policy is User-Agent-scoped on the decision side and User-Agent-silent on the request side.
  A `robots.txt` that carries different rule sets per User-agent is read as if the crawler's User-Agent
  made the request, but the request's User-Agent is whatever the caller's client sets. Build
  `RobotsCache` with a different `AsyncClient` - which the tests do - and the two sides silently disagree.
- The header set encodes a language preference (`Accept-Language: ja,en;q=0.9`) that affects what content
  a server returns, and it is written twice with no config key, while the crawler's language handling
  (`detect_lang`, the `hint_lang` rules) is entirely about what the crawler *detects* after the response.
  Nothing connects the advertised preference to the detected language, and nothing documents that the
  preference is intentional rather than a leftover default.
- The docs page states the User-Agent as a property of the request boundary ("Requests carry the recorded
  crawler User-Agent"), which is true for page fetches and unstated-but-delegated for robots fetches - the
  kind of claim that reads as complete coverage while one request type is covered by coincidence.

## Reason for Change
- `issues/20261214-221008_crawlrev008_robots-cache-plumbing.md` decides how `RobotsCache` receives its
  collaborators; the User-Agent is the second value it receives (after the cache itself) and the request
  header question belongs to the same rewiring, so the two should not be decided apart.
- `issues/20261214-221003_crawlrev003_crawler-config-parse-duplication.md` decides whether components
  receive values instead of the config dict; a configurable User-Agent is only expressible after that
  decision, and 003's dead-attribute cleanup is where a fourth dead attribute would otherwise be added.
- Constant duplication with an behavior-visible difference is the pattern this batch files elsewhere
  (`issues/20261214-221010_crawlrev010_hop-constants-normalization-duplication.md` for hop constants,
  `issues/20261214-221002_crawlrev002_language-whitelist-duplication.md` for language sets); this is the
  outbound-identity instance, and it is the one a remote server sees.

## Implementation Intent
- Option A (recommended) - one identity, explicit on every request: define `CRAWLER_USER_AGENT` and
  `CRAWLER_REQUEST_HEADERS` once (in `crawler_utils.py`, next to the policy vocabulary `010` is moving
  there), delete `WebCrawler._HEADERS` and `HttpFetcher._USER_AGENT`, have `orchestrator.py:114` use the
  shared constant, and have `crawler.py:104` pass `CRAWLER_USER_AGENT` to `RobotsCache`. Keep
  `WebCrawler._USER_AGENT` only if something outside the package reads it (`012`'s questions cover the
  same class of external-caller assumption).
- Add the User-Agent to the robots request explicitly: `robots.py:133-136` sends
  `headers={"Host": host_header, "User-Agent": self._user_agent}`, so the identity the
  `can_fetch` decision uses is the identity the request presents. This is a visible wire-level change and
  should be its own commit.
- Option B - make the identity configurable: add `user_agent` (and optionally `accept_language`) to
  `config/crawler.toml` with today's values as the fallback, and read them in the one place `003` leaves
  for config reads. Do not take Option B without `003`: two config-reading styles would then both produce
  a User-Agent.
- State the httpx merge dependency in a comment wherever it remains load-bearing (the page-fetch path at
  `orchestrator.py:114`): the conditional-header `extra_headers` reach the wire because the client carries
  the base headers, not because `fetch_html` adds them.
- If `Accept-Language: ja,en;q=0.9` is intentional policy, say so in the crawler documentation next to the
  language-detection description; if it is a default inherited from the original script, change it to
  nothing and say so. It must not stay an undocumented request-side language decision while
  `hint_lang`/`auto` is documented as the language mechanism.

## Target Files or Areas
- `scripts/rag/ingestion/crawler.py` (`:58-65`, `:104`)
- `scripts/rag/ingestion/orchestrator.py` (`:66-72`, `:113-118`)
- `scripts/rag/ingestion/http_fetcher.py` (`:72`, `:97-99`, `:207-209`)
- `scripts/rag/ingestion/robots.py` (`:52-56`, `:112-117`, `:133-136`)
- `scripts/rag/ingestion/crawler_utils.py` (the shared constants' home, shared with `010`)
- `tests/rag/ingestion/test_robots.py` (`:186`, `:233-296`, `:549`), `tests/rag/ingestion/test_crawler_network_policy.py`
- `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` (`:66`, `:91`), `config/crawler.toml` (Option B only)

## Required Changes
- `rg -c "RAG-bot" scripts` is 1 (the shared constant) and `rg -c "RAG-bot" docs/21_rag` stays 1 with the
  quoted value matching it.
- `rg -n "_HEADERS" scripts/rag/ingestion/crawler.py` returns no hit, and `rg -n "_USER_AGENT" scripts/rag/ingestion/http_fetcher.py`
  returns no hit.
- The robots.txt request names the User-Agent it is asking about, in code rather than through the caller's
  client configuration.
- One comment states how the page-fetch request obtains its base headers, and one states how the robots
  request obtains them.

## Constraints
- The User-Agent string's value does not change in this issue: `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:91`
  presents it as the recorded crawler identity, and changing the identity sent to third-party hosts is an
  operator-visible policy change requiring its own decision.
- The four header entries keep their exact values (`Accept-Language: ja,en;q=0.9`, `Accept-Encoding:
  gzip, deflate`, `Connection: keep-alive`) unless the `Accept-Language` question is answered in a separate,
  stated change; `Accept-Encoding` interacts with httpx's own default handling and `Connection: keep-alive`
  interacts with the pinned-connection behavior described at `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:91`.
- Do not change `follow_redirects=False` or the timeout (`orchestrator.py:115-117`) - the hop loop depends
  on them, and `010` and `001` both reason about that loop.
- Keep `RobotsCache.__init__`'s single-argument shape available for existing call sites
  (`robots.py:52-63`'s comment pins that intent, and `tests/rag/ingestion/test_robots.py` constructs it with
  one argument throughout); adding a second parameter is allowed, removing the positional `user_agent` is not.
- `tests/rag/ingestion/test_robots.py:186`'s assertion on the `Host` header must stay green; the new
  User-Agent assertion is added to it, not substituted for it.
- The `Host`/`sni_hostname` pinning pair (`robots.py:133-137`, and the page path's `pinned_url` +
  `sni_hostname` in `http_fetcher.py`) must stay together - adding a header must not disturb the
  extensions argument that carries the TLS server name (`http_fetcher.py:191-209`'s docstring explains why
  it exists).

## Acceptance Criteria
- A test asserts the outgoing robots.txt request carries the same User-Agent string that
  `RobotsCache._user_agent` holds, using a transport that captures sent headers (the
  `httpx.MockTransport` pattern verified 2026-12-14), rather than asserting the `client.get` kwargs only.
- `uv run python -c` style identity check: after the change, `from rag.ingestion.crawler_utils import CRAWLER_USER_AGENT`
  and `WebCrawler._USER_AGENT` (if kept) and `CrawlOrchestrator._USER_AGENT` (if kept) are the same object,
  provable with `is`; a mutation that edits one class body alone now fails a test.
- `uv run pytest tests/rag/ingestion -q` green; `uv run pytest tests/rag -q` matches the 1050-passed
  baseline; `uv run mypy scripts` green at 516 files.
- `rg -n "headers=self._HEADERS|headers=CRAWLER_REQUEST_HEADERS" scripts/rag/ingestion` reports exactly one
  client construction.

## Testing Expectations
- Add the sent-header assertion first, against today's code: a test that builds `RobotsCache` with a client
  that has no User-Agent and asserts what actually goes on the wire. It will show the gap (no User-Agent),
  which is the evidence this issue needs before any change; then add the User-Agent and make the same test
  assert equality with `_user_agent`.
- Add a single-source-of-truth test: `assert WebCrawler._USER_AGENT == CrawlOrchestrator._USER_AGENT == CRAWLER_USER_AGENT`
  (or the surviving names), so a future fourth copy fails a test instead of drifting quietly. Extend
  `tests/rag/ingestion/test_robots.py:514-553` (`TestCrawlerWiring`), which already compares two of them.
- Mutation checks: edit only `crawler.py`'s literal and confirm a test fails; edit only
  `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:91`'s quoted value - no test can fail that one, which
  is the argument for the doc page either quoting the constant's name or being checked by a doc-test, and
  the answer should be recorded in the commit message.
- Keep `tests/rag/ingestion/test_crawler_network_policy.py`'s pinned-connection tests
  (`tests/conftest.py:745-760`'s `getaddrinfo` stubbing seam) unmodified: this issue changes headers, not
  address resolution.

## Documentation Impact
- `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:91`: the User-Agent sentence becomes true of both
  request types once the robots request carries it explicitly; the sentence should then name where the
  value is defined.
- `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:66` (the `Disallow`-for-the-crawler-user-agent
  sentence): confirm it still matches after the request-side change.
- `docs/21_rag/rag_05_01-configuration-reference.md`: only touched under Option B - a `user_agent` key row
  with today's value as the documented default.
- If `Accept-Language` is decided to be intentional policy, it needs one sentence in the crawler document;
  today no page mentions it.

## Out of Scope
- How `RobotsCache` is passed around the crawl - `issues/20261214-221008_crawlrev008_robots-cache-plumbing.md`.
- Whether components take config values or the config dict - `issues/20261214-221003_crawlrev003_crawler-config-parse-duplication.md`.
- The hop constants and hop-target normalization - `issues/20261214-221010_crawlrev010_hop-constants-normalization-duplication.md`.
- The `Accept-Language`/`hint_lang` language-whitelist constants - `issues/20261214-221002_crawlrev002_language-whitelist-duplication.md`
  (the request header and the detection whitelist are different mechanisms and must not be merged).
- Which hops are allowed - `issues/20261214-221001_crawlrev001_cross-host-hop-policy.md`.
- Docstring and CLI-text accuracy - `issues/20261214-221012_crawlrev012_crawler-docstring-cli-claims.md`.

## Dependencies
- Sequence with `issues/20261214-221010_crawlrev010_hop-constants-normalization-duplication.md`: both put
  new module-level constants in `crawler_utils.py`, so the constant-neighborhood layout should be decided
  once. `010`'s consolidation should land first; it is the larger edit and this issue's constants are small.
- Should land after `issues/20261214-221008_crawlrev008_robots-cache-plumbing.md` if `RobotsCache`'s
  construction moves, because `crawler.py:104` is the call site this issue also edits.
- Option B depends on `issues/20261214-221003_crawlrev003_crawler-config-parse-duplication.md`.

## Unresolved Questions
- 不明: is the User-Agent meant to be configurable at all? `config/crawler.toml` has no key for it, while
  `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:91` presents the value as "the recorded crawler
  User-Agent" - recorded in documentation rather than configured. Whether that is deliberate (a stable
  identity operators are told about) or an accident is not written down.
- 不明: should a `robots.txt` request send the crawler's User-Agent? Sending it is what makes per-User-agent
  rule sets meaningful, and it also makes the crawler identifiable to the remote host on the metadata
  request; the current code sends it only through the caller's client. No document states the intent either
  way.
- 不明: is `Accept-Language: ja,en;q=0.9` an intentional part of the crawler's behavior (a Japanese-first
  deployment asking for Japanese content), and should the detected language (`detect_lang`) be compared
  against what was requested? The two mechanisms exist independently today, and no test asserts the header
  value at all.
- 不明: are `Connection: keep-alive` and `Accept-Encoding: gzip, deflate` needed on the pinned path at all,
  given `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:91` emphasizes that each hop is requested
  through a freshly pinned connection with an explicit `sni_hostname`? Their necessity on a pinned
  connection is not discussed anywhere.
- 不明: does anything outside `scripts/rag/ingestion/` construct a crawler component and rely on
  `WebCrawler._HEADERS` or `HttpFetcher._USER_AGENT` being present? Deleting them assumes nothing does, and
  `rg` over `scripts/` and `tests/` shows no reader.

## AI Implementation Instruction
Add the sent-header capture test first and run it unchanged - it documents today's behavior. Then create the
shared constants and delete the two dead identifiers, running `uv run pytest tests/rag/ingestion -q` after
that (no behavior change is expected, so a failure here means something reads them). Add the
`User-Agent` header to `robots.py`'s request in a separate commit, with the wire-level assertion flipped to
expect it in the same commit. Do not touch `follow_redirects`, the timeout, or the `sni_hostname` extension
in the same change.

## Traceability
- **Workflow phase**: `python-code-review` (scripts/rag/ingestion crawler review) -> `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-221013
- **Related target files**: `scripts/rag/ingestion/crawler.py`, `scripts/rag/ingestion/orchestrator.py`, `scripts/rag/ingestion/http_fetcher.py`, `scripts/rag/ingestion/robots.py`, `scripts/rag/ingestion/crawler_utils.py`, `tests/rag/ingestion/test_robots.py`, `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`, `config/crawler.toml`
