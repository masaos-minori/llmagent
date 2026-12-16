## Goal
- Give the crawler's outbound request identity one definition, make the `robots.txt` request state the identity the robots decision answers for, and make the documentation copy of that identity machine-checked instead of untestable.

## Priority
Medium

## Scope
- **In-Scope**:
  - `scripts/rag/ingestion/crawler_utils.py`: `CRAWLER_USER_AGENT` and `CRAWLER_REQUEST_HEADERS` (immutable mapping, the four entries and their values unchanged) as the single definition, placed after crawlrev010's hop vocabulary in the same module.
  - `scripts/rag/ingestion/crawler.py`, `scripts/rag/ingestion/orchestrator.py`, `scripts/rag/ingestion/http_fetcher.py`: the three class-level User-Agent literals and the two class-level header dicts are deleted; the composition root and the single client construction read the shared definition.
  - `scripts/rag/ingestion/robots.py`: the `robots.txt` request sends the identity the `can_fetch` decision answers for, in the request itself; the `Host` + `sni_hostname` pair is unchanged.
  - `tests/rag/ingestion/test_crawler_request_identity.py` (new): sent-header pins for both request types, and the docs-vs-constant agreement pin.
  - `tests/rag/ingestion/test_robots.py`: the one assertion that compares two copies is re-pointed at the single definition.
  - `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`: the request-boundary sentence covers both request types and names the single definition by symbol; one sentence states that the request-side language preference is a separate mechanism from language detection.
