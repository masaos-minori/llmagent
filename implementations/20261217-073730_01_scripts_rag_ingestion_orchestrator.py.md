## Goal
- Give the crawl loop one named owner for its per-crawl state: add the private session dataclass, build it once in `CrawlOrchestrator.crawl_site`, and read it in the three helpers instead of re-listing the same values in three signatures, so the module's queue annotations all carry the item type (REQ-001, REQ-002, REQ-003, REQ-004, REQ-006).

## Scope
**Release unit**: N/A: no release unit — the plan declares none, because every phase leaves the targeted suite green on its own.

## Assumptions
- `UNK-01` recommendation taken, not owner-confirmed: one session per `crawl_site` call, because every field the plan names is created inside `crawl_site` and the configuration reference already reads the caps as per `crawl_site` call.
- `UNK-02` recommendation taken: `crawl_site` keeps the open and the `finally` close visible, and the session holds the connection as a reference, not as a context-managed holder, so `TestSessionConnectionLifecycle` at `tests/rag/ingestion/test_crawler_integration.py:718` passes unmodified.
- `UNK-03` recommendation taken: the visited-key behavior is not changed; the two add sites record different values and stay as they are.
- `UNK-04` recommendation taken: the session is justified by the type contract and the single-place bounds, not by a future consumer; the consumer scan finds no candidate for the new symbol.
- `UNK-05` recommendation taken: the queue contract is observable only through `AC-2`; no runtime assertion is added to the dequeue path.
- Execution-order caveat: the executor sees 10, 12, and 7 parameters at `scripts/rag/ingestion/orchestrator.py:203`, `scripts/rag/ingestion/orchestrator.py:245`, and `scripts/rag/ingestion/orchestrator.py:330`, and `CrawlOrchestrator.__init__` still takes `config: dict` at `scripts/rag/ingestion/orchestrator.py:82`. The 9/11/6 landing counts and the value-based config fields are the state after crawlrev003's, crawlrev004's, and crawlrev008's procedures for this file run, so this row runs after those three; `AC-6` is reachable only after crawlrev008's procedure lands.
- Frozen decisions this row must not re-plumb: `robots_cache` is not a session field and is not re-passed, and `max_depth` does not become a session field or a re-added guard. The dequeue depth clause at `scripts/rag/ingestion/orchestrator.py:220` and the refetch guard at `scripts/rag/ingestion/orchestrator.py:341` are the orchestrator's own copies until crawlrev004's procedure runs; this row moves neither.
- Session fields, exactly as REQ-001 lists them: `queue` typed as `asyncio.Queue[tuple[str, int]]`, `visited`, `budget`, `origin`, `sem`, `client`, `session_db`, `start_url`, `hint_lang`. `pending` is not a field: it stays the `crawl_site` local at `scripts/rag/ingestion/orchestrator.py:106`.
- Names this document introduces: `_CrawlSession` (new), the name REQ-001 states as "name at implementation". `_CrawlBudget` at `scripts/rag/ingestion/orchestrator.py:55` keeps its name and becomes a session field.
- `tools/check_docstrings_baseline.txt:216` has a row for `rag/ingestion/orchestrator.py` (`missing separator`); `tools/check_docstrings.py` validates module-level docstrings only, so the dataclass docstring neither creates nor removes that row.

## Design decisions
- The session is built once in `crawl_site` from the locals that already exist there, and the helpers read fields instead of taking per-crawl values as arguments; per-URL values (`url`, `depth`) stay call arguments.
- The dataclass docstring is the single place a reviewer can read the four bounds: the persisted cap, the scheduling cap through `SCHEDULED_BUDGET_MULTIPLIER = 2` at `scripts/rag/ingestion/orchestrator.py:51` (a recorded value, not re-litigated), visited dedup, and the depth bound attributed to `LinkDiscovery` per crawlrev004; it also names the operations that are safe under shared access by concurrent tasks (`Queue`, `set.add`, the budget counter).
- The dataclass lives in `scripts/rag/ingestion/orchestrator.py` because the loop is orchestrator-owned; no import edge is added, and `scripts/rag/ingestion/link_discovery.py:50` already carries the typed `Queue[tuple[str, int]]`, so the queue contract is not newly invented here.
- `scripts/rag/ingestion/link_discovery.py`'s `enqueue_links` signature is unchanged; the two orchestrator call sites at `scripts/rag/ingestion/orchestrator.py:328` and `scripts/rag/ingestion/orchestrator.py:348` pass `session.queue`.
- The mutation check is recorded as validation evidence, not as a test left in the suite.

