# Issue 221008: the robots cache reaches the orchestrator through a private attribute and the three enforcement sites have three different preconditions

**Type**: Internal improvement
**Path**: B

## Goal

- Give `CrawlOrchestrator` the `RobotsCache` as a named constructor collaborator with no default, delete the cross-module private-attribute read in `crawl_site()`, let the orchestrator read its own field instead of threading the value through its own private signatures, and state each enforcement site's load precondition once in `scripts/rag/ingestion/robots.py`.

## Priority

Medium

## Scope

- **In-Scope**:
  - `scripts/rag/ingestion/orchestrator.py`: `CrawlOrchestrator.__init__` gains `robots_cache` as a required named argument stored as the orchestrator's own field; the `getattr` read of another object's leading-underscore attribute is deleted; the eager start-host fetch reads the field; the three internal signatures (`_drain_queue_to_tasks()`, `_process_crawl_url_async()`, `_discover_links_of_unchanged_page()`) read the field instead of taking the value as a parameter.
  - `scripts/rag/ingestion/crawler.py`: the composition root passes the constructed cache to both `LinkDiscovery` and `CrawlOrchestrator`, from one construction.
  - `tests/rag/ingestion/test_robots.py`: the two `CrawlOrchestrator` fixtures pass the cache as an argument, the patch seam stops going through `LinkDiscovery`'s private attribute, and two new pins are added (construction without the argument, and the orchestrator acting on its own field when `LinkDiscovery` has no cache).
  - `scripts/rag/ingestion/robots.py`: `is_allowed()` gets the docstring it does not have, and the three site preconditions are written once instead of being implied by three guard clauses.
- **Out-of-Scope**:
  - Which site owns the robots decision for a redirect hop — crawlrev001 decides the rule; this Plan decides only who carries the cache.
  - The crawl-session state object (queue, visited set, budget, connection) — crawlrev009.
  - `_REDIRECT_STATUS` / `_MAX_ROBOTS_HOPS` consolidation and the three hop-URL normalizations — crawlrev010.
  - Giving `RobotsCache` the configured `allowed_private_hosts` allowlist (recorded as an intentional fail-closed choice).
  - The `fetch_host` alias, its delegation to `ensure_host`, and renaming either call site — the landed ragrev014 decision.
  - Removing the enqueue pre-filter, which is a documented design element.
  - `HttpFetcher`'s two per-call `robots_cache` parameters — the shape decision belongs to crawlrev009 and is recorded once there, not twice; see UNK-02.
- **Dependencies**: lands after crawlrev003, which already rewrites `CrawlOrchestrator.__init__` into named arguments and already owns the two `test_robots.py` construction fixtures; states the direction crawlrev009 must follow for the remaining carriers; must match the hop-site rule crawlrev001 decides, so it lands after that Plan.
  - **Depends on**: `plans/20261215-235722_crawlrev003_crawler-config-parse-duplication.md` | phase all | that Plan replaces this file's `config: dict` parameter with named constructor arguments and re-pins the same two `tests/rag/ingestion/test_robots.py` fixtures; the new cache argument is added to the constructor shape that Plan defines, and the two rows must not be executed against each other's expected file state.
  - **Depends on**: `plans/20261215-231242_crawlrev001_cross-host-hop-policy.md` | phase all | that Plan makes the hop path load the hop host's parser before consulting `is_allowed()`. The single precondition statement written here is only true in its final form after that change, so writing it before would state future behavior as current and leave a stale claim with no owner.

## Background

`RobotsCache` is constructed once in `scripts/rag/ingestion/crawler.py`'s crawl method and injected into `LinkDiscovery` only. `CrawlOrchestrator` never receives it as a constructor input: `CrawlOrchestrator.__init__` takes the five collaborators and the parsed values, and `CrawlOrchestrator.crawl_site()` recovers the cache with `getattr(self._link_discovery, "_robots_cache", None)` before using it for the eager start-host fetch and passing it by hand through the loop. From `crawl_site()` the value is carried through five signatures: three orchestrator methods (`_drain_queue_to_tasks()`, `_process_crawl_url_async()`, `_discover_links_of_unchanged_page()`) and two `HttpFetcher` methods (`fetch_html()`, `_hop_policy()`).

The policy is consulted at three sites, and each site assumes a different precondition about whether the host's parser is already loaded:

| Site | Guard | Loads the parser first? |
|---|---|---|
| `scripts/rag/ingestion/link_discovery.py` `LinkDiscovery.should_enqueue_link()` | `self._robots_cache is not None and not self._robots_cache.is_allowed(next_url)` | No — enqueue-time pre-filter |
| `scripts/rag/ingestion/orchestrator.py` `CrawlOrchestrator._process_crawl_url_async()` | `await robots_cache.ensure_host(url_origin, client)` then `not robots_cache.is_allowed(url)` | Yes |
| `scripts/rag/ingestion/http_fetcher.py` `HttpFetcher._hop_policy()` | `robots_cache is not None and not robots_cache.is_allowed(url)` | No — the hop path never calls `ensure_host()` |

`RobotsCache.is_allowed()` answers `True` for a host with no cached parser, so the first and third sites are allow-by-default by construction; the first is safe only because the second re-checks every URL before its request. That shape is documented as intended, and the redundancy of the pre-filter is a recorded decision. What no single statement records is which site loads before consulting.

## Problem