- **Out-of-Scope**: how `RobotsCache` is passed around (crawlrev008); config-read style and any `user_agent` or `accept_language` config key (crawlrev003; Option B rejected here); hop constants and hop-target normalization (crawlrev010); the language whitelist and `auto` resolution (crawlrev002); which hops are allowed (crawlrev001); docstring and CLI-text accuracy (crawlrev012); any change to the User-Agent value, `Accept-Language`, `Accept-Encoding`, or `Connection`; `follow_redirects=False` and the client timeout; `tests/rag/ingestion/test_crawler_network_policy.py` stays unmodified.
- **Dependencies**: pairs with crawlrev010 on `scripts/rag/ingestion/crawler_utils.py`, which crawlrev010 fills first (the issue's ordering, kept here); pairs with crawlrev008 on the `crawler.py` composition root and `tests/rag/ingestion/test_robots.py`, and should land after it because crawlrev008 owns the construction site this Plan also edits; pairs with crawlrev002 only on the separation between the request header and the detection whitelist (no shared code); pairs with crawlrev012 on `tests/conftest.py`'s `stub_dns` fixture, read back only. No dependency on `scripts/db/`, `scripts/shared/`, `scripts/mcp_servers/`, or config files.

## Background
The crawler identity exists in four places: three class bodies (`scripts/rag/ingestion/crawler.py`, `scripts/rag/ingestion/orchestrator.py`, `scripts/rag/ingestion/http_fetcher.py`) and one quoted copy in `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`. The request-header dict is written in two class bodies. Verified at the evidence revision:

- `rg -c "RAG-bot" scripts` reports one occurrence in each of the three source files; `docs/21_rag` reports one.
- Only `scripts/rag/ingestion/orchestrator.py` builds a client, and it is the only source of headers that reaches the wire. `WebCrawler._HEADERS` and `HttpFetcher._USER_AGENT` have no reader (consumer scan: `tools/scan_change_consumers.py --seed _HEADERS` finds one use, the client construction; `--seed _USER_AGENT` finds three definitions, their use inside their own dicts, and the composition root's `RobotsCache` call).
- `scripts/rag/ingestion/http_fetcher.py` sends the conditional headers it looks up plus the per-hop `Host`; nothing in it consults its own `_USER_AGENT`.
- `scripts/rag/ingestion/robots.py` answers `can_fetch` with the User-Agent it was constructed with, and its request sends only `Host`. The identity therefore arrives from the caller's client.
- `tests/rag/ingestion/test_robots.py` has one assertion comparing two of the copies (`TestCrawlerWiring`), and its `Host` assertion observes `client.get` call kwargs on an `AsyncMock`, not the wire. Every `AsyncClient` in that module is built without headers. No test anywhere asserts a request's User-Agent.

Step 2 corrections to the Issue's wording:

- The wire gap is not an absent User-Agent. The recorded experiment (`httpx.MockTransport`, and the same result through the `respx` pattern the ingestion tests use) shows: with a client built from `CrawlOrchestrator._HEADERS` the `robots.txt` request carries the crawler identity plus `accept-language`; with a header-less client, as the tests build it, the request carries `python-httpx/0.28.1` — httpx's default identity — and no `accept-language`. So the decision side names the crawler while the request side names httpx, today, whenever the caller is not the orchestrator. The pin must compare the sent identity with the agent the cache answers for, and it fails before the change.
- `Connection: keep-alive` is identical to httpx's default, so it is not load-bearing on either path. `Accept-Encoding: gzip, deflate` is narrower than httpx's default `gzip, deflate, br, zstd`, so that entry does change what a server may return. Both are from the same experiment.
- The Issue's acceptance criterion "reports exactly one client construction" is already true at the evidence revision; the change is that the single construction reads the shared definition.
- No docs gate compares the documentation's quoted identity with the code. `check_docs_consistency.py`'s string-literal check is scoped to event kinds, and its crawler check covers `max_depth` and `max_pages` only; `check_canonical_source_conflicts.py` and `check_canonical_document_prose.py` are green at the evidence revision, and the Canonical Source Registry has no entry for the request identity. The documentation copy is therefore untestable today. The repo does have the precedent for closing this: `tests/agent/memory/test_memory_docs_examples.py` verifies documented behavior against code, so this Plan writes the agreement pin.
- `Accept-Language` provenance: the header block, including `Accept-Language`, is in commit `6b56ecfa1` (initial commit) as a hand-written crawler block; `scripts/rag/ingestion/orchestrator.py`'s copy arrived in `f85ca756a`. It is not an httpx default, which supports reading it as an intended preference rather than a leftover.
- Import graph: `rag.ingestion.crawler_utils` has fan-in 8 and no cycle, and all three consumers of the request identity already import it, so placing the shared definition there adds no import edge.
- Dead-code gates cannot see the two dead names: `vulture --min-confidence 80` reports nothing on these modules, and `ruff`'s selected rules flag unused imports only, not unused class attributes (the same class of finding recorded in crawlrev012).
- Baselines at the evidence revision: `tests/rag` 1050 passed, `tests/rag/ingestion` 514 passed, `tests/rag/ingestion/test_robots.py` 30 passed, mypy green at 512 source files (the Issue says 516).
- Coverage: `scripts/rag/ingestion/crawler.py` and `scripts/rag/ingestion/crawler_utils.py` are in `pyproject.toml`'s `omit` list; `scripts/rag/ingestion/orchestrator.py`, `http_fetcher.py`, and `robots.py` are measured, so the wire change is measured by `diff-cover --fail-under=90`.
- Docstring gate: none of the five source files has a row in `tools/check_docstrings_baseline.txt`; each module docstring must keep the em-dash separator form. Function docstrings are not checked by that gate.
- `tests/rag` is not a `tools/check_test_taxonomy.py` classified area, so the new test file needs no taxonomy marker; `check_test_taxonomy.py` is green at the evidence revision.

## Problem
- One identity has four copies, and a change requires editing three class bodies and a documentation page. The one test that could notice a mismatch compares two of the three literals and would pass while the third drifted; the documentation copy has no executable check at all.
- Two of the five identifiers answer "where does the request identity come from?" with a misleading survey, and neither is visible to the repo's dead-code gates.
- The robots policy is identity-scoped on the decision side and identity-silent on the request side. The recorded experiment shows the two sides disagreeing: the request presents httpx's default when the caller's client is not the orchestrator's, which is what every `robots.txt` test does.
- The header set is written twice with no config key, and its `Accept-Language` entry is a request-side decision that no test pins and no page documents, while the documented language mechanism is about what the crawler detects after the response.
- `tests/rag/ingestion/test_robots.py`'s `Host` pin observes mock call kwargs, so the merge behavior it depends on is asserted nowhere.

## Reason for Change
- The identity is the one crawler value a remote server sees, and per-user-agent rule sets only mean something when the request states the identity the rules were read for.
- crawlrev010 gives the hop vocabulary one home in `scripts/rag/ingestion/crawler_utils.py`; the request identity is the same class of shared vocabulary and has no home yet, so the constant-neighborhood layout should be decided once with it filled.
- crawlrev008 decides how `RobotsCache` receives its collaborators; the User-Agent is the second value it receives, so the request-side identity should not be decided apart from that rewiring.
- The docs copy becoming machine-checked is the only way a fourth copy can fail a test, following the precedent this repository already has.

## Implementation Intent
Order: pins first, single definition second, wire change third (its own commit), prose last.
1. Write `tests/rag/ingestion/test_crawler_request_identity.py` against today's code, green: the `robots.txt` request presents the agent the cache answers for or records that it does not; the page request presents the identity the client carries. Record the experiment output as the gap evidence.
2. Add `CRAWLER_USER_AGENT` and `CRAWLER_REQUEST_HEADERS` to `scripts/rag/ingestion/crawler_utils.py`, delete the five class-level copies, and point the composition root, the client construction, and `tests/rag/ingestion/test_robots.py`'s comparison at the shared definition. Run `uv run pytest tests/rag/ingestion -q`; no behavior change is expected, so a failure here means something reads a deleted name.
3. Add the identity to the `robots.txt` request in `scripts/rag/ingestion/robots.py`, and flip the wire pin to assert equality with the agent the cache answers for, in the same commit.
4. State in comments where the base headers come from on each path: the page request gets them from the client the orchestrator builds; the `robots.txt` request gets the pair it controls explicitly and the rest from the caller's client.
5. Fix the documentation: the request-boundary sentence names both request types and the single definition by symbol, and the request-side language preference gets one sentence stating it is separate from detection. Run the docs gates.

Recommendations taken: Option A. Take it further than the Issue's wording by deleting `WebCrawler._USER_AGENT` and `CrawlOrchestrator._USER_AGENT` as well, because the consumer scan finds no reader outside the package and keeping copies contradicts the single-owner goal. Keep the header values unchanged (constraint) and make the shared mapping immutable, following the `MappingProxyType` precedent already in `scripts/`. Reject Option B: no config key exists, the documentation presents the value as the recorded identity, and a key would create a second way to produce the same identity. Keep the `Accept-Language` entry and document it as an intended preference with its own mechanism; do not compare it with the detected language.

## Requirements
- `REQ-001`: the crawler request identity has one definition in `scripts/rag/ingestion/crawler_utils.py`: `CRAWLER_USER_AGENT`, and `CRAWLER_REQUEST_HEADERS` as an immutable mapping built from it with the four entries and their exact values. The three class-level literals and the two class-level header dicts are deleted, and no class body carries a request identity. The User-Agent value does not change.
- `REQ-002`: `scripts/rag/ingestion/crawler.py` passes `CRAWLER_USER_AGENT` to `RobotsCache`, and `scripts/rag/ingestion/orchestrator.py` builds its client with `CRAWLER_REQUEST_HEADERS`. `follow_redirects=False` and the timeout are unchanged, and the client construction stays the only one in `scripts/`.
- `REQ-003`: `scripts/rag/ingestion/robots.py` sends the identity it answers for in the request itself, so the request-side identity is written in code rather than inherited from the caller's client. The `Host` + `sni_hostname` pair stays, `RobotsCache.__init__` keeps its positional `user_agent`, and every existing one-argument call site still works.
- `REQ-004`: one comment states how the page request obtains its base headers, and one states how the `robots.txt` request obtains them. Both record the httpx merge as the mechanism, not as an accident.
- `REQ-005`: the request-side language preference is documented as a separate mechanism from `detect_lang` and the hint-language rules, with its value unchanged and no config key added, and the existing separation from crawlrev002's whitelist is confirmed.
- `REQ-006`: `tests/rag/ingestion/test_crawler_request_identity.py` pins that both request types present the identity on the wire, that the sent header set is the shared mapping, and that the documentation's quoted identity matches the definition; `tests/rag/ingestion/test_robots.py`'s cross-copy comparison is re-pointed at the single definition. Each pin fails under its recorded mutation check.
- `REQ-007`: `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`'s request-boundary sentence states the identity as a property of both request types and names the single definition by symbol, without canonical-source wording and without a file-location claim; the three read-back docs are confirmed, not edited.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/ingestion/crawler_utils.py` | Modify | Single definition of the crawler request identity (`CRAWLER_USER_AGENT`, `CRAWLER_REQUEST_HEADERS` as an immutable mapping), placed after crawlrev010's hop vocabulary in the same module | REQ-001; AC-1, AC-2 | Three literals and two header dicts verified at the evidence revision; module has fan-in 8 and no cycle (`tools/scan_import_graph.py`); the three consumers already import it, so no new edge; `MappingProxyType` precedent exists in `scripts/`; module is in `pyproject.toml`'s coverage `omit` list and is under the 32768 B gate | `tests/rag/ingestion/test_crawler_request_identity.py` | Verified |
| `scripts/rag/ingestion/crawler.py` | Modify | Delete the class-level identity and header dict; the composition root passes `CRAWLER_USER_AGENT` to `RobotsCache` | REQ-001, REQ-002; AC-1, AC-4 | Consumer scan finds no reader of `WebCrawler._HEADERS`; `WebCrawler._USER_AGENT` is read only by the composition root call and one test assertion; composition root is crawlrev008's construction site, so this row lands after it; coverage-omitted | `tests/rag/ingestion/test_robots.py` (`TestCrawlerWiring`), `tests/rag/ingestion/test_crawler_request_identity.py` | Verified |
| `scripts/rag/ingestion/orchestrator.py` | Modify | Delete the class-level copies, build the single client with `CRAWLER_REQUEST_HEADERS`, and state in a comment that this is where the page request's base headers come from | REQ-001, REQ-002, REQ-004; AC-1, AC-3, AC-5 | Verified as the only client construction in `scripts/`; the sent-header experiment shows the identity and `accept-language` reach the wire only through this construction; `follow_redirects` and the timeout unchanged | `tests/rag/ingestion/test_crawler_request_identity.py`, `tests/rag/ingestion/test_crawler_network_policy.py` (unmodified) | Verified |
| `scripts/rag/ingestion/http_fetcher.py` | Modify | Delete the unused class-level identity; state that the request it sends carries the conditional headers plus the per-hop `Host` and inherits the base set from the caller's client | REQ-001, REQ-004; AC-1, AC-5 | Verified dead: `fetch_html` merges `extra_headers` from the conditional lookup and `_request_headers` adds only `Host`; the `sni_hostname` extension and its docstring stay unchanged | `tests/rag/ingestion/test_crawler_redirects.py`, `tests/rag/ingestion/test_crawler_integration.py` (read back, unmodified) | Verified |
| `scripts/rag/ingestion/robots.py` | Modify | The `robots.txt` request sends `User-Agent` alongside the `Host` header, so the request names the identity the `can_fetch` decision answers for; one comment records which headers it controls and which come from the caller | REQ-003, REQ-004; AC-3, AC-6 | Verified that the request sends only `Host` today and that `is_allowed` answers through `can_fetch(self._user_agent, url)`; the `Host` + `sni_hostname` pair and `__init__`'s positional `user_agent` stay; the module is covered, so the changed lines are measured | `tests/rag/ingestion/test_crawler_request_identity.py`, `tests/rag/ingestion/test_robots.py` | Verified |
| `tests/rag/ingestion/test_crawler_request_identity.py` | New (create) | Sent-header pins for both request types, the sent header set, and the docs-vs-definition agreement, written before the changes | REQ-006; AC-3, AC-6, AC-7 | No test asserts a request User-Agent today; `test_robots.py`'s existing `Host` pin observes mock kwargs, not the wire; `respx` is the pattern the ingestion test modules already use, and `tests/agent/memory/test_memory_docs_examples.py` is the precedent for a docs-vs-code pin; `tests/rag` is not a classified test-taxonomy area | itself | Verified |
| `tests/rag/ingestion/test_robots.py` | Modify | Re-point the one cross-copy comparison at the single definition; keep the `Host` pin and the mocked-client tests unmodified | REQ-006; AC-4, AC-7 | Verified single assertion in `TestCrawlerWiring`; file baseline 30 passed at the evidence revision; crawlrev003, crawlrev004, crawlrev008, and crawlrev010 also target this file in other regions | this file before and after, with the count unchanged | Verified |
| `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` | Modify | The request-boundary sentence covers both request types and names the single definition by symbol; one sentence states the request-side language preference is separate from detection | REQ-005, REQ-007; AC-8, AC-9 | Verified current wording; the same sentence already names `crawler_utils.resolve_and_classify()`, so naming a symbol is the accepted style on this page; no docs gate compares a quoted identity with code today | `uv run python tools/check_docs_quality.py`, `check_docs_structure.py`, `check_docs_content_policy.py`, `check_docs_consistency.py --domain rag`, plus the new docs pin | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/rag/ingestion/crawler_utils.py` (crawlrev010's hop vocabulary) | The constants must sit in the same constant neighborhood and follow the same public naming style that crawlrev010 established | REQ-001 |
| `tests/agent/memory/test_memory_docs_examples.py` | Precedent for a test that checks documentation against code, the pattern the new docs pin follows | REQ-006, AC-7 |
| `tests/conftest.py` | `stub_dns` is the resolution seam the `robots.txt` pins use; its docstring is edited by crawlrev012, so it is read back here, not edited | REQ-006 |
| `pyproject.toml` | Coverage `omit` lists two of the source rows, so `diff-cover` measures only the three covered source rows and the test file | Validation plan |
| `tools/check_docstrings_baseline.txt` | None of the five source files has a row today, so each module docstring must keep the separator form | REQ-001, AC-9 |
| `config/crawler.toml` | Confirms there is no identity key; Option B is rejected, so the file is not edited | REQ-005, Assumptions |
| `docs/21_rag/rag_05_01-configuration-reference.md` | Read-back only: touched only under Option B, which is rejected here | REQ-005, AC-9 |
| `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md` | Read-back only: its module overview for `crawler_utils.py` lists four concerns and already omits crawlrev010's vocabulary, so this Plan does not add a fifth concern claim there | AC-9 |
| `docs/21_rag/rag_05_04-error-handling-reference.md` | Read-back only: confirms it makes no request-header claim | AC-9 |

## Acceptance Criteria
- `AC-1` (REQ-001): `rg -c "RAG-bot" scripts` reports 1 (the shared definition) and the class bodies in the three former files carry no identity or header dict; `CRAWLER_REQUEST_HEADERS` is an immutable mapping whose four values are the values recorded at the evidence revision.
- `AC-2` (REQ-001): `rg -n "_HEADERS" scripts/rag/ingestion/crawler.py` and `rg -n "_USER_AGENT" scripts/rag/ingestion/http_fetcher.py` return no hit, and the same greps return no hit for the two class attributes in `crawler.py` and `orchestrator.py`.
- `AC-3` (REQ-003): the `robots.txt` pin asserts the sent identity equals the agent the cache answers for, not the `client.get` kwargs; before the change the same test documents the gap with the recorded output (`python-httpx/0.28.1`), and the assertion is flipped in the commit that adds the header, with the recorded output in the commit message.
- `AC-4` (REQ-002, REQ-006): `rg -n "headers=self._HEADERS|headers=CRAWLER_REQUEST_HEADERS" scripts/rag/ingestion` reports one client construction, and that construction uses the shared definition; the mutual `Host`/`sni_hostname` pins in `tests/rag/ingestion/test_robots.py` and `tests/rag/ingestion/test_crawler_network_policy.py` pass unmodified apart from the recorded re-point.
- `AC-5` (REQ-004): two recorded comments state the header origin on each path, and each names the merge as the mechanism.
- `AC-6` (REQ-003, REQ-006): `RobotsCache.__init__` keeps its positional `user_agent`, every existing one-argument call site in `tests/rag/ingestion/test_robots.py` still runs, and the page-path pin shows the identity on the wire through the client construction.
- `AC-7` (REQ-006): the docs pin fails when only the documentation's quoted identity is edited, and fails when the definition is edited without the docs, which is the recorded answer to the Issue's untestable-copy question.
- `AC-8` (REQ-005): one sentence in the crawler document states the request-side preference and that it is not the detection mechanism; no page states it as the language mechanism, and `check_canonical_document_prose.py` stays green with no new warning on the edited line.
- `AC-9` (all): `uv run pytest tests/rag/ingestion -q` is green with the recorded delta (`tests/rag/ingestion` 514 plus the new file's tests, `test_robots.py` unchanged at 30); `uv run pytest tests/rag -q` matches the 1050 baseline plus the added tests; `uv run mypy scripts` is green at 512 source files; `uv run ruff check`, `uv run bandit -c pyproject.toml -r scripts`, `PYTHONPATH=scripts uv run lint-imports` (10 kept contracts), `uv run python tools/check_docstrings.py` with no new baseline row, `check_test_taxonomy.py`, `check_module_size.py`, and the docs gates are green.

## Tests
- New file `tests/rag/ingestion/test_crawler_request_identity.py`, written first and green against today's code:
  - `robots.txt` wire pin: a client built without headers (the shape the existing robots tests use) shows that the sent identity is not the agent the cache answers for. Written as a characterization pin that is green against today's code, with the recorded experiment output as the evidence, and the same test asserts agreement with `cache._user_agent` in the commit that adds the header.
  - Page-path wire pin: a one-URL crawl through `WebCrawler` under `respx` asserts the sent identity and one header from the shared mapping, which is the only executable guard that the client construction carries them.
  - Docs agreement pin: the quoted identity in `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` equals the definition, following the precedent in `tests/agent/memory/test_memory_docs_examples.py`.
  - Definition-agreement pin: the cache built through the composition root holds the same object as the definition (`is`), which replaces the copy-to-copy comparison.
- `tests/rag/ingestion/test_robots.py`: the `TestCrawlerWiring` comparison is re-pointed at the definition; the `Host` pin, the mocked-client pins, and the hop pins are not touched.
- Mutation checks (recorded as validation evidence, not left in the suite):
  - Remove `headers=CRAWLER_REQUEST_HEADERS` from the client construction — the page-path pin must fail.
  - Remove the identity entry from the `robots.txt` request headers — the `robots.txt` pin must fail.
  - Remove `Accept-Language` from the shared mapping — the sent header-set assertion must fail.
  - Edit only the documentation's quoted value — the docs pin must fail. This is the gap the Issue recorded as untestable, and the pin is the answer.
  - Edit the definition's value alone: no equality pin can fail, because every pin compares through the definition. Recorded as the limit of single-owner testing; the value itself is protected by the constraint, not by a test.
- Coverage: `scripts/rag/ingestion/crawler.py` and `crawler_utils.py` are coverage-omitted; `orchestrator.py`, `http_fetcher.py`, and `robots.py` are measured, so `diff-cover --fail-under=90` measures the wire change. Recorded, not worked around.

## Documentation Impact
- Edit `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`: the request-boundary sentence becomes true of both request types once the `robots.txt` request carries the identity, and it names the single definition by symbol rather than by file, consistent with the same sentence's existing naming of `crawler_utils.resolve_and_classify()`. One sentence states that the `Accept-Language` preference is a request-side mechanism and is not the language-detection mechanism.
- Read back, no edit: `docs/21_rag/rag_05_01-configuration-reference.md` (touched only under Option B, which is rejected), `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md` (its module overview already omits crawlrev010's vocabulary, so no fifth concern claim is added here), `docs/21_rag/rag_05_04-error-handling-reference.md` (makes no request-header claim).
- The Canonical Source Registry has no entry for the request identity, so no registry row is added; the docs sentence must not use canonical or authoritative wording, which `check_canonical_document_prose.py` flags.
- `docs/` content is written in English per `rules/skill-runtime.md` Output language.

## Assumptions
- The User-Agent value, and the four header entries with their values, do not change in this Plan (issue constraint). Changing the identity sent to third-party hosts is an operator-visible policy decision for a separate issue.
- `Accept-Language` is treated as an intended request-side preference on the evidence that it has been in the crawler's hand-written header block since the initial commit and is not an httpx default. If the owner decides it is a leftover, removing it is a behavior change that needs its own issue, because it changes what servers may return.
- `Connection: keep-alive` is kept even though it equals httpx's default, because the constraint fixes the values; the redundancy is recorded as an observation.
- `CRAWLER_REQUEST_HEADERS` is a `MappingProxyType` mapping; `httpx.AsyncClient(headers=...)` accepts a mapping and mypy is green on that form, verified with a recorded probe.
- Order assumption: crawlrev010's constants land first in `crawler_utils.py`, and crawlrev008's construction site lands first, so this Plan edits a region those plans leave behind. Compatibility does not remove the recorded pairs.
- Step 8b overlap judgments (`tools/finalize_plan.py --stage post-freeze`, 7 findings, all judged compatible): `scripts/rag/ingestion/crawler_utils.py` — this Plan adds two constants after crawlrev010's hop vocabulary, which is the region 010 fills first, and adds nothing that 002, 011, or 012 write there; `scripts/rag/ingestion/crawler.py` — this Plan deletes class attributes and edits one call site, and the other plans touch its imports, docstring, or constructor arguments, so the only ordering that matters is 008's construction site; `scripts/rag/ingestion/orchestrator.py` — the client construction this Plan edits is not a region any of the other ten plans touches; `scripts/rag/ingestion/http_fetcher.py` — a dead attribute deletion plus a comment, disjoint from 001, 003, 006, and 010; `scripts/rag/ingestion/robots.py` — the request headers this Plan writes are disjoint from 008's docstring row and 010's constant deletion; `tests/rag/ingestion/test_robots.py` — this Plan re-points one assertion, while 003, 004, 008, and 010 change fixtures, imports, or other assertions, and 008 may restructure the same test class, so landing after 008 keeps the re-point on the post-008 shape; `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` — this Plan writes one sentence in the request-boundary bullet, while 001, 004, 006, and 010 write other bullets of the same page. `tools/compute_plan_dependency_order.py` places this Plan at position 13 with no gating edge, only overlap notes.
- Testmon state is present (3.4 days old); the impact set is the consumer-scan candidate list plus the recorded baselines.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Is the crawler identity meant to be configurable at all? | No config key exists, and no document states whether "the recorded crawler User-Agent" is a deliberate stable identity or an accident | Recommendation recorded and taken: no. Option B is rejected — a key would create a second way to produce the same identity, and the docs already present the value as a recorded identity rather than a setting. If configurability is wanted it needs its own decision with its own value-change risk | False |
| UNK-02 | Should the `robots.txt` request send the crawler's identity? | No document states the intent either way; no test exercises it today | Recommendation recorded and taken: yes. The decision side already names the identity, and the recorded experiment shows the request side presenting httpx's default whenever the caller is not the orchestrator, so the two sides disagree today. Sending it makes per-user-agent rule sets meaningful and makes the crawler identifiable on the request | False |
| UNK-03 | Is `Accept-Language: ja,en;q=0.9` intentional policy, and should the detected language be compared with what was requested? | No test pins the header value; no page mentions it | Recommendation recorded and taken: treat as intentional (provenance: hand-written in the initial commit, copied later), document it as a request-side preference with no link to detection, and do not add a comparison — the detection whitelist is crawlrev002's owner and the two mechanisms must not be merged | False |
| UNK-04 | Are `Connection: keep-alive` and `Accept-Encoding` needed on the pinned path? | Their necessity on a pinned connection is discussed nowhere | Recommendation recorded and taken: keep both. `Connection` equals httpx's default, so it changes nothing; `Accept-Encoding` is narrower than httpx's default and does change what a server may return, so it is a real decision that must not be dropped silently. Recorded as an observation, not a change | False |
| UNK-05 | Does anything outside `scripts/rag/ingestion/` rely on the deleted class attributes? | Nothing in the repository can prove absence of an external caller | Recommendation recorded and taken: delete all five copies. Consumer scan finds no reader in `scripts/` or `tests/`, no document names them, and no MCP tool or operator script imports them. The single test that reads one copy is re-pointed, which is the enforced consumer set | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/ingestion/crawler_utils.py` | Modify | Medium: single definition of the value every outbound request carries | 2 | High (86% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/crawler.py` | Modify | Medium: composition root imported by 8 test modules | 1 | High (93% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/orchestrator.py` | Modify | Medium: its single client construction is the only source of headers reaching the wire and feeds the pinned hop path | 0 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/http_fetcher.py` | Modify | Medium: its request path is reached by the orchestrator loop and the pinned-address fixtures | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/robots.py` | Modify | Medium: the wire change alters what a third-party host receives and the module answers fail-closed policy decisions | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_crawler_request_identity.py` | Create | Low: new pins for one requirement | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/rag/ingestion/test_robots.py` | Modify | Low: one re-pointed assertion | 2 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` | Modify | Low: two sentences in one documentation page | 1 | High (100% single author) | not applicable (rsynced) |

Blast radius basis (author judgment, supplied to `tools/fill_affected_areas.py --blast` in this cycle): the request identity is what a remote host sees, so the module that defines it is Medium. `scripts/rag/ingestion/orchestrator.py` is Medium because its single client construction is the only source of headers that reaches the wire and it feeds the pinned hop path, which is security-relevant. `scripts/rag/ingestion/robots.py` is Medium because the wire change alters what a third-party host receives and the module answers fail-closed policy decisions. `scripts/rag/ingestion/http_fetcher.py` is Medium because its request path is reached by the orchestrator loop and by the pinned-address test fixtures. `scripts/rag/ingestion/crawler.py` is Medium as the composition root imported by 8 test modules. `tests/rag/ingestion/test_robots.py` is Low (one re-pointed assertion); the new test file and the docs row are Low. `scripts/`, `tests/`, and `docs/` are rsynced whole by `deploy/deploy.sh`, so the deleted class attributes and the new wire behavior arrive on the deployed side with the same rsync. Churn, Bus Factor, and `deploy.sh Impact` are the tool's mechanical columns, measured at the evidence revision.

## Design
- Path B: eight targets across source, tests, and docs, with one wire-level change to a third-party request and one deletion of five public class attributes; the four Path B analyses ran per `skills/issue-to-plan/workflow-path-b.md`.
- Import graph: `rag.ingestion.crawler_utils` has fan-in 8 and no cycle (`tools/scan_import_graph.py`, the authority in this cycle because `pyan3` is not installed), and `crawler.py`, `orchestrator.py`, `http_fetcher.py`, `link_discovery.py`, `content_extractor.py`, `language_resolver.py`, `crawl_persister.py`, and `robots.py` already import it. Adding the shared definition adds no edge; deleting the class attributes removes no edge.
- Consumer scan: `CrawlOrchestrator._HEADERS` — one consumer, the client construction; `WebCrawler._HEADERS` — no consumer; `HttpFetcher._USER_AGENT` — no consumer; `WebCrawler._USER_AGENT` — its own dict entry, the composition root, and one test assertion; `CrawlOrchestrator._USER_AGENT` — its own dict entry only. These are candidates, not proof of absence.
- Data ownership: the request identity moves to `scripts/rag/ingestion/crawler_utils.py`, which already owns the policy point and crawlrev010's hop vocabulary, and which every consumer already imports. Per-hop values stay where they are: `Host` stays a per-request value in `http_fetcher.py`'s `_request_headers` and in `robots.py`'s `_request`; conditional headers stay in the conditional lookup; the accepted-content-type and body gates stay unchanged. The language whitelist stays crawlrev002's owner, so the request-side preference is documented as a separate mechanism rather than merged.
- Public contracts: `RobotsCache.__init__` keeps its positional `user_agent` and optional allowlist; `fetch_html` keeps its signature and its merged-headers behavior; the client construction keeps its timeout and `follow_redirects=False`. The observable change is one request header on the `robots.txt` path: the identity is now the value the cache answers for instead of whatever the caller's client carried. The observable deletions are five class attributes that no in-repo caller reads.
- Error handling and lifecycle: nothing in the outcome table, retry loop, fail-closed rows, or hop policy changes. `tests/conftest.py`'s `stub_dns` fixture keeps patching `BaseEventloop`'s `getaddrinfo`, which is the seam the pins use; the pins that read the wire use a mock transport, as the existing ingestion modules do.
- Predictable fallout checks: `check_docstrings.py` must stay green with no new baseline row for any of the five source files; `check_test_taxonomy.py` is unaffected because `tests/rag` is not a classified area; `check_module_size.py` is unaffected (`crawler_utils.py` grows by two definitions, `crawler.py`, `orchestrator.py`, and `http_fetcher.py` shrink); `vulture --min-confidence 80` and `ruff` cannot see the deleted names today, which is why the deletion is a human decision recorded in UNK-05; `bandit -c pyproject.toml` reports nothing for these modules; `lint-imports` reports the same 10 kept contracts; `check_canonical_document_prose.py` must stay green on the edited sentence, so the wording avoids canonical-source terms; `check_docs_consistency.py --domain rag` is green at the evidence revision and its crawler check does not cover the identity.
- Test baseline at the evidence revision: `tests/rag` 1050 passed, `tests/rag/ingestion` 514 passed, `tests/rag/ingestion/test_robots.py` 30 passed; mypy green at 512 source files.

## Implementation steps
1. **Phase 1: Pins**
   - [ ] Write `tests/rag/ingestion/test_crawler_request_identity.py` (wire pins for both request types, the sent header set, the docs agreement) and record the experiment output as the gap evidence. Run `uv run pytest tests/rag/ingestion/test_crawler_request_identity.py -q`; the `robots.txt` pin is a characterization pin that documents today's wire state, so the file is green before Phase 3. Run each mutation check and record which test fails for each (REQ-006; AC-3, AC-6, AC-7).
2. **Phase 2: Single definition**
   - [ ] Add `CRAWLER_USER_AGENT` and `CRAWLER_REQUEST_HEADERS` to `scripts/rag/ingestion/crawler_utils.py`, delete the five class-level copies, point the composition root, the client construction, and `tests/rag/ingestion/test_robots.py`'s comparison at the shared definition, and re-point the new file's pins to it. Run `uv run pytest tests/rag/ingestion -q`; a failure here means something reads a deleted name (REQ-001, REQ-002, REQ-006; AC-1, AC-2, AC-4).
3. **Phase 3: Wire change**
   - [ ] Add the identity to `scripts/rag/ingestion/robots.py`'s request and flip the `robots.txt` pin to assert equality with the agent the cache answers for, in the same commit, with the recorded experiment output in the commit message. Run `uv run pytest tests/rag/ingestion/test_robots.py tests/rag/ingestion/test_crawler_request_identity.py -q` (REQ-003; AC-3, AC-6).
4. **Phase 4: Header-origin statements**
   - [ ] Add the two comments: one at the client construction stating that the page request's base headers come from the client, one in `robots.py`'s request stating which headers it controls and which it inherits. Run `uv run pytest tests/rag/ingestion -q` (REQ-004; AC-5).
5. **Phase 5: Documentation**
   - [ ] Edit `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`: the request-boundary sentence covers both request types and names the single definition by symbol; add the one sentence separating the request-side language preference from detection. Read back the three read-back docs; run the docs gates (REQ-005, REQ-007; AC-8, AC-9).
6. **Phase 6: Verification and deployment hand-off**
   - [ ] Run the impact set plus `uv run pytest tests/rag -q`, `uv run mypy scripts`, `uv run ruff check`, `uv run bandit -c pyproject.toml -r scripts`, `PYTHONPATH=scripts uv run lint-imports`, `uv run python tools/check_docstrings.py`, `check_test_taxonomy.py`, `check_module_size.py`, `check_canonical_document_prose.py`, and the coverage run with `uv run diff-cover --fail-under=90` (`rules/toolchain.md` §7), confirming the coverage omission of the two source rows is recorded (AC-9).
   - [ ] Hand-off to `skills/deploy/SKILL.md` for the `scripts/` change: the change is committed and pushed first, and deploying is the user's decision (approval gate); `deploy.sh` rsyncs `scripts/` whole, so the deployed crawler sends the identity on the `robots.txt` path with the same rsync. The wire change is observable to third-party hosts, so the hand-off names it as the deploy-time delta.

### Release units
N/A: no release unit beyond Phase 3, which is its own commit because it changes what a third-party host receives. Phase 1's `robots.txt` pin is red until Phase 3 lands, and that is recorded in the plan rather than left as a failing test in a committed state; the pins that pass today are committed with Phase 1.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/rag/ingestion/test_crawler_request_identity.py` | New pins, run before the changes | `uv run pytest tests/rag/ingestion/test_crawler_request_identity.py -q` | Green except the `robots.txt` wire pin, which is red before Phase 3 with the recorded output; each mutation check fails one test |
| `scripts/rag/ingestion/crawler_utils.py` | Read-back greps plus the pins | `rg -c "RAG-bot" scripts`; `rg -n "MappingProxyType" scripts/rag/ingestion/crawler_utils.py` | `rg -c` reports 1; the definition is the immutable mapping |
| `scripts/rag/ingestion/crawler.py`, `scripts/rag/ingestion/orchestrator.py`, `scripts/rag/ingestion/http_fetcher.py` | Read-back greps after the deletion | `rg -n "_HEADERS|_USER_AGENT" scripts/rag/ingestion`; `rg -n "headers=CRAWLER_REQUEST_HEADERS" scripts/rag/ingestion` | No hit on the deleted names; one client construction, using the shared definition |
| `scripts/rag/ingestion/robots.py` | Wire pin plus existing mocked pins | `uv run pytest tests/rag/ingestion/test_robots.py tests/rag/ingestion/test_crawler_request_identity.py -q` | Green; the `Host` pin and the `sni_hostname` pin pass unmodified |
| `tests/rag/ingestion/test_robots.py` | Before/after count | `uv run pytest tests/rag/ingestion/test_robots.py -q` | 30 passed before and after, with one assertion re-pointed |
| `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` | Docs gates after the edit | `uv run python tools/check_docs_quality.py`, `check_docs_structure.py`, `check_docs_content_policy.py`, `check_docs_consistency.py --domain rag`, `check_canonical_document_prose.py` | Green; the sentence covers both request types and the new docs pin agrees with the definition |
| Whole change | Import contract | `PYTHONPATH=scripts uv run lint-imports` | 10 kept contracts, unchanged |
| Whole change | Docstring gate | `uv run python tools/check_docstrings.py`, `uv run python tools/fix_docstring_paths.py --dry-run` | Green, no new baseline row |
| Whole change | Diff-scoped coverage | `uv run pytest tests/rag -q --cov` then `uv run diff-cover --fail-under=90` | Meets the threshold on the three measured source rows and the test row; the two coverage-omitted rows are recorded, not worked around |

## Risks
- **Risk**: the wire change alters what a third-party host receives, so an operator-facing behavior changes even though no value changes → **Mitigation**: the identity string itself is unchanged per the constraint, the change is one commit, and the deploy hand-off names it as the deploy-time delta.
- **Risk**: the single-owner pins compare through the definition, so a change to the definition's value cannot fail a test → **Mitigation**: recorded as the limit of single-owner testing; the docs pin is the only executable check that catches drift between the code value and the documented value, and the value is protected by the constraint.
- **Risk**: the `robots.txt` pin is a characterization pin, so the wire change could land without the assertion being flipped → **Mitigation**: the flip is in the same commit as the wire change, and the recorded mutation check that removes the identity entry from the request headers fails the flipped assertion.
- **Risk**: deleting five public class attributes assumes no caller outside the repository, which nothing in the repository can prove → **Mitigation**: `tests/` is the enforced consumer set, no `scripts/` module reads the names, and the decision is recorded in UNK-05 with the consumer-scan basis rather than derived from a dead-code tool that cannot see them.
- **Risk**: `Accept-Language` is documented as intentional on provenance evidence only, and the intent may be an accident → **Mitigation**: the plan documents the mechanism and the separation from detection without asserting the ja-first choice as policy; the value stays as recorded, and the intent question is left in UNK-03 for the owner.
- **Risk**: `Connection: keep-alive` is redundant with httpx's default, so keeping it preserves a value that does nothing → **Mitigation**: recorded, not removed, because the constraint fixes the values; removal would be a separate decision.
- **Risk**: `crawler_utils.py` is described as pure function utilities, so adding request identity there expands its scope → **Mitigation**: crawlrev010 already put shared hop vocabulary in the same module, so the module is already the shared-vocabulary home; the ordering is recorded in `Dependencies`, and the module's docs overview is read back rather than re-scoped here.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Pins | Pending | — | — | |
| 2 | Single definition | Pending | — | — | |
| 3 | Wire change | Pending | — | — | |
| 4 | Header-origin statements | Pending | — | — | |
| 5 | Documentation | Pending | — | — | |
| 6 | Verification and deployment hand-off | Pending | — | — | |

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
- **Source issue**: issues/20261214-221013_crawlrev013_user-agent-headers-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261216-172118
- **Evidence revision**: 5cd716dbeaf52aa531244ef5fe6a1c0f700a29c1
- **Related target files**: `scripts/rag/ingestion/crawler_utils.py`, `scripts/rag/ingestion/crawler.py`, `scripts/rag/ingestion/orchestrator.py`, `scripts/rag/ingestion/http_fetcher.py`, `scripts/rag/ingestion/robots.py`, `tests/rag/ingestion/test_crawler_request_identity.py`, `tests/rag/ingestion/test_robots.py`, `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Implementation Intent, Option A; confirmed at Step 2: three literals and two dicts verified, consumer scan shows two dead identifiers, `MappingProxyType` precedent verified, mypy probe green | `scripts/rag/ingestion/crawler_utils.py` | 2 | AC-1, AC-2 | `rg -c "RAG-bot" scripts`, read-back greps, the definition-agreement pin | Confirmed by repository evidence |
| REQ-002 | Implementation Intent, Option A plus Constraints; confirmed at Step 2: the single client construction and the unchanged `follow_redirects` and timeout | `scripts/rag/ingestion/crawler.py`, `scripts/rag/ingestion/orchestrator.py` | 2 | AC-4 | pins plus read-back grep | Confirmed by repository evidence |
| REQ-003 | Implementation Intent, second bullet; confirmed at Step 2 by the recorded experiment showing the wire identity is httpx's default when the caller is not the orchestrator | `scripts/rag/ingestion/robots.py` | 3 | AC-3, AC-6 | the wire pin, existing `Host` and `sni_hostname` pins | Confirmed by repository evidence |
| REQ-004 | Implementation Intent, third bullet; confirmed at Step 2: `fetch_html` merges conditional headers and `_request_headers` adds only `Host`, so the base set comes from the client | `scripts/rag/ingestion/orchestrator.py`, `scripts/rag/ingestion/robots.py` | 4 | AC-5 | comment read-back | Confirmed by repository evidence |
| REQ-005 | Implementation Intent, fourth bullet plus Documentation Impact; confirmed at Step 2: no test pins the header value, no page mentions it, provenance commit `6b56ecfa1` shows it is hand-written, `f85ca756a` copied the block | `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` | 5 | AC-8 | docs gates, read-back of `rag_05_01` and `rag_05_04` | Confirmed by repository evidence |
| REQ-006 | Testing Expectations; confirmed at Step 2: no test asserts a request identity, `test_robots.py`'s `Host` pin observes mock kwargs, precedent for a docs-vs-code pin exists, `tests/rag` is not a classified taxonomy area | `tests/rag/ingestion/test_crawler_request_identity.py`, `tests/rag/ingestion/test_robots.py` | 1 | AC-3, AC-6, AC-7 | the four pins, five mutation checks | Confirmed by repository evidence |
| REQ-007 | Documentation Impact; confirmed at Step 2: the request-boundary sentence is the only docs copy, no docs gate compares it with code, the Canonical Source Registry has no entry for the identity | `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` | 5 | AC-8, AC-9 | docs gates, `check_canonical_document_prose.py` | Confirmed by repository evidence |
