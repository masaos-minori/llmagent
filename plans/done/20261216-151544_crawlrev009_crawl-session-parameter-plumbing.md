## Goal
- Give the crawl loop one named owner for its per-crawl state: a session dataclass built in `CrawlOrchestrator.crawl_site` and read by the helpers, replacing ten-to-twelve positional arguments that re-list the same values in three signatures.

## Priority
Medium

## Scope
- **In-Scope**:
  - One session dataclass in `scripts/rag/ingestion/orchestrator.py` holding the per-crawl state: typed queue, visited set, budget, origin, semaphore, session-connection reference, `httpx` client, `start_url`, `hint_lang`.
  - Helper signatures reduced to the session plus genuinely per-URL values (`url`, `depth`).
  - Consistent parameterized `asyncio.Queue` annotation across the module.
  - One new test pinning mutation-sharing through the session; existing characterization pins pass unmodified.
- **Out-of-Scope**: config parsing and component constructor shapes (crawlrev003), the robots-cache collaborator decision (crawlrev008), the `max_depth` bound owner (crawlrev004), the conditional-header connection contract (crawlrev006), the persisted/scheduled budget multipliers and capacity-gate keys.
- **Dependencies**: must land after crawlrev003, crawlrev004, and crawlrev008 (recorded as the `Depends on` bullets below), because their frozen designs already decide the constructor shape, the depth-bound owner, and the robots-cache carrier this Plan must not re-plumb; crawlrev006 reads the same state and is a compatible overlap named in Assumptions.
  - **Depends on**: `plans/done/20261215-235722_crawlrev003_crawler-config-parse-duplication.md` | phase all | the session's resolved-config fields come from values, not a config dict, and crawlrev003 defines the constructor shape the composition root uses
  - **Depends on**: `plans/done/20261216-143223_crawlrev008_robots-cache-plumbing.md` | phase all | crawlrev008 makes `robots_cache` a constructor collaborator read via `self._robots_cache` and removes it from the three helper signatures; this Plan holds no session field for it and re-passes nothing
  - **Depends on**: `plans/done/20261216-010030_crawlrev004_max-depth-bound-owners.md` | phase all | crawlrev004 deletes the orchestrator's unreachable depth clause and names `LinkDiscovery` the bound owner; the session must not re-own the depth bound

## Background
Per-crawl state is created as locals in `crawl_site` (semaphore, queue, visited set, budget, the SQLite session connection, origin) and then passed by hand through three helper signatures, ten arguments at the dequeue signature, twelve at the process signature, and seven at the discovery signature, of which five values are the same set across all three (`queue`, `start_url`, `client`, `origin`, `robots_cache`). Only `_CrawlBudget` models part of that state as a type. The state is mutable and shared: the budget counter increments only after a successful save, the visited set is mutated at two sites, and the queue receives entries through `LinkDiscovery.enqueue_links`. At the evidence revision the dequeue and process signatures annotate the queue bare while the discovery signature and the `crawl_site` local carry the item type, so the `(url, depth)` contract is inconsistent within the module.

Step 2 corrections to the Issue's wording: `start_url` is per `crawl_site` call, not per-URL — the Issue's own Implementation Intent treats it as per-run, and this Plan makes it a session field; `pending` is loop state in `crawl_site` but never appears in a helper signature, so it stays a `crawl_site` local; the mypy baseline is 512 files at the evidence revision, not the Issue's 516-file 2026-12-14 figure.

## Problem
- Adding one per-crawl value means editing three signatures and two call sites, each a positional re-ordering of a 10-12 argument list; `visited` already sits in a different slot in the two signatures, so call sites cannot be copied from each other.
- The mutable shared state has no named owner, so a reader cannot tell whether a value is per-URL, per-host, or per-crawl.
- Bare `asyncio.Queue` annotations at two helper signatures keep mypy from checking that only `(url, depth)` pairs enter the queue.
- The loop's four safety bounds (persist cap, scheduling cap, visited dedup, depth bound) are visible only by reading 200 lines.

## Reason for Change
- crawlrev003 produces the input: config arrives as values rather than a dict, so a per-crawl session built from config becomes expressible.
- crawlrev008 already decided its half of the shared carriers (constructor injection, internal signatures no longer pass `robots_cache`); this Plan must not add the parameter back as a session field.
- `_CrawlBudget` is the repository's own precedent for per-crawl state as a dataclass, and the frozen crawlrev004 invariant (no queued depth exceeds `max_depth`) needs one place in the loop to be read against.

## Implementation Intent
Introduce the session dataclass without changing any call site first — build it in `crawl_site` and pass it as one extra argument — then delete arguments one helper at a time, running the targeted suite after each, in the order `_process_crawl_url_async`, `_drain_queue_to_tasks`, `_discover_links_of_unchanged_page`. Do not reorder arguments instead of removing them. Keep `enqueue_links`' signature unchanged; call sites pass the session's queue. Annotate the queue consistently as `asyncio.Queue[tuple[str, int]]`. If crawlrev008 has landed, read the injected cache through the orchestrator field rather than adding a session field for it.