## Alternatives considered
- A new module `crawl_session.py`: rejected, no consumer needs the symbol name — `enqueue_links` takes the queue, not the session, and no test imports the dataclass; `scan_import_graph.py` shows orchestrator fan-in 1 fan-out 8 with no cycle, so keeping the dataclass in the loop module adds no edge.
- Placing the session in `scripts/rag/ingestion/crawler_utils.py`: rejected, that is the shared-utility layer, not the loop owner.
- Reordering the existing arguments instead of removing them: rejected by the plan's implementation intent, which is what `AC-7` measures.
- Making the session a context-managed connection holder: rejected by `UNK-02`, which keeps the pinned lifecycle in `crawl_site`.

## Implementation
### Target file
`scripts/rag/ingestion/orchestrator.py`

### Procedure
- Add the private `_CrawlSession` (new) dataclass with the nine REQ-001 fields, and give its docstring the four bounds and the shared-access operations (REQ-001).
- Build the session in `crawl_site` from the locals that already exist there — `sem` at `scripts/rag/ingestion/orchestrator.py:103`, `queue` at `scripts/rag/ingestion/orchestrator.py:104`, `visited` at `scripts/rag/ingestion/orchestrator.py:105`, `budget` at `scripts/rag/ingestion/orchestrator.py:107`, `client` from the `async with httpx.AsyncClient` block at `scripts/rag/ingestion/orchestrator.py:113`, `session_db` from the open at `scripts/rag/ingestion/orchestrator.py:124`, `origin` from the computation at `scripts/rag/ingestion/orchestrator.py:131` — and pass it as one extra argument to the three helpers without removing any parameter, so the suite stays green at this step (REQ-002).
- Reduce `_process_crawl_url_async` to `(self, session, url, depth)`, deleting one argument at a time with `uv run pytest tests/rag/ingestion -q` green after each removal, and read the former parameters as session fields at the use sites `scripts/rag/ingestion/orchestrator.py:280`, `scripts/rag/ingestion/orchestrator.py:283`, `scripts/rag/ingestion/orchestrator.py:308`, and the mutation sites `scripts/rag/ingestion/orchestrator.py:326` and `scripts/rag/ingestion/orchestrator.py:327` (REQ-003, REQ-004).
- Reduce `_drain_queue_to_tasks` to `(self, session)` the same way, including the task-creation call site at `scripts/rag/ingestion/orchestrator.py:227` and the loop call site at `scripts/rag/ingestion/orchestrator.py:156` (REQ-003, REQ-004).
- Reduce `_discover_links_of_unchanged_page` to `(self, session, url, depth)`, which removes the last parameterized-annotation gap, and change the two `enqueue_links` call sites to pass `session.queue` (REQ-003, REQ-004, REQ-005).
- Do not move the connection open after the `try` at `scripts/rag/ingestion/orchestrator.py:138` and do not widen the uncovered window between the open and the `try` (REQ-002).
- Run the pre-refactor mutation check before the first edit: swap two arguments at the task-creation site, confirm `uv run pytest tests/rag/ingestion -q` fails, then revert (REQ-007, `AC-7`).

### Method
- Argument removal happens in the plan's phase order: process helper, dequeue helper, discovery helper. Nothing is permuted in place, so the positional-swap hazard `AC-7` describes is removed by the change itself.
- Behavior stays as recorded: BFS order, the `asyncio FIRST_COMPLETED` loop, the `2 * max_pages` scheduling bound, the persisted counter incremented only after a successful save, and the visited keys.
- No helper takes more than five parameters after the change; the maximum is three plus `self` (`AC-1`), and each per-crawl value appears once, as a session field read.
- The three `robots_cache` parameters that exist at `scripts/rag/ingestion/orchestrator.py:214`, `scripts/rag/ingestion/orchestrator.py:258`, and `scripts/rag/ingestion/orchestrator.py:338` are crawlrev008's removals; this row does not read them and adds no session field for them (`AC-6`).

### Details
- The file is 14309 B against the 32768 B gate and shrinks, so no `tools/check_module_size_baseline.txt` row moves; `vulture --min-confidence 80` reports nothing for it, and `bandit` reports 0 findings for `scripts/`, which is the CI gate scope in `rules/toolchain.md` §5.
- The bare `asyncio.Queue` annotations at `scripts/rag/ingestion/orchestrator.py:205` and `scripts/rag/ingestion/orchestrator.py:251` disappear with the parameter removals; the typed contract remains at the session field and at `scripts/rag/ingestion/link_discovery.py:50`.
- `visited` currently sits in different slots in the two signatures — the second at `scripts/rag/ingestion/orchestrator.py:206`, the tenth at `scripts/rag/ingestion/orchestrator.py:256` — which is the call-site hazard this row removes.
- `PYTHONPATH=tools uv run lint-imports` keeps the 10 contracts: no contract names the session symbol.