- The `CrawlOrchestrator.crawl_site()` `getattr` read is the only read of another module's leading-underscore attribute in `scripts/rag/ingestion` (`rg -n "getattr\(" scripts/rag/ingestion` returns only it, checked in Step 3). The `getattr` default makes it fail silently: a `CrawlOrchestrator` built with a `LinkDiscovery` that has no cache skips the eager start-host fetch, which is exactly the failure the eager fetch exists to prevent, and `mypy` cannot see the read through `getattr`.
- Three sites with three preconditions make `is_allowed()`'s contract unreadable at the call site: the same call is authoritative in `_process_crawl_url_async()` and vacuous in `_hop_policy()` and `should_enqueue_link()`. The `is_allowed()` docstring does not exist, and no statement anywhere names the per-site precondition; the tests encode the difference only in their names.
- Five signatures carry one collaborator through the loop, so every new crawl-stage function must remember to add the parameter.
- The issue's stated reason for the private read does not hold: it says the import is runtime and that the `getattr` is what prevents a cycle. Both modules that take the cache as an annotation import `RobotsCache` inside a `TYPE_CHECKING` block (`scripts/rag/ingestion/link_discovery.py`, `scripts/rag/ingestion/http_fetcher.py`), and `scan_import_graph.py` reports no cycle touching `rag.ingestion.robots` (`robots` fan-in 4, fan-out 1, only `rag.ingestion.crawler_utils`). The `getattr` exists only because `crawl_site()` has no parameter for the cache. The issue's Background and Options contradict each other on this point.
- Two claims in the issue are inaccurate as written: `is_allowed()` is not the only public method in `scripts/rag/ingestion/robots.py` without a docstring (`fetch_host()` has none either), and the `mypy` baseline is 512 source files at the evidence revision, not 516.
- `docs/21_rag/rag_05_03-logging.md` has no robots rows at HEAD, so the issue's assumption that the two robots log names live there is not supported; no new log is added by this Plan, so the section needs no row.

## Reason for Change

- The composition root already holds the value and already constructs both objects, so the private read is the only unplumbed collaborator in a package that otherwise injects everything.
- crawlrev001 cannot be implemented without deciding which site owns the hop-time robots decision, and the single precondition statement written here is the place that decision is recorded once.
- The plumb count recorded here is the direction crawlrev009 must follow: collaborators stay constructor fields, per-crawl state becomes the session object.

## Implementation Intent

- Add `robots_cache` to `CrawlOrchestrator.__init__` as a required named argument, with no default, so construction cannot silently omit the collaborator; keep the guard semantics (`None` means the policy is off).
- Delete the `getattr` and read the field; drop the parameter from the orchestrator's own three signatures, since the orchestrator is the loop that owns them.
- Keep `HttpFetcher`'s per-call parameters unchanged: the fetcher's shape is crawlrev009's decision, and changing `fetch_html()`'s public signature would move 13 test call sites in three files for a decision that must be taken once.
- Put the single precondition statement in `scripts/rag/ingestion/robots.py`, the module all three sites consult, and add the missing `is_allowed()` docstring; the documentation keeps citing the module and does not restate the per-site detail.
- Keep the outcome table, the fail-closed rows, the log names, the opt-in default, and the pre-filter untouched.

## Requirements

- `REQ-001`: `CrawlOrchestrator.__init__` takes `robots_cache: RobotsCache | None` as a required named argument with no default, stored as the orchestrator's own field, in the named-argument form crawlrev003 defines.
- `REQ-002`: `crawl_site()` no longer reads another object's leading-underscore attribute; the eager start-host fetch runs from the injected field, and no module in `scripts/rag/ingestion` reads a leading-underscore attribute of another module.
- `REQ-003`: the three orchestrator-internal signatures read `self._robots_cache` instead of taking the value as a parameter; the two `HttpFetcher` parameters stay per-call, and each remaining per-call carrier is explained by a comment stating why it is per-call rather than per-collaborator.
- `REQ-004`: `RobotsCache.is_allowed()` has a docstring stating the allow-by-default answer and that the method never loads a parser itself, and `scripts/rag/ingestion/robots.py` states once which site loads before consulting and which site may answer allow-by-default; the hop-site clause is written in the form crawlrev001's rule produces.
- `REQ-005`: `tests/rag/ingestion/test_robots.py` pins the injection through the constructor rather than through `LinkDiscovery`'s private attribute, keeps the assertion that the eager fetch happens before the BFS loop, and adds the two pins the old wiring could not express: construction without the argument raises `TypeError`, and an injected cache is used even when `LinkDiscovery` was built without one.
- `REQ-006`: the outcome table, the fail-closed rows, the log names and levels, the opt-in `respect_robots = false` default, the allowlist ownership, and the enqueue pre-filter are unchanged.
- `REQ-007`: the changed tests assert on observable behavior (call order, refusal before request, raised `TypeError`), not on another object's private attribute; the two `CrawlOrchestrator` fixtures are the only construction changes and their supplied values stay the same.

## Implementation Target Files