## Requirements
- `REQ-001`: Add a private session dataclass (`_CrawlSession`, name at implementation) to `scripts/rag/ingestion/orchestrator.py` holding `queue` typed as `asyncio.Queue[tuple[str, int]]`, `visited`, `budget` (the existing `_CrawlBudget`, preserved as a field), `origin`, `sem`, `client`, `session_db`, `start_url`, and `hint_lang`; its docstring names the bounds readable from it (persist cap, scheduling cap, visited dedup), states that the depth bound is owned by `LinkDiscovery` per crawlrev004, and pins the operations that are safe under shared access by concurrent tasks (`Queue`, `set.add`, the budget counter).
- `REQ-002`: `crawl_site` builds the session in one place and keeps opening and closing the SQLite connection visible in one function with the close on every exit path; `pending` stays a `crawl_site` local; the session holds the connection as a reference, never as a context-managed connection holder.
- `REQ-003`: Reduce the helpers to the session plus genuinely per-URL values: `_drain_queue_to_tasks(session)`, `_process_crawl_url_async(session, url, depth)`, `_discover_links_of_unchanged_page(session, url, depth)`; no helper takes more than five parameters, and no per-crawl value appears in three signatures.
- `REQ-004`: Every `asyncio.Queue` annotation in `scripts/rag/ingestion/orchestrator.py` carries its item type; the typed session field becomes the single contract, and the bare annotations at the dequeue and process helpers disappear with the parameter removal.
- `REQ-005`: `LinkDiscovery.enqueue_links` keeps its signature; the orchestrator call sites pass `session.queue` where they passed the queue local.
- `REQ-006`: Do not re-plumb values other frozen Plans own: `robots_cache` stays the crawlrev008 constructor collaborator read through the orchestrator field (no session field, no re-passed parameter), and `max_depth` does not become a session field or a re-added orchestrator guard.
- `REQ-007`: Tests: the BFS characterization pins (`test_bfs_processes_shallower_depths_first`, the budget/stop cases) pass unmodified; add one test that asserts the budget is shared, not copied — after a crawl that persists N pages, the session object's counter reads N; the pre-refactor mutation evidence stays as a validation step, not a test.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/ingestion/orchestrator.py` | Modify | Add the session dataclass, build it in `crawl_site`, reduce the three helper signatures to session plus per-URL values, and parameterize the remaining queue annotation | REQ-001, REQ-002, REQ-003, REQ-004, REQ-006; AC-1, AC-2, AC-4, AC-6 | Three signatures verified at the evidence revision (10, 12, 7 parameters), bare `asyncio.Queue` at two of them, mutation sites (`budget` counter after a successful save, `visited` at two sites, queue entries via `LinkDiscovery.enqueue_links`), `_CrawlBudget` as the existing dataclass precedent, file 14309 B under the 32768 B gate (checked in Step 3) | `tests/rag/ingestion/test_crawler_integration.py`, `tests/rag/ingestion/test_robots.py`, `tests/rag/ingestion/test_crawler_retry_boundary.py` | Verified |
| `tests/rag/ingestion/test_crawler_integration.py` | Modify | Add the one new budget-sharing test; existing characterization pins pass unmodified | REQ-007; AC-3 | The file patches `_drain_queue_to_tasks` with `*args`-agnostic `MagicMock` doubles, so the patch seam survives the signature change; `TestMaxPagesBoundaryCondition` runs the loop through `crawl_site` and asserts on the two budget warning lines, while `TestBfsQueueOrdering` asserts queue order on a plain `asyncio.Queue` with no orchestrator involved (corrected in Step 3a); file baseline 30 passed | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/rag/ingestion/link_discovery.py` | `enqueue_links`' signature is frozen by this Plan's constraint and already carries the typed `Queue[tuple[str, int]]`; the orchestrator call sites pass `session.queue` | REQ-005 |
| `tests/rag/ingestion/test_robots.py` | Fixture doubles construct the orchestrator through the public constructor and call `crawl_site`; the `AsyncMock`/spy doubles are argument-shape agnostic, so no modification is required | REQ-007 |
| `tests/rag/ingestion/test_crawler_retry_boundary.py` | `test_enqueue_links_respects_max_depth` is the boundary test exercising the queue contract; must pass unmodified | REQ-005, AC-5 |
| `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` | The BFS description (concurrency bound, scheduling headroom, visited dedup) must still match after the bounds are named in one place | REQ-001, AC-4 |
| `docs/21_rag/rag_05_01-configuration-reference.md` | The `max_pages` row describes both the persisted cap and the `2 * max_pages` scheduling cap per `crawl_site` call; wording must still match | REQ-002, AC-4 |

## Acceptance Criteria
- `AC-1` (REQ-003): no orchestrator helper takes more than five parameters (the maximum after the change is three plus `self`), and no per-crawl value appears in three signatures — each appears once, as a session field read.
- `AC-2` (REQ-004): `rg -n "queue: asyncio\.Queue," scripts/rag/ingestion/orchestrator.py` returns no hit, and `uv run mypy scripts` is green at the 512-file baseline while reporting the queue item type at the enqueue and dequeue sites.
- `AC-3` (REQ-007): `uv run pytest tests/rag/ingestion -q` is green; `uv run pytest tests/rag -q` passes the 1050 existing tests unmodified plus the one test added by this Plan (1051 total).
- `AC-4` (REQ-001, REQ-002): a reviewer can name the four loop bounds from the session dataclass body and `crawl_site`: persist cap, scheduling cap, visited dedup on session fields, and the depth bound attributed to `LinkDiscovery`; connection open and close remain visible in `crawl_site` on every exit path.
- `AC-5` (REQ-005): `LinkDiscovery.enqueue_links`' signature is unchanged, and `test_enqueue_links_respects_max_depth` and `TestSessionConnectionLifecycle` pass unmodified.
- `AC-6` (REQ-006): at the landing baseline no helper takes `robots_cache` or `max_depth` as a parameter and the session holds neither as a field.
- `AC-7` (REQ-007): pre-refactor mutation evidence: swapping two arguments at the task-creation site fails the targeted suite; after the refactor the task-creation site passes only `(session, url, depth)`, so the positional-swap hazard is removed.

## Tests
- `REQ-007`: characterization first — `test_bfs_processes_shallower_depths_first` and the budget/stop cases in `tests/rag/ingestion/test_crawler_integration.py` must pass unmodified across the refactor; the two budget warning assertions (`persisted budget reached`, `scheduling budget reached`) stay as written, and no test asserts the `BFS stop` info line.
- `REQ-007`: one new test asserts the budget is shared, not copied: after a crawl that persists N pages, the session object's counter reads N. It reaches the session through the existing `MagicMock` patch seam on `_drain_queue_to_tasks` (the double captures the session argument), not by asserting on a private orchestrator attribute.
- `REQ-004`: the queue contract is observable through `AC-2` (parameterized annotations plus mypy). The Issue's suggested runtime assertion in the dequeue path is not implemented: it would add a behavior the behavior-preserving constraint forbids, and a mypy violation cannot live in a green suite.
- `AC-7`: mutation check run once before the refactor, recorded as evidence, not left in the suite.

## Documentation Impact
- N/A: no doc update required. The crawler pipeline doc named by `docs/00_index.md`'s Document References by Task (BFS description: concurrency bound, scheduling headroom, visited dedup) and the configuration reference doc (`max_pages` row, both caps per `crawl_site` call) already match the state after the bounds are named in one place; confirm both at implementation (reference rows).

## Assumptions
- Landing baseline is post-crawlrev003, post-crawlrev004, post-crawlrev008: the helper counts are 9, 11, 6 (the `robots_cache` parameters removed by crawlrev008), the orchestrator's depth clause is gone, and `hint_lang` arrives as a value rather than through a config dict; the Issue's 10/12/7 counts describe the state at the evidence revision.
- Behavior-preserving refactor: BFS order, the `asyncio FIRST_COMPLETED` loop, the `2 * max_pages` scheduling bound (`SCHEDULED_BUDGET_MULTIPLIER`, a recorded value not re-litigated), and the persisted-count semantics (counter incremented only after a successful save) do not change.
- The session dataclass lives in `scripts/rag/ingestion/orchestrator.py` because the loop is orchestrator-owned and no other module needs the symbol name; the test reaches it through the existing patch seam, so no test imports a private name.
- Testmon state is present (4.0 days old at the current HEAD, not the 3.3 days recorded at the evidence revision); the impact set comes from the Step 3 consumer scan plus the recorded testmon counts.
- Step 3a adversarial verification at the current HEAD `db23b905449831377cebaae5b075e1ec3c0f16d2` (evidence revision `5cd716dbeaf52aa531244ef5fe6a1c0f700a29c1`): every mechanical claim re-reads green. The three signatures read 10, 12, and 7 parameters at `scripts/rag/ingestion/orchestrator.py:203`, `scripts/rag/ingestion/orchestrator.py:245`, and `scripts/rag/ingestion/orchestrator.py:330`; the bare `asyncio.Queue` annotations are at `scripts/rag/ingestion/orchestrator.py:205` and `scripts/rag/ingestion/orchestrator.py:251` while the discovery signature at `scripts/rag/ingestion/orchestrator.py:335` and the `crawl_site` local at `scripts/rag/ingestion/orchestrator.py:104` carry the item type; `visited` sits in the second slot of the dequeue signature and the tenth of the process signature; the mutation sites are `budget.persisted += 1` at `scripts/rag/ingestion/orchestrator.py:326` after `saved` is not None, `visited.add(url)` at `scripts/rag/ingestion/orchestrator.py:224`, and `visited.add(final_url)` at `scripts/rag/ingestion/orchestrator.py:327`; queue entries enter through `LinkDiscovery.enqueue_links` at `scripts/rag/ingestion/orchestrator.py:328` and `scripts/rag/ingestion/orchestrator.py:348`, whose own signature already carries `Queue[tuple[str, int]]` at `scripts/rag/ingestion/link_discovery.py:50`; `_CrawlBudget` is a dataclass at `scripts/rag/ingestion/orchestrator.py:55` with no consumer outside the module; `SCHEDULED_BUDGET_MULTIPLIER = 2` at `scripts/rag/ingestion/orchestrator.py:51`; the connection open at `scripts/rag/ingestion/orchestrator.py:124` and the close in `finally` at `scripts/rag/ingestion/orchestrator.py:186` are both inside `crawl_site`; `pending` is a `crawl_site` local at `scripts/rag/ingestion/orchestrator.py:106` and never appears in a helper signature. Sizes are 14309 B for the orchestrator and 38849 B for the test file, and `tools/check_module_size.py` scans `scripts/` only, so the test file carries no gate row; `vulture --min-confidence 80` reports nothing for both. Import graph: orchestrator fan-in 1 fan-out 8, link_discovery 2/2, no cycle. `uv run mypy scripts` is green at 512 source files, `uv run python tools/check_mock_patch_targets.py` and `uv run python tools/check_test_taxonomy.py` report nothing, `uv run pytest tests/rag/ingestion -q` is 514, `uv run pytest tests/rag -q` is 1050, and the target test file is 30 passed. Coverage re-measured at HEAD matches the recorded figures: orchestrator 99 percent with `scripts/rag/ingestion/orchestrator.py:176` uncovered and link_discovery 95 percent with `scripts/rag/ingestion/link_discovery.py:67` and `scripts/rag/ingestion/link_discovery.py:72` uncovered. The two documentation reads are confirmed: `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:35`, `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:45`, `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:46`, and `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:88` carry the concurrency bound, scheduling headroom, and visited dedup statements, and `docs/21_rag/rag_05_01-configuration-reference.md:36` carries both caps per `crawl_site` call; `docs/00_index.md` maps `crawler.py changes` to the pipeline doc and RAG configuration parameters to the configuration reference, so the N/A documentation impact is the mapping's expected outcome and no `docs/` file is written in this cycle. No doc states the helper signatures or the session symbol.
- Corrected measurement: `tests/rag/ingestion/test_crawler_integration.py`'s `Churn (30d)` cell is 2, not 0, at both the evidence revision and the current HEAD (`1014315f1` on 2026-12-11 and `3a70ef3a4` on 2026-12-09); the orchestrator row's 0 is confirmed.
- Corrected basis: `bandit` reports 0 findings for `scripts/rag/ingestion/orchestrator.py`, which is the CI gate scope recorded in `rules/toolchain.md` §5 (`bandit -r scripts/ -c pyproject.toml -ll`). The test target is outside that gate and carries 63 `B101` findings at low severity plus one medium `B108` at `tests/rag/ingestion/test_crawler_integration.py:31`, so the Design sentence holds for the orchestrator row only.
- Corrected read: no test asserts the `BFS stop` info line; the budget and stop pins assert on `persisted budget reached` and `scheduling budget reached`, and `TestBfsQueueOrdering` asserts queue order on a plain `asyncio.Queue`, so it does not exercise the orchestrator loop. Only `TestMaxPagesBoundaryCondition` runs the loop through `crawl_site`.
- Lifecycle precision for `REQ-002` and `AC-4`: the pinned lifecycle test covers an exception raised inside the `try` block, and the close in `finally` covers every exit through it; the window between the open at `scripts/rag/ingestion/orchestrator.py:124` and the `try` at `scripts/rag/ingestion/orchestrator.py:138` is not covered, so an exception in the origin computation at `scripts/rag/ingestion/orchestrator.py:131` or the eager robots fetch at `scripts/rag/ingestion/orchestrator.py:137` leaves the connection open. This Plan is behavior-preserving and does not fix that window; the recorded constraint is that building the session must not move the open after the `try` or widen the uncovered window.
- New-test feasibility note: with the existing seam double `MagicMock(return_value=set())`, the loop breaks at `scripts/rag/ingestion/orchestrator.py:168` on an empty `pending`, so nothing is persisted and the counter cannot read N. The pin must let the loop reach the counter: the double captures the session argument and either returns one fake task once then an empty set, or the process double increments the captured session's counter; the assertion is object identity plus the counter value, which is what "shared, not copied" means here.
- `tools/check_docstrings_baseline.txt` has a row for `rag/ingestion/orchestrator.py` (`missing separator`, line 216); `tools/check_docstrings.py` validates module-level docstrings only, so the dataclass docstring neither creates nor removes a baseline row and that row stays as it is.
- Execution-order state at the current HEAD: `CrawlOrchestrator.__init__` still takes `config: dict` at `scripts/rag/ingestion/orchestrator.py:82`, the cross-module `getattr` read is still at `scripts/rag/ingestion/orchestrator.py:135`, and the three `robots_cache` parameters are still present at `scripts/rag/ingestion/orchestrator.py:214`, `scripts/rag/ingestion/orchestrator.py:258`, and `scripts/rag/ingestion/orchestrator.py:338`, because crawlrev003's and crawlrev004's procedures exist but are not executed and crawlrev008's procedure was generated in the previous cycle. The counts 9, 11, 6 are the state after those procedures run, so the executor sees 10, 12, 7 first and reaches `AC-6` only after crawlrev008's procedure for this file lands. The dequeue depth clause at `scripts/rag/ingestion/orchestrator.py:220` and the refetch guard at `scripts/rag/ingestion/orchestrator.py:341` are still the orchestrator's own copies until crawlrev004's procedure runs.
- Step 8b overlap judgment at the current HEAD (report-only, judged here): the findings that name this Plan now come only from plans not yet processed, and all are **compatible**.
  - `scripts/rag/ingestion/orchestrator.py` (with crawlrev010, crawlrev011, crawlrev013): crawlrev010 defiliates the two origin spellings, the normalized anchor at `scripts/rag/ingestion/orchestrator.py:131` and the raw per-URL key at `scripts/rag/ingestion/orchestrator.py:271`, and states no behavior change; its row's "two spellings" evidence describes the current HEAD, and after this Plan the loop-side spelling is the session field built once in `crawl_site`, so that row must be read against the post-this-plan shape. crawlrev011 repoints the import blocks at `scripts/rag/ingestion/orchestrator.py:25` and `scripts/rag/ingestion/orchestrator.py:40` and the two constructor annotations and stored fields, and changes no helper signature; its "two use sites in `crawl_site`" evidence is stale in a way this cycle records: the use sites are at `scripts/rag/ingestion/orchestrator.py:301` and `scripts/rag/ingestion/orchestrator.py:308`, inside the process helper this Plan shrinks, and the shrink does not change what those lines read. crawlrev013 deletes the class-level copies and builds the single client with the shared constants at the same `async with httpx.AsyncClient` block at `scripts/rag/ingestion/orchestrator.py:113` where this Plan records the client as a session field; the two changes are in the same region and are compatible because one changes which headers the client is built from and the other changes where the built client is recorded.
  - `tests/rag/ingestion/test_crawler_integration.py` (with crawlrev010): crawlrev010 re-pins four `should_enqueue_link` `is True`/`is False` assertions in the enqueue-filter class, a different class from the budget-sharing test this Plan adds, and adds no test, so the file's 30 passed baseline plus one is unaffected by that plan.
- Step 3d step-to-row mapping and the tool's Work Items output: the tool prints one row per generated document, so this cycle has one Work Items row, `implementations/20261217-073730_01_scripts_rag_ingestion_orchestrator.py.md`, whose Related Step reads `1,2,3,4,6` because phases 1, 2, 3, 4, and 6 cite row 1's path in a body line. Row 2 is covered as row 1's companion, so it has no Work Items row. Steps 1 through 5 each modify a cited path, so those five rows are recorded `In Progress`. Step 6 runs the gates, the coverage run, and the documentation read-back and then hands the `scripts/` change to the deploy skill; its body line cites both rows, so the tool counts it as a citation, but it modifies neither path and stays `Pending`, reported as unmapped. No `Plan Gap` finding: each of the two rows is modified by a step.
- Step 8b overlap judgments: `scripts/rag/ingestion/orchestrator.py` is also targeted by crawlrev002, crawlrev003, crawlrev004, crawlrev005, crawlrev006, and crawlrev008, and `tests/rag/ingestion/test_crawler_integration.py` by crawlrev003, crawlrev004, and crawlrev006. All judged **compatible**: those plans change the language-guard source, the constructor value arguments, the import block, the depth-bound owner, and the session-connection lookup — regions this Plan does not touch; this Plan adds a dataclass and shrinks private helper signatures. Compatibility does not remove the ordering requirement recorded in the `Depends on` bullets.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Is the session per `crawl_site` call or per crawler run? | No recorded decision; `crawl` calls `crawl_site` once per target | Recommendation recorded and taken: per `crawl_site` call (one session per target), because every field the Issue names is created inside `crawl_site` and the configuration reference already reads "per `crawl_site` call" | False |
| UNK-02 | Should the session own the SQLite connection and its close, or must `crawl_site` keep the `try/finally`? | No document states the intent; crawlrev006's options depend on the answer | Recommendation recorded and taken: `crawl_site` keeps the open/close in `try/finally` (pinned by `TestSessionConnectionLifecycle`); the session holds only a reference | False |
| UNK-03 | Is `visited` intended to dedup across redirect final URLs only, or also across normalized variants? | No document states the intended key; the two add sites record different values | Recommendation recorded and taken: keep the current behavior unchanged (characterization scope); the docs describe the observed behavior, not the intent | False |
| UNK-04 | Is there a planned second consumer of the crawl-session state (resumable crawl, crawl report)? | Nothing under `scripts/` consumes the state today; the consumer scan finds no candidate for the new symbol | Recommendation recorded and taken: justify the object by the type contract and single-place bounds, not by a future consumer | False |
| UNK-05 | Can the Issue's queue-contract test exist as written? | A test that enqueues a wrong item fails mypy or adds a runtime assertion; both conflict with the green-suite and behavior-preserving constraints | Recommendation recorded and taken: observable through `AC-2` only; the suggested runtime test is not implemented | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/ingestion/orchestrator.py` | Modify | Medium | 0 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_crawler_integration.py` | Modify | Low | 2 | High (100% single author) | not applicable (test-only, not rsynced) |

Blast radius basis (author judgment, supplied to `tools/fill_affected_areas.py --blast` in this cycle): the orchestrator row is Medium because three private helper signatures and one new dataclass change while the public `crawl_site` contract stays, and eight test modules execute it through the recorded testmon counts; the test row is test-only with one added test. `scripts/` is rsynced as a whole by `deploy.sh`; `tests/` is not deployed. Churn and Bus Factor are the tool's mechanical columns, measured at the evidence revision; the test row's churn cell is corrected to 2 in Step 3a, and the eight modules are the consumer scan's testmon candidates, while three test modules reference the orchestrator directly.

## Design
- Path B: two modification targets plus reference files, a runtime-facing internal contract change, and cross-plan ownership decisions; the four Path B analyses ran per `skills/issue-to-plan/workflow-path-b.md`.
- Import graph (`tools/scan_import_graph.py`, the authority in this cycle because `pyan3` is not installed): no cycle in the graph; `rag.ingestion.orchestrator` fan-in 1, fan-out 8; `rag.ingestion.link_discovery` fan-in 2, fan-out 2. Keeping the dataclass in `scripts/rag/ingestion/orchestrator.py` adds no import edge. Alternatives rejected: a new module `crawl_session.py` (no consumer needs the symbol name — `enqueue_links` takes the queue, not the session, and no test imports the dataclass), and `crawler_utils.py` (shared-utility layer, not the loop owner). `lint-imports` contracts stay green because no contract names the session symbol.
- Consumer scan (`tools/scan_change_consumers.py`): the three helper symbols' consumers are their internal call sites plus the shape-agnostic `MagicMock`/spy doubles in `tests/rag/ingestion/test_crawler_integration.py` and `tests/rag/ingestion/test_robots.py` — recorded as target and reference rows. `scripts/rag/ingestion/crawler.py` is not affected: the public `crawl_site` signature stays. `_CrawlBudget` consumers are all inside `orchestrator.py`; it is preserved as a session field. `_CrawlSession` has no candidates (new symbol). `LinkDiscovery.enqueue_links` is not changed, so its boundary test consumers stay reference rows.
- Data ownership: the session owns per-crawl state; per-URL values (`url`, `depth`) stay call arguments; per-run values (`start_url`, `hint_lang`) move into the session because they appear in three signatures today and are constant per `crawl_site` call. `pending` stays loop state in `crawl_site`.
- Public contracts: none change. `crawl_site`, `enqueue_links`, and `should_enqueue_link` keep their signatures; the change is internal to the loop plus one new test.
- Error handling and lifecycle: the connection close on every exit path stays in `crawl_site` (UNK-02); the session holds the connection as a reference. Concurrent-task safety is limited to `Queue`, `set.add`, and the budget counter, stated in the dataclass docstring.
- Predictable fallout checks: module size — `scripts/rag/ingestion/orchestrator.py` is 14309 B and shrinks, under the 32768 B gate, so no baseline row moves; no covered instruction file gains text; no test pins a parameter list, and the Issue's pinned 1050-test count is restated as 1050 unchanged plus the one added test; no tool inventory or generated block is affected. `vulture --min-confidence 80` reports nothing for the two Python targets; `bandit` reports 0 findings. Coverage at the evidence revision (`tests/rag`): orchestrator 99% (line 176 uncovered), link_discovery 95% (lines 67, 72 uncovered); the implementation run must meet the `rules/toolchain.md` §7 `diff-cover` threshold of 90% on changed lines.

## Implementation steps
1. **Phase 1: Mutation evidence and session construction**
   - [ ] Pre-refactor mutation check: swap two arguments at the task-creation site in `scripts/rag/ingestion/orchestrator.py`, confirm `uv run pytest tests/rag/ingestion -q` fails, then revert (REQ-007, AC-7).
   - [ ] Add the session dataclass and build it in `crawl_site`; pass it as one extra argument to the three helpers without removing any parameter, so the suite stays green at this step (REQ-001, REQ-002; `scripts/rag/ingestion/orchestrator.py`).
2. **Phase 2: Delete arguments from the process helper**
   - [ ] Reduce `_process_crawl_url_async` to `(session, url, depth)`, deleting one argument at a time with `uv run pytest tests/rag/ingestion -q` after each removal (REQ-003, REQ-004; `scripts/rag/ingestion/orchestrator.py`). Do not reorder arguments.
3. **Phase 3: Delete arguments from the dequeue helper**
   - [ ] Reduce `_drain_queue_to_tasks` to `(session)` with the targeted suite green after each removal (REQ-003, REQ-004; `scripts/rag/ingestion/orchestrator.py`).
4. **Phase 4: Delete arguments from the discovery helper**
   - [ ] Reduce `_discover_links_of_unchanged_page` to `(session, url, depth)`; every queue annotation in the module is then parameterized (REQ-003, REQ-004, REQ-005; `scripts/rag/ingestion/orchestrator.py`).
5. **Phase 5: New test**
   - [ ] Add the budget-sharing test through the existing patch seam in `tests/rag/ingestion/test_crawler_integration.py` (REQ-007).
6. **Phase 6: Verification and deployment hand-off**
   - [ ] Run the impact set from the consumer scan plus `uv run pytest tests/rag -q` (1050 existing unmodified plus the added test), `uv run mypy scripts`, and the full coverage run with `uv run diff-cover --fail-under=90` (`rules/toolchain.md` §7); confirm the two reference docs still match (REQ-001, REQ-007; `scripts/rag/ingestion/orchestrator.py`, `tests/rag/ingestion/test_crawler_integration.py`).
   - [ ] Hand-off to `skills/deploy/SKILL.md` for the `scripts/` change: the change is committed and pushed first, and deploying is the user's decision (approval gate); `deploy.sh` rsyncs `scripts/` whole (REQ-001, REQ-003).

### Release units
N/A: no release unit — every phase leaves the targeted suite green on its own, per the Issue's step discipline.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/orchestrator.py` | Per-phase targeted suite, then full RAG suite | `uv run pytest tests/rag/ingestion -q` after each phase; `uv run pytest tests/rag -q` at Phase 6 | 514 passed per phase; 1051 total at Phase 6 |
| `scripts/rag/ingestion/orchestrator.py` | Type contract | `uv run mypy scripts` | Green at 512 files; queue item type reported at enqueue and dequeue sites |
| `scripts/rag/ingestion/orchestrator.py` | Parameterized-annotation grep | `rg -n "queue: asyncio\.Queue," scripts/rag/ingestion/orchestrator.py` | No hit |
| `tests/rag/ingestion/test_crawler_integration.py` | New unit test plus unchanged characterization pins | `uv run pytest tests/rag/ingestion/test_crawler_integration.py -q` | All pass; session counter reads N after a crawl that persisted N pages |
| `scripts/rag/ingestion/link_discovery.py` | Boundary test unchanged | `uv run pytest tests/rag/ingestion/test_crawler_retry_boundary.py -q` | Green with `enqueue_links`' signature unchanged |
| Whole change | Diff-scoped coverage | `uv run pytest tests/rag -q --cov` then `uv run diff-cover --fail-under=90` | Meets the threshold in `rules/toolchain.md` §7 |