### Companion test files
- `tests/rag/ingestion/test_crawler_integration.py`
  - Procedure: add the one budget-sharing test, through the existing patch seam on `_drain_queue_to_tasks` at `tests/rag/ingestion/test_crawler_integration.py:780`, not by asserting on a private orchestrator attribute. The double must let the loop reach the counter, since `MagicMock(return_value=set())` makes the loop break at `scripts/rag/ingestion/orchestrator.py:168` on an empty `pending` and nothing is persisted: the double captures the session argument and returns one fake task once then an empty set, and the process double increments the captured session's counter. Assert object identity between the session the drain double received and the one the process helper received, plus the counter value, which is what "shared, not copied" means (REQ-007).
  - Validation: `uv run pytest tests/rag/ingestion/test_crawler_integration.py -q` at the 30 passed baseline plus this test; the characterization pins `test_bfs_processes_shallower_depths_first` at `tests/rag/ingestion/test_crawler_integration.py:450` and the two budget warning assertions at `tests/rag/ingestion/test_crawler_integration.py:248` and `tests/rag/ingestion/test_crawler_integration.py:322` pass unmodified. `TestMaxPagesBoundaryCondition` at `tests/rag/ingestion/test_crawler_integration.py:180` is the class that runs the loop through `crawl_site`; `TestBfsQueueOrdering` at `tests/rag/ingestion/test_crawler_integration.py:447` asserts queue order on a plain `asyncio.Queue` and does not exercise the loop, so it is unaffected by the signature change.

## Compatibility considerations
- The patch seam is instance-attribute assignment of `*args`-agnostic `MagicMock` doubles, so it survives the signature change; `tools/check_mock_patch_targets.py` reports nothing for this file, which contains no `patch(` literal, and `tools/check_test_taxonomy.py` does not classify `tests/rag`, so no taxonomy registration is created.
- Reference rows pass unmodified: `test_enqueue_links_respects_max_depth` in `tests/rag/ingestion/test_crawler_retry_boundary.py` (the queue-contract boundary test), and the `AsyncMock`/spy doubles in `tests/rag/ingestion/test_robots.py`, which are argument-shape agnostic.
- Coverage state at the current HEAD, re-measured this cycle: orchestrator 99 percent with `scripts/rag/ingestion/orchestrator.py:176` uncovered and link_discovery 95 percent with `scripts/rag/ingestion/link_discovery.py:67` and `scripts/rag/ingestion/link_discovery.py:72` uncovered; the implementation run must meet the `rules/toolchain.md` §7 `diff-cover` threshold of 90 percent on changed lines.
- Testmon state is 4.0 days old at the current HEAD, so the impact set is the consumer scan's eight candidate test modules plus the full `tests/rag` run.
- Overlap judgments (report-only, judged in the plan): `scripts/rag/ingestion/orchestrator.py` with crawlrev010, crawlrev011, crawlrev013 is compatible — crawlrev010 defiliates the two origin spellings, and after this row the loop-side spelling is the session field built once in `crawl_site`; crawlrev011 repoints import blocks and constructor annotations at `scripts/rag/ingestion/orchestrator.py:25` and `scripts/rag/ingestion/orchestrator.py:40` and changes no helper signature, so the use sites at `scripts/rag/ingestion/orchestrator.py:301` and `scripts/rag/ingestion/orchestrator.py:308` read the same values inside the shrunk helper; crawlrev013 changes which headers the client at `scripts/rag/ingestion/orchestrator.py:113` is built from, while this row changes where the built client is recorded. `tests/rag/ingestion/test_crawler_integration.py` with crawlrev010 is compatible: that plan re-pins four `should_enqueue_link` assertions in a different class and adds no test, so the 30 passed baseline plus one is unaffected.
- `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` and `docs/21_rag/rag_05_01-configuration-reference.md` are read at implementation to confirm the concurrency bound, scheduling headroom, visited dedup, and both caps per `crawl_site` call still match; `docs/00_index.md`'s task mapping gives no documentation update for this change, so no `docs/` file is written in this cycle.
- `scripts/` is rsynced as a whole by `deploy.sh` and `tests/` is not deployed; the plan's step 6 is the validation and deploy hand-off, modifies no file, and stays `Pending` in the plan's Execution Status table.