**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/ingestion/orchestrator.py` | Modify | Add the required named `robots_cache` argument and the field, delete the cross-module `getattr`, and read the field in the three internal signatures instead of taking the parameter | `REQ-001`, `REQ-002`, `REQ-003` / AC-1, AC-2, AC-3, AC-8 | `CrawlOrchestrator.crawl_site()` is the only `getattr(` in `scripts/rag/ingestion` (`rg -n` read in Step 3) and the only cross-module leading-underscore read there; `crawl_site()` is also the eager start-host fetch site, and its call sites are inside the same method and `_drain_queue_to_tasks()`; the three signatures are `_drain_queue_to_tasks()`, `_process_crawl_url_async()`, `_discover_links_of_unchanged_page()`; the fetch-time guard in `_process_crawl_url_async()` is the site that loads first; `radon cc` reports `crawl_site` at C (11) and the class at B (7) before any change (checked in Step 5); the module is 14309 B against the 32768 B gate (checked in Step 5) | `tests/rag/ingestion/test_robots.py` | Verified |
| `scripts/rag/ingestion/crawler.py` | Modify | The composition root passes the one constructed cache to both `LinkDiscovery` and `CrawlOrchestrator` | `REQ-001` / AC-1, AC-8 | `WebCrawler`'s crawl method constructs the cache and injects it into `LinkDiscovery` only, and constructs `CrawlOrchestrator` in the same method, so the value is already in scope (read in Step 2); `scan_change_consumers.py --seed robots_cache` finds no other construction site in `scripts/` | `tests/rag/ingestion/test_robots.py` | Verified |
| `tests/rag/ingestion/test_robots.py` | Modify (test re-pinning and two additions) | The two `CrawlOrchestrator` fixtures must pass the cache as a constructor argument, the patch seam must move off `LinkDiscovery`'s private attribute, and the two new pins replace the private-attribute assertions in the affected tests | `REQ-005`, `REQ-007` / AC-5, AC-7, AC-8 | `TestOrchestratorEagerFetch` and `TestOrchestratorRobotsGuard` are the only `CrawlOrchestrator` constructions outside `crawler.py` (checked in Step 3); `TestOrchestratorEagerFetch` patches through `disc._robots_cache`, and `TestCrawlerWiring` and `TestOrchestratorEagerFetch` read that attribute; `test_fetch_called_before_loop_when_cache_present`, the assertion named by the issue's Constraints, must keep its meaning | itself | Verified |
| `scripts/rag/ingestion/robots.py` | Modify (docstring only) | Add `is_allowed()`'s missing docstring and the single statement of the three site preconditions | `REQ-004`, `REQ-006` / AC-4, AC-6, AC-8 | `RobotsCache.is_allowed()` has no docstring and is the method all three sites consult; `RobotsCache.fetch_host()` also has none, so the issue's "only public method" claim is disconfirmed (checked in Step 2); `tools/check_docstrings_baseline.txt` has no row for this file, and `RobotsCache`'s class docstring is the module's existing single-place statement; the module is 7617 B against the 32768 B gate (checked in Step 5) | `tests/rag/ingestion/test_robots.py` | Verified |

## Reference Files

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/rag/ingestion/link_discovery.py` | It keeps its own cache field and the enqueue pre-filter; the precondition statement written in `scripts/rag/ingestion/robots.py` must describe its site as an allow-by-default consult that never loads | `REQ-004`; `scripts/rag/ingestion/orchestrator.py` |
| `scripts/rag/ingestion/http_fetcher.py` | Its two per-call parameters stay unchanged in this Plan; the hop-site guard must be read so the precondition statement matches the code as crawlrev001 leaves it | `REQ-003`, `REQ-004` |
| `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` | Read to confirm the eager-start-host and per-host lazy-loading sentence still describes where the code does it; no edit, because the per-site detail lives in `scripts/rag/ingestion/robots.py` and docs cite the module | `REQ-004` |
| `docs/21_rag/rag_05_01-configuration-reference.md` | Read to confirm the allowlist-ownership statement is unchanged | `REQ-006` |
| `docs/21_rag/rag_05_03-logging.md` | Read to confirm no row is needed: no log name changes and no new loud failure is introduced under the recommended option | `REQ-006`, UNK-03 |

## Acceptance Criteria

- `AC-1` (`REQ-001`): `CrawlOrchestrator.__init__` has a `robots_cache` parameter with no default, and `scripts/rag/ingestion/crawler.py` passes the constructed instance to both collaborators from one construction.
- `AC-2` (`REQ-002`): `rg -n "getattr\(" scripts/rag/ingestion` returns no hit, and no module in that package reads another module's leading-underscore attribute.
- `AC-3` (`REQ-003`): `rg -c "robots_cache" scripts/rag/ingestion/orchestrator.py` drops from 14 to at most 10, and every remaining occurrence is either the field, the guard that reads it, or a `HttpFetcher` call argument whose per-call shape is stated by a comment.
- `AC-4` (`REQ-004`): `RobotsCache.is_allowed()` has a docstring that states the allow-by-default answer, that it never loads a parser, and which site is responsible for loading first; `scripts/rag/ingestion/robots.py` carries the three-site statement exactly once.
- `AC-5` (`REQ-005`): `uv run pytest tests/rag/ingestion/test_robots.py -q` is green, `TestOrchestratorEagerFetch` still asserts the eager fetch happens before the BFS loop, and the new pins assert `TypeError` on construction without the argument and the eager fetch with an injected cache when `LinkDiscovery` has none.
- `AC-6` (`REQ-006`): the outcome-table tests in `TestRobotsCache` pass unmodified, `uv run pytest tests/rag -q` matches the 1050 passed baseline at the evidence revision, and `config/crawler.toml` keeps `respect_robots = false`.
- `AC-7` (`REQ-007`): no test changed by this Plan asserts on another object's private attribute.
- `AC-8` (all): `uv run mypy scripts` is green at 512 source files, `PYTHONPATH=tools uv run lint-imports` keeps the 10 contracts, `uv run python tools/check_docstrings.py` reports no new violation, and `uv run ruff check` is clean.

## Tests

- `REQ-005`: re-pin `TestOrchestratorEagerFetch._orchestrator()` and `TestOrchestratorRobotsGuard._orchestrator()` so the cache enters through the constructor; patch the injected instance's public method instead of `disc._robots_cache`. Keep each pin's asserted behavior: fetch before the loop when a cache is present, no robots action when the policy is off, one `ensure_host()` per host, refusal before the request.
- `REQ-005` new pins: (a) constructing `CrawlOrchestrator` without `robots_cache` raises `TypeError`; (b) an orchestrator injected with a cache and a `LinkDiscovery` built without one still issues the start-host fetch — the pin the old wiring could not express.
- `REQ-005` mutation check: delete the eager-fetch call and confirm `TestOrchestratorEagerFetch` fails; if it passes, the test does not pin the eager fetch.
- `REQ-003`: run `uv run pytest tests/rag/ingestion/test_robots.py -q` after each signature change rather than batching, per the issue's implementation instruction.
- Impact set: `tests/rag/ingestion/test_robots.py` plus the eight `crawler.py` test modules that construct `WebCrawler` through the changed composition root (`tests/rag/ingestion/test_crawler_integration.py`, `test_crawler_config_validation.py`, `test_crawler_redirects.py`, `test_crawler_retry_boundary.py`, `test_crawler_targets_file.py`, `test_ingestion_freshness.py`, `test_crawl_persister_lang.py`), then `uv run pytest tests/rag -q` and `diff-cover` with `--fail-under=90`.
- Coverage baseline at the evidence revision: `scripts/rag/ingestion/orchestrator.py` 99% (line 176 uncovered), `scripts/rag/ingestion/robots.py` 100%, `scripts/rag/ingestion/crawler.py` covered through 8 test modules; `tests/rag/ingestion -q` is 514 passed.

## Documentation Impact

- N/A: no `docs/*.md` requires updating. `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` (RAG pipeline spec, `docs/00_index.md` Document References by Task) already records the eager start-host load and the per-host lazy load, and the per-site precondition statement belongs in `scripts/rag/ingestion/robots.py`, which that doc cites. `docs/21_rag/rag_05_03-logging.md` needs a row only if the owner chooses the runtime-validation option in UNK-03; under the recommended option no log is added.

## Assumptions

- Step 2 verification: the construction and wiring lines, the three enforcement sites and their preconditions, the absence of an `is_allowed()` docstring, and the single cross-module private read were each confirmed against the source at the evidence revision. The import-coupling claim, the "only public method without a docstring" claim, the 516-file `mypy` baseline, and the assumed logging-doc rows were disconfirmed as recorded in Problem.
- `ruff`'s `select` is `E, W, F, I, UP, BLE001`, so the TYPE_CHECKING import rule the issue cites is not an enforced repository rule; no lint change is required. `PLC0415` is excluded, so moving a parameter does not create a lint finding.
- `pyproject.toml`'s `check_docstrings.py` scope is module-level docstrings only, so adding a method docstring neither creates nor removes a baseline row; `tools/check_docstrings_baseline.txt` has no `robots.py` row (checked in Step 5).
- `pyan3` is not installed, so `grimp` via `tools/scan_import_graph.py` is the graph authority for this cycle; `universal-ctags` is not installed. `pip-audit` and `ss` are not applicable: no dependency upgrade, no DB or MCP change, no persisted state.
- The carrier reduction is taken inside the orchestrator only, because the `HttpFetcher` shape is crawlrev009's decision and the direction recorded here is that collaborators stay constructor fields while per-crawl state becomes the session object.
- Step 8b overlap judgment (report-only, judged here): three findings name this Plan. All are **compatible**.
  - `scripts/rag/ingestion/crawler.py` (with crawlrev002, crawlrev003, crawlrev004, crawlrev006): the other plans change the CLI `choices` derivation, the single config read and the component construction shape, the `max_depth` value passed to `LinkDiscovery`, and the module docstring citation. This Plan adds one keyword argument at the composition root, so no design contradicts another on that file.
  - `scripts/rag/ingestion/orchestrator.py` (with crawlrev002, crawlrev003, crawlrev004, crawlrev005, crawlrev006): the other plans change the language-guard source, the constructor's value arguments and its config fallbacks, the depth-bound owner and its unreachable clause, the import blocks and inert `E402` pragmas, and the session-connection lookup. This Plan adds a collaborator argument and removes three parameters, which is a different region of the same file.
  - `tests/rag/ingestion/test_robots.py` (with crawlrev003 and crawlrev004): crawlrev003 changes the constructor call shape of the same two fixtures and crawlrev004 changes the `LinkDiscovery` construction arguments, while this Plan adds one argument and moves the patch seam. The assertions each Plan pins describe the same behavior.
  - Compatibility does not remove the ordering requirement: crawlrev003 defines the constructor shape this Plan adds to, and crawlrev001 decides the hop-site rule the precondition statement here must match, so both are recorded as `Depends on` bullets.
- Step 3d step-to-row mapping: steps 1 through 4 each name their own row's path in a body line, so the tool's Work Items rows read steps 1, 2, 3, and 4 and those four steps are recorded `In Progress`. Step 5 runs the gates and the read-back and step 6 is the deployment hand-off; both name the rows only in their headings, so they carry no Work Items row and stay `Pending`, reported as unmapped. No `Plan Gap` finding: each of the four rows is modified by a step.
- Formatting note for the generated documents: `tools/check_workitem_traceability.py` reads a path in a `### Companion test files` bullet as a declared companion, and this Plan's test row is its own target row rather than a companion of the code rows, so the `N/A` lines in the documents for rows 1 and 4 name the row, not the path. With the paths removed the coverage check reports 4 rows, 4 documents, 0 companions covered.
- `check_test_taxonomy.py` classifies only `tests/agent` and `tests/shared`, so the re-pinned test file carries no taxonomy registration.
- Step 3a adversarial verification at the current HEAD `db23b905449831377cebaae5b075e1ec3c0f16d2` (evidence revision `5cd716dbeaf52aa531244ef5fe6a1c0f700a29c1`): every mechanical claim re-reads green. The single `getattr(` hit is `scripts/rag/ingestion/orchestrator.py:135`; `rg -c "robots_cache" scripts/rag/ingestion/orchestrator.py` is `14`; `radon cc` reports `crawl_site` C (11) and the class B (7); the four target files are 14309 B, 9805 B, 7617 B, 23560 B; `bandit` reports 0 findings for the three source files; `vulture --min-confidence 80` reports nothing; `tools/check_docstrings_baseline.txt` has no `scripts/rag/ingestion/robots.py` row; `tools/check_module_size_baseline.txt` has no row for any target file, so no baseline row moves; the import-graph counts match (robots fan-in 4 fan-out 1, link_discovery 2/2, http_fetcher 2/3, orchestrator 1/8, no cycle); `uv run mypy scripts` is green at 512 source files, `PYTHONPATH=tools uv run lint-imports` keeps the 10 contracts, `uv run python tools/check_mock_patch_targets.py` and `uv run python tools/check_test_taxonomy.py` report nothing, and `uv run pytest tests/rag/ingestion -q` and `uv run pytest tests/rag -q` are 514 and 1050 passed. The three enforcement guards, the absence of the `is_allowed()` docstring, `fetch_host()`'s missing docstring, the two `TYPE_CHECKING` imports (`scripts/rag/ingestion/link_discovery.py:18`, `scripts/rag/ingestion/http_fetcher.py:28`), the single construction of `RobotsCache` at `scripts/rag/ingestion/crawler.py:104`, and the injected-into-`LinkDiscovery`-only wiring at `scripts/rag/ingestion/crawler.py:109` all read as claimed.
- Corrected claim: the Tests impact set is `tests/rag/ingestion/test_robots.py` plus the seven other `crawler.py` test modules that construct `WebCrawler`, not eight. `rg -l "WebCrawler\(" tests/rag/ingestion/` returns eight files at HEAD, and one of them is `tests/rag/ingestion/test_robots.py` itself, which is the row the bullet already names; the seven listed names are the rest.
- Corrected basis: `tests/rag/ingestion/test_robots.py` contains no `patch(` call literal, so `tools/check_mock_patch_targets.py` stays green because the affected tests assign spy functions to the injected instances rather than patching a module-level name. The recorded basis in Predictable fallout checks (a new test patching a module-level name `scripts/rag/ingestion/crawler.py` imports at runtime) does not apply to this Plan; the checker's scope is `patch("module.Symbol")` literals in `tests/`.
- Corrected measurement: `.testmondata` is 3.9 days old at the current HEAD, not 3.2 days, so the impact set is still read from `tools/scan_blast_radius.py` rather than a fresh testmon run.
- `AC-3` arithmetic note: `scripts/rag/ingestion/orchestrator.py` has 14 matching lines at HEAD. Deleting the `getattr` line and the three parameters and the two call-site arguments that pass the value leaves 8 lines (`scripts/rag/ingestion/orchestrator.py:136`, `scripts/rag/ingestion/orchestrator.py:137`, `scripts/rag/ingestion/orchestrator.py:269`, `scripts/rag/ingestion/orchestrator.py:272`, `scripts/rag/ingestion/orchestrator.py:273`, `scripts/rag/ingestion/orchestrator.py:283`, `scripts/rag/ingestion/orchestrator.py:288`, `scripts/rag/ingestion/orchestrator.py:345`); the new field assignment and the `REQ-003` comment bring the count to `10`, so the acceptance criterion is satisfied only when a single comment line names `robots_cache` and covers both remaining per-call carriers. One comment per carrier reads `11`. The generated procedure states one comment at the first remaining per-call use site.
- Label correction: Phase 5 cites `AC-3b`, which is not in Acceptance Criteria. The documentation read-back is a Reference Files confirmation for `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`, whose eager-start-host sentence at `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:56` and `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:57` matches the code at HEAD; the generated procedure records it as a reference read-back, not as an acceptance criterion.
- Execution-order caveat: at the current HEAD `CrawlOrchestrator.__init__` still takes `config: dict` at `scripts/rag/ingestion/orchestrator.py:82`, because crawlrev003's procedure exists but is not executed, and the two fixtures still pass `config={...}` at `tests/rag/ingestion/test_robots.py:377` and `tests/rag/ingestion/test_robots.py:445`. The `Depends on` bullet already records the shape dependency, so this is carried into the generated procedure as the state the executor sees first.
- Step 8b overlap judgment at the current HEAD (report-only, judged here): the findings that name this Plan now come only from plans not yet processed, and all are **compatible**.
  - `scripts/rag/ingestion/crawler.py` (with crawlrev011, crawlrev012, crawlrev013): crawlrev011 repoints import lines only, crawlrev012 corrects the module docstring and the argparse description, and crawlrev013 replaces the class-level identity with the shared constant at the same composition-root call that constructs the cache. This Plan adds one keyword argument to that construction, so no design contradicts another; crawlrev013 records that its row lands after this Plan's construction site.
  - `scripts/rag/ingestion/orchestrator.py` (with crawlrev009, crawlrev010, crawlrev011, crawlrev013): crawlrev009 states in its own `Depends on` bullet that it takes this Plan's decision as frozen and holds no session field for the cache, so its session reduction and this Plan's parameter removal are the same change seen from two plans, not two designs; crawlrev010 changes only the origin spelling, crawlrev011 repoints import blocks and keeps the two internal carriers that are not the cache, and crawlrev013 changes the client construction and the class-level header copies.
  - `scripts/rag/ingestion/robots.py` (with crawlrev010, crawlrev013): crawlrev010 deletes the private hop constant and resolves hops through the shared resolver, and crawlrev013 records which headers the robots request sends. This Plan writes the docstring and the single precondition statement, a different region, and crawlrev010's hop change is consistent with the precondition form this Plan writes.
  - `tests/rag/ingestion/test_robots.py` (with crawlrev010, crawlrev013): crawlrev010 re-pins three `should_enqueue_link` assertions in `TestLinkDiscoveryRobots` at `tests/rag/ingestion/test_robots.py:327`, `tests/rag/ingestion/test_robots.py:343`, and `tests/rag/ingestion/test_robots.py:357`; crawlrev013 re-points one cross-copy comparison at `tests/rag/ingestion/test_robots.py:549`. That assertion sits inside `test_respect_robots_true_injects_cache`, which is also one of the tests this Plan rewrites because it reads `crawler.link_discovery._robots_cache` at `tests/rag/ingestion/test_robots.py:547`. The two are compatible only if this Plan re-expresses the wiring pin as a behavior pin and keeps the identity comparison in the form crawlrev013 re-points; deleting it would remove the assertion crawlrev013's row expects to survive. Recommended, and carried into the generated procedure: this Plan changes how the test obtains the cache, not what the identity assertion compares.

## Unknowns

| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Does `LinkDiscovery` own the cache, or is it a crawl-level collaborator both receive? | No recorded decision in `docs/` or an ADR; the composition root injects it into one object only | Recommended: the composition root owns construction and hands the same instance to both, because the enqueue pre-filter is documented as intended and both sites need it; recorded in Design | False |
| UNK-02 | Should `HttpFetcher` hold the cache as a constructor field instead of taking it per call? | No document states the intent; the issue itself defers it to crawlrev009 | Recommended: keep the per-call parameters in this Plan and let crawlrev009 decide the shape once; the direction this Plan states is that collaborators stay constructor fields | False |
| UNK-03 | What should the "fail loudly" mechanism be for a policy-on crawl with no cache? | The issue's Testing Expectation assumes a runtime failure, but `None` is the documented off state and the orchestrator cannot read `respect_robots` without the config dict, which crawlrev003's facade decision forbids | Recommended: no runtime validation; make the argument required with no default, which turns the silent skip into a construction error, and pin it with the `TypeError` test | False |
| UNK-04 | Which name should new call sites use, `ensure_host()` or `fetch_host()`? | Production uses one of each in the same method family; no recorded convention | Recommended: `ensure_host()` for new call sites, no change to the existing call sites in this Plan, since the delegation is a landed decision and `TestRobotsCache` exercises the alias | False |
| UNK-05 | Should `docs/21_rag/rag_05_03-logging.md` gain a robots row for the two existing robots logs? | The file has no robots rows at HEAD, so the issue's assumption that the names live there is unsupported | Recommended: no documentation change; only UNK-03's runtime-validation option would require a row | False |

## Affected areas

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/ingestion/orchestrator.py` | Modify | Medium | 0 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/crawler.py` | Modify | Low | 1 | High (93% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_robots.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/robots.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |

Blast radius basis (author judgment, supplied to `tools/fill_affected_areas.py --blast` in this cycle): the orchestrator row is Medium because its public constructor contract changes for one production caller and two test fixtures and three internal signatures change; `scripts/rag/ingestion/crawler.py` is Low because one keyword argument is added at the composition root although 8 test modules execute it; the test row is test-only and the `scripts/rag/ingestion/robots.py` row is docstring-only with 4 importers. Churn and Bus Factor are the tool's mechanical columns, measured at the evidence revision. `scripts/` and `tests/` are rsynced as a whole by `deploy/deploy.sh` and no `cp` line changes.

## Design

- Path B: four files, a public constructor contract change, and a cross-module boundary decision; the import graph and historical analysis were run per `skills/issue-to-plan/workflow-path-b.md`.
- Import graph (`tools/scan_import_graph.py`, the authority in this cycle because `pyan3` is not installed): `rag.ingestion.robots` fan-in 4, fan-out 1, no cycle touching the named modules; `rag.ingestion.link_discovery` fan-in 2, fan-out 2; `rag.ingestion.http_fetcher` fan-in 2, fan-out 3; `rag.ingestion.orchestrator` fan-in 1, fan-out 8. Adding a constructor argument in `crawler.py` adds no import edge, and `lint-imports` has no contract that mentions `robots`, so the layering rule cannot be affected by the change.
- Consumer scan (`tools/scan_change_consumers.py --seed _robots_cache` and `--seed robots_cache`): direct consumers are `scripts/rag/ingestion/link_discovery.py` (its own field and guard), `scripts/rag/ingestion/orchestrator.py` (the read to delete), `scripts/rag/ingestion/crawler.py` (the construction), and five test reads of the private attribute. Each is recorded as a target row, a reference row, or a stated not-affected reason: `link_discovery.py` is not affected because its own field and guard stay; the five test reads are the re-pinned assertions.
- Owner decision (UNK-01): the cache is a crawl-level collaborator handed to both sites by the composition root. `LinkDiscovery` keeps its field because the enqueue pre-filter is documented as intended; the orchestrator keeps its own field because the eager start-host fetch is its own concern. No single site becomes the policy owner — centralization stays out of scope, and only the precondition statement is written once.
- Required argument with no default is the design that satisfies the issue's "fail loudly" expectation without runtime validation: the silent skip becomes a construction failure, and `None` remains the documented meaning of "policy off". Tests assert `TypeError` for the missing argument, which is the construction contract, not a private attribute.
- The single precondition statement lives in `scripts/rag/ingestion/robots.py` because all three sites consult `is_allowed()`; the documentation cites the module and does not restate the per-site table, which is the convention the plan batch already applies to the crawler policy section.
- Predictable fallout checks: module size gate — the four target files are 14309 B, 9805 B, 7617 B, 23560 B, all under the 32768 B ceiling, and the change shrinks the orchestrator, so no baseline row moves. `bandit` reports 0 findings for the four files and `vulture --min-confidence 80` reports nothing, so no suppression or dead-name row is created. `tools/check_docstrings_baseline.txt` has no row for `scripts/rag/ingestion/robots.py`, and the checker validates module docstrings only. `tools/check_mock_patch_targets.py` stays green because the new test patches a module-level name that `scripts/rag/ingestion/crawler.py` imports at runtime. No pinned count, tool inventory, or generated block reads the changed signatures. Testmon state is present (3.2 days old), so the impact set was read from `scan_blast_radius.py` rather than from a fresh testmon run.

## Implementation steps

1. **Phase 1: Orchestrator collaborator injection** (row 1)
   - [ ] In `scripts/rag/ingestion/orchestrator.py`, add `robots_cache` as a required named argument to `CrawlOrchestrator.__init__` and store it as the orchestrator's own field, in the named-argument form crawlrev003 defines (`REQ-001`).
   - [ ] In `scripts/rag/ingestion/orchestrator.py`, delete the `getattr` read and make the eager start-host fetch use the field; comment the remaining per-call `HttpFetcher` carriers as per-call rather than per-collaborator (`REQ-002`, `REQ-003`).
2. **Phase 2: Composition-root wiring** (row 2)
   - [ ] In `scripts/rag/ingestion/crawler.py`, pass the one constructed cache to both `LinkDiscovery` and `CrawlOrchestrator` (`REQ-001`).
3. **Phase 3: Re-pin and add the pins the old wiring could not express** (row 3)
   - [ ] In `tests/rag/ingestion/test_robots.py`, fix the two `CrawlOrchestrator` fixtures and the patch seam so the cache enters through the constructor, one signature at a time, so the assertions that survive mean the same behavior (`REQ-005`, `REQ-007`).
   - [ ] Add to `tests/rag/ingestion/test_robots.py` the `TypeError` construction pin and the injected-cache-with-no-`LinkDiscovery`-cache pin; run `uv run pytest tests/rag/ingestion/test_robots.py -q` after each change (`REQ-005`).
4. **Phase 4: Single precondition statement** (row 4)
   - [ ] In `scripts/rag/ingestion/robots.py`, add `is_allowed()`'s docstring and the three-site precondition statement in the form crawlrev001's rule produces; do not restate the outcome table (`REQ-004`, `REQ-006`).
5. **Phase 5: Verification** (rows 1, 2, 3 and 4)
   - [ ] Run `uv run ruff format --check`, `uv run ruff check`, `uv run mypy scripts`, `PYTHONPATH=tools uv run lint-imports`, `uv run python tools/check_docstrings.py`, and `uv run python tools/check_mock_patch_targets.py`.
   - [ ] Run the impact set listed in Tests, the mutation check on the eager-fetch call, then the full-suite coverage run and `diff-cover` with `--fail-under=90` (`AC-4`, `AC-5`, `AC-7`).
   - [ ] Read back the acceptance-criteria `rg` counts (`AC-2`, `AC-3`) and confirm `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`'s eager-load sentence still matches the code (`AC-3b`).
6. **Phase 6: Deployment hand-off** (rows 1, 2, 3 and 4)
   - [ ] Hand off to `skills/deploy/SKILL.md`: `scripts/` and `tests/` are rsynced as a whole and no `cp` line changes; a `scripts/` change reaches the running ingestion path only after `tools/manage_binaries.py check` and the rebuild or process restart the skill requires. No persisted state is touched. The prerequisite is that the change is committed and pushed first, and deploying is the user's decision.
   - [ ] Record in the commit message the option taken (constructor collaborator with no default, orchestrator-internal carriers removed, `HttpFetcher` parameters deferred to crawlrev009) and the recorded recommendations for UNK-01 through UNK-05.

### Release units

**Unit**: the injected collaborator and its wiring | **Phases**: 1, 2, 3 | **Reason**: a required constructor argument with no default breaks `scripts/rag/ingestion/crawler.py` and the two `tests/rag/ingestion/test_robots.py` fixtures until the wiring and the fixtures are updated in the same change, so no phase in the unit passes validation on its own. Phase 4 is docstring-only and can be validated alone; Phase 5 and Phase 6 run after the unit.

## Validation plan

| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/orchestrator.py` | Unit (construction contract) and integration (the real `crawl_site()` body through `TestOrchestratorRobotsGuard`) | `uv run pytest tests/rag/ingestion/test_robots.py -q`, `uv run mypy scripts` | Green; `rg -n "getattr\(" scripts/rag/ingestion` empty; `rg -c "robots_cache"` at most 10 |
| `scripts/rag/ingestion/crawler.py` | Integration through the 8 test modules that construct `WebCrawler` | `uv run pytest tests/rag/ingestion -q` | 514 passed, including the unchanged `TestCrawlerWiring` flag pins |
| `tests/rag/ingestion/test_robots.py` | Unit pins on observable behavior; mutation check on the eager-fetch call | `uv run pytest tests/rag/ingestion/test_robots.py -q` with the eager-fetch call deleted, then restored | The eager-fetch pin fails with the call deleted and passes with it restored |
| `scripts/rag/ingestion/robots.py` | Docstring check plus the outcome-table regression tests run unmodified | `uv run python tools/check_docstrings.py`, `uv run pytest tests/rag -q` | No new violation; 1050 passed |
| Whole change | Diff-scoped coverage | `uv run pytest tests/rag -q --cov` then `uv run diff-cover --fail-under=90` | Meets the threshold in `rules/toolchain.md` §7 |

## Risks

- **Risk**: a required constructor argument is a public API change for `CrawlOrchestrator` → **Mitigation**: the consumer scan found exactly three construction sites (`crawler.py` and the two fixtures), all inside this Plan's allocation; no out-of-repo caller is documented.
- **Risk**: removing the `getattr` default changes behavior for a caller that wires the cache only to `LinkDiscovery` — a silent no-op becomes a construction error → **Mitigation**: that is the intended outcome; the behavior is pinned by the two new tests, and the change is recorded in the commit message.
- **Risk**: the precondition statement can go stale if this Plan lands before crawlrev001, because the hop site's precondition changes there → **Mitigation**: land after crawlrev001, or write the hop-site clause as the rule crawlrev001 decides and flag the file for that Plan's update; recorded as the ordering dependency.
- **Risk**: crawlrev003 already owns the same constructor and the same two fixtures → **Mitigation**: do not re-pin values, only the call shape; execute this Plan after crawlrev003 and re-read the row before editing.
- **Risk**: the three internal signature changes are enough call sites that a batched edit hides which one broke → **Mitigation**: run the targeted test file after each change, per the issue's implementation instruction.

## Execution Status

### Execution Status

| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Orchestrator collaborator injection | Completed | 20261217-203142 | 20261217-203142 | row 1; landed at `orchestrator.py:83` and `:97`; the `config: dict` caveat was superseded (crawlrev003 already landed) |
| 2 | Composition-root wiring | Completed | 20261217-203142 | 20261217-203142 | row 2; keyword argument landed at `crawler.py:143`, supplied from the single construction at `:130` |
| 3 | Re-pin and add the new pins | Completed | 20261217-203142 | 20261217-203142 | row 3; file 30 passed at HEAD → 32 with the two new pins; private-attribute reads removed; owner-confirmed forms recorded in the procedure |
| 4 | Single precondition statement | Completed | 20261217-203142 | 20261217-203142 | row 4; three-site statement in `RobotsCache`'s class docstring, `is_allowed()` docstring added; `check_docstrings.py` no new violation |
| 5 | Verification | Completed | 20261217-203142 | 20261217-203142 | rows 1, 2, 3, 4; read-backs green (`getattr(` no hit in `scripts/rag/ingestion`, `robots_cache` count 10, one construction), full validation sequence green, `diff-cover` 100 percent on the cycle's changed lines against the 90 gate |
| 6 | Deployment hand-off | Completed | — | — | rows 1, 2, 3, 4; `scripts/` is changed and `deploy.sh` rsyncs it, so the hand-off modifies shared infrastructure and needs user confirmation — not run; deployed 20261220 at revision f7ba8a227 |

### Blocker Log

| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created

| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261217-070522_01_scripts_rag_ingestion_orchestrator.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261217-070522_02_scripts_rag_ingestion_crawler.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261217-070522_03_tests_rag_ingestion_test_robots.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261217-070522_04_scripts_rag_ingestion_robots.py.md | 4 | Procedure | Completed | — | — |

## Traceability

- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/done/20261214-221008_crawlrev008_robots-cache-plumbing.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261216-143223
- **Evidence revision**: 5cd716dbeaf52aa531244ef5fe6a1c0f700a29c1
- **Related target files**: `scripts/rag/ingestion/orchestrator.py`, `scripts/rag/ingestion/crawler.py`, `tests/rag/ingestion/test_robots.py`, `scripts/rag/ingestion/robots.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Implementation Intent first bullet; confirmed against `scripts/rag/ingestion/crawler.py` (constructs the cache and both objects in the same method) and `CrawlOrchestrator.__init__` in `scripts/rag/ingestion/orchestrator.py` | `scripts/rag/ingestion/orchestrator.py` | 1 | AC-1, AC-2, AC-3, AC-8 | construction-contract pin plus `uv run mypy scripts` in `tests/rag/ingestion/test_robots.py` | Confirmed by repository evidence |
| REQ-002 | Problem first bullet; confirmed by `rg -n "getattr\(" scripts/rag/ingestion` returning a single hit at the read in `scripts/rag/ingestion/orchestrator.py` (Step 2) | `scripts/rag/ingestion/orchestrator.py` | 1 | AC-1, AC-2, AC-3, AC-8 | `rg -n` read-back, the `TypeError` pin in `tests/rag/ingestion/test_robots.py` | Confirmed by repository evidence |
| REQ-003 | Implementation Intent second bullet; confirmed by the three internal signatures in `scripts/rag/ingestion/orchestrator.py` and the `rg -c` count read in Step 2 | `scripts/rag/ingestion/orchestrator.py` | 1 | AC-1, AC-2, AC-3, AC-8 | `rg -c` read-back, the targeted test run after each signature change in `tests/rag/ingestion/test_robots.py` | Confirmed by repository evidence |
| REQ-001 | Implementation Intent first bullet, which states the composition root already has the value; confirmed against `scripts/rag/ingestion/crawler.py` and `scan_change_consumers.py --seed robots_cache` | `scripts/rag/ingestion/crawler.py` | 2 | AC-1, AC-8 | the 8 `WebCrawler` test modules named in Tests, `uv run pytest tests/rag -q` | Confirmed by repository evidence |
| REQ-005 | Testing Expectation bullets and Constraints' seam instruction; confirmed by the two fixtures, the patch seam, and the five private reads in `tests/rag/ingestion/test_robots.py` (Step 2) | `tests/rag/ingestion/test_robots.py` | 3 | AC-5, AC-7, AC-8 | the re-pinned fixtures, the two new pins, the eager-fetch mutation check | Confirmed by repository evidence |
| REQ-007 | Derived from `skills/python-test-and-fix/workflow.md`, which forbids asserting on private attributes, applied to the five private reads confirmed in Step 2 | `tests/rag/ingestion/test_robots.py` | 3 | AC-5, AC-7, AC-8 | the observable-behavior pins and `uv run python tools/check_mock_patch_targets.py` | Derived from confirmed evidence |
| REQ-004 | Implementation Intent fourth and fifth bullets; confirmed against `scripts/rag/ingestion/robots.py`, where `is_allowed()` has no docstring, and the three differing preconditions read from the three enforcement sites in Step 2 | `scripts/rag/ingestion/robots.py` | 4 | AC-4, AC-6, AC-8 | `uv run python tools/check_docstrings.py`, the outcome-table tests | Confirmed by repository evidence |
| REQ-006 | Constraints, which keep the outcome table, the fail-closed rows, the log names, and the opt-in default unchanged; the hop-site clause is written in the form crawlrev001's rule produces, so it is the derived part of this row | `scripts/rag/ingestion/robots.py` | 4 | AC-4, AC-6, AC-8 | `TestRobotsCache` run unmodified, `uv run pytest tests/rag -q` against the 1050 passed baseline | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261217-070522 -->