## Risks
- **Risk**: a shared mutable session read by many concurrent tasks invites unsafe operations beyond `Queue`, `set.add`, and the counter → **Mitigation**: the dataclass docstring pins the safe operations; the loop structure itself is unchanged.
- **Risk**: the session becoming a context-managed connection holder would break the pinned lifecycle → **Mitigation**: the session holds only a reference; `TestSessionConnectionLifecycle` passes unmodified (REQ-002, UNK-02).
- **Risk**: landing order — implementing before crawlrev003, crawlrev004, or crawlrev008 would re-add parameters or a bound those plans delete → **Mitigation**: recorded `Depends on` bullets; `tools/compute_plan_dependency_order.py` gates this plan until they land; overlaps judged compatible in Assumptions.
- **Risk**: the Issue's pinned count (1050 passed) shifts when this Plan adds a test → **Mitigation**: AC-3 states the existing 1050 pass unmodified and the total becomes 1051; no test pins the count.
- **Risk**: testmon state is 4.0 days old at the current HEAD (3.3 days at the evidence revision, corrected in Step 3a), so selection may miss a consumer → **Mitigation**: the impact set is the consumer-scan candidate list plus the full `tests/rag` run at Phase 6.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Mutation evidence and session construction | Completed | 20261217-203142 | 20261217-203142 | row 1; mutation check: swapping `visited` and `origin` at the task-creation site failed 22 tests in `tests/rag/ingestion`, then reverted; `_CrawlSession` landed at `orchestrator.py:43`, built once at `:135`; the execution-order caveat was superseded (crawlrev003/004/008 already landed) |
| 2 | Delete arguments from the process helper | Completed | 20261217-203142 | 20261217-203142 | row 1; landed at `:225`, `uv run pytest tests/rag/ingestion -q` green after each removal |
| 3 | Delete arguments from the dequeue helper | Completed | 20261217-203142 | 20261217-203142 | row 1; landed at `:207`, targeted run green after each removal |
| 4 | Delete arguments from the discovery helper | Completed | 20261217-203142 | 20261217-203142 | row 1; landed at `:308`, `session.queue` at call sites `:305` and `:323`; `AC-2` read-back green (no bare `queue: asyncio.Queue,` annotation remains) |
| 5 | New test | Completed | 20261217-203142 | 20261217-203142 | row 2, covered as row 1's companion test row; `TestSharedCrawlSession.test_helpers_read_one_shared_session` at `tests/rag/ingestion/test_crawler_integration.py:923`-`:927`; file 33 passed at HEAD → 34 |
| 6 | Verification and deployment hand-off | Pending | — | — | unmapped: cites both rows but modifies neither file; verification green (gates, mypy 507 source files, full filtered suite, `diff-cover` 100 percent against the 90 gate); the deploy hand-off was not run — `scripts/` is changed and `deploy.sh` rsyncs it, so it modifies shared infrastructure and needs user confirmation |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261217-073730_01_scripts_rag_ingestion_orchestrator.py.md | 1,2,3,4,6 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/done/20261214-221009_crawlrev009_crawl-session-parameter-plumbing.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261216-151544
- **Evidence revision**: 5cd716dbeaf52aa531244ef5fe6a1c0f700a29c1
- **Related target files**: `scripts/rag/ingestion/orchestrator.py`, `tests/rag/ingestion/test_crawler_integration.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Implementation Intent first bullet; confirmed at Step 2: `_CrawlBudget` dataclass precedent, the confirmed mutation sites, field values all created as `crawl_site` locals | `scripts/rag/ingestion/orchestrator.py` | 1 | AC-1, AC-4 | `uv run python tools/check_docstrings.py`, `uv run mypy scripts` | Confirmed by repository evidence |
| REQ-002 | Implementation Intent; lifecycle pinned by `TestSessionConnectionLifecycle` in `tests/rag/ingestion/test_crawler_integration.py` (Step 2) | `scripts/rag/ingestion/orchestrator.py` | 1 | AC-4 | the pinned lifecycle test passes unmodified | Confirmed by repository evidence |
| REQ-003 | Problem first bullet; signatures verified at the evidence revision (10, 12, 7 parameters), counts 9/11/6 at the post-crawlrev008 landing baseline | `scripts/rag/ingestion/orchestrator.py` | 2, 3, 4 | AC-1, AC-6 | targeted suite green after each argument removal | Confirmed by repository evidence |
| REQ-004 | Step 2: bare `asyncio.Queue` annotations confirmed at the dequeue and process signatures, parameterized at the discovery signature and the `crawl_site` local | `scripts/rag/ingestion/orchestrator.py` | 2, 3, 4 | AC-2 | `rg -n` read-back, `uv run mypy scripts` | Confirmed by repository evidence |
| REQ-005 | Constraints, which freeze `enqueue_links`' signature; the call-site change is in `scripts/rag/ingestion/orchestrator.py` (the `link_discovery.py` row is a reference row) | `scripts/rag/ingestion/orchestrator.py` | 4 | AC-5 | `test_enqueue_links_respects_max_depth` in `tests/rag/ingestion/test_crawler_retry_boundary.py` passes unmodified | Confirmed by repository evidence |
| REQ-006 | Frozen designs of crawlrev004 and crawlrev008; this row is the derived cross-plan decision, confirmed by the `Depends on` bullets | `scripts/rag/ingestion/orchestrator.py` | 1 | AC-6 | `rg` read-back at the landing baseline, `uv run mypy scripts` | Derived from confirmed evidence |
| REQ-007 | Testing Expectations; confirmed at Step 2: the patch seam on `_drain_queue_to_tasks`, `TestBfsQueueOrdering` pins, the mutation site after a successful save | `tests/rag/ingestion/test_crawler_integration.py` | 1, 5 | AC-3, AC-7 | pre-refactor mutation check, the new budget-sharing test, unchanged characterization pins | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261217-073730 -->