## Security considerations
- N/A: no policy or trust-boundary decision. The robots guard, the hop policy, and the fail-closed address policy are unchanged; the session only changes where the values are read from.

## Rollback considerations
- N/A: revert the commit. The plan declares no release unit, so each phase reverts on its own: the session-construction phase and each helper-shrink phase leaves the targeted suite green on its own, and the companion test phase reverts with the test it added.

## Validation plan
- Read-back for `AC-2`: `rg -n "queue: asyncio\.Queue," scripts/rag/ingestion/orchestrator.py` returns no hit, and `uv run mypy scripts` is green at the 512-file baseline while reporting the queue item type at the enqueue and dequeue sites.
- `uv run pytest tests/rag/ingestion -q` after each phase at the 514 baseline; `uv run pytest tests/rag -q` at 1050 existing unmodified plus the added test (1051 total, `AC-3`).
- `uv run pytest tests/rag/ingestion/test_crawler_retry_boundary.py -q` green with `enqueue_links`' signature unchanged (`AC-5`).
- `uv run pytest tests/rag -q --cov` then `uv run diff-cover --fail-under=90` (`rules/toolchain.md` §7).
- `uv run mypy scripts`, `uv run ruff check`, `uv run ruff format --check`, `uv run python tools/check_docstrings.py`, `PYTHONPATH=tools uv run lint-imports` (the full `rules/toolchain.md` sequence, `AC-8`).
- Read-back for `AC-4`: the four bounds are nameable from the dataclass body and `crawl_site`, and the open and the `finally` close remain visible in `crawl_site`.

## Completion criteria
- `_CrawlSession` (new) holds the nine REQ-001 fields and its docstring names the four bounds and the safe shared operations; `crawl_site` builds it in one place and keeps the connection open and close visible; the three helpers take the session plus per-URL values only, with no helper above five parameters; every queue annotation in the module carries the item type; `enqueue_links`' signature is unchanged; no session field holds `robots_cache` or `max_depth`; the new budget-sharing test asserts identity and the counter value; and the characterization pins pass unmodified (`AC-1` through `AC-7` for this row).

## Out of Scope
- Config parsing and the constructor shape (crawlrev003), the robots-cache collaborator decision and its three parameter removals (crawlrev008), the `max_depth` bound owner (crawlrev004), the conditional-header connection contract (crawlrev006), the hop constants and origin spellings (crawlrev010), the wrapper-module merge (crawlrev011), the docstring and argparse claims (crawlrev012), the request headers (crawlrev013), the `enqueue_links` signature, `pending` as loop state, and the `SCHEDULED_BUDGET_MULTIPLIER` value.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Run the pre-refactor mutation check and record the failure | Pending | — | — | Plan step 1, `AC-7`; evidence only, no file change |
| 2 | Add `_CrawlSession` (new) with the nine fields and the bounds docstring | Pending | — | — | Plan step 1; runs after crawlrev003's, crawlrev004's, and crawlrev008's procedures for this file |
| 3 | Build the session in `crawl_site` and pass it as one extra argument | Pending | — | — | Plan step 1; suite green at this step |
| 4 | Reduce `_process_crawl_url_async` to the session plus `url` and `depth` | Pending | — | — | Plan step 2; targeted run after each removal |
| 5 | Reduce `_drain_queue_to_tasks` to the session | Pending | — | — | Plan step 3; targeted run after each removal |
| 6 | Reduce `_discover_links_of_unchanged_page` and pass `session.queue` at the two call sites | Pending | — | — | Plan step 4; last annotation gap closes |
| 7 | Add the budget-sharing test in the companion test file | Pending | — | — | Plan step 5; the companion row has its own plan row, covered by this document |
| 8 | Run the validation sequence (`rules/toolchain.md`) and the coverage run | Pending | — | — | Plan step 6, unmapped to a row; the `scripts/` change is handed to the deploy skill after commit and push, which is the user's decision |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001` (the session dataclass and its bounds docstring), `REQ-002` (session built in `crawl_site`, lifecycle stays there), `REQ-003` (helpers reduced to session plus per-URL values), `REQ-004` (parameterized queue annotation), `REQ-005` (`enqueue_links` unchanged, call sites pass `session.queue`), `REQ-006` (frozen values not re-plumbed), `REQ-007` (budget-sharing test and pre-refactor mutation evidence)
- **Source issue**: issues/done/20261214-221009_crawlrev009_crawl-session-parameter-plumbing.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-151544_crawlrev009_crawl-session-parameter-plumbing.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-073730
- **Related target files**: `scripts/rag/ingestion/orchestrator.py`, `tests/rag/ingestion/test_crawler_integration.py`
