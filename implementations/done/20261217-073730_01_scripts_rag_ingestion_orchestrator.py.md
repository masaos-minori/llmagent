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
  - Findings recorded at execution: the recorded 30 passed baseline is a generation-time value — the file measured 33 passed at HEAD and 34 after this test. Its line cites drift by 29–32 lines against HEAD (`:180`→`:208`, `:248`→`:276`, `:322`→`:350`, `:447`→`:476`, `:450`→`:479`, `:718`→`:782`, `:780`→`:844` and `:860`), and `tools/detect_stale_references.py` reports no stale reference because the constructs still resolve.
  - Execution results: the new test is `TestSharedCrawlSession.test_helpers_read_one_shared_session` at `tests/rag/ingestion/test_crawler_integration.py:923`-`:927`, built through the existing patch seam and not by asserting on a private orchestrator attribute: the drain double captures the session argument, returns one fake task once then an empty set so the loop reaches the counter, and the process double increments the captured session's counter; the assertions are object identity between the two captured sessions plus the counter value. The file is 34 passed, the listed characterization pins pass unmodified, and `check_mock_patch_targets.py` reports nothing for this file, which contains no `patch(` literal.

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
- Findings recorded at execution: the execution-order caveat is superseded — crawlrev003's, crawlrev004's, and crawlrev008's procedures for this file all landed, so the parameter counts at the three signatures at HEAD were 7, 10, and 6 (`robots_cache` already gone per crawlrev008), `config: dict` at `:82` is absent, and `AC-6` was already reachable; the parameter-count landing counts 9/11/6 in this document are generation-time values. Every line cite in this document drifts by 17–25 lines against HEAD, while every construct still resolves: `SCHEDULED_BUDGET_MULTIPLIER` `:51`→`:30`, `_CrawlBudget` `:55`→`:34`, `pending` `:106`→`:89`, `sem` `:103`→`:86`, `queue` `:104`→`:87`, `visited` `:105`→`:88`, `budget` `:107`→`:90`, the client block `:113`→`:96`, the open `:124`→`:105`, `origin` `:131`→`:113`, the `try` `:138`→`:119`, the loop call site `:156`→`:137`, the task-creation site `:227`→`:206`, the signatures `:203`→`:184`, `:245`→`:226`, `:330`→`:315`, the bare annotations `:205`→`:186` and `:251`→`:232`, the `visited` slots `:206`→`:187` and `:256`→`:237`, the `enqueue_links` call sites `:328`→`:313` and `:348`→`:333`, the dequeue depth clause `:220`→`:203`, the refetch guard `:341`→`:326`, and `link_discovery.py:50`→`:51`. `tools/check_docstrings_baseline.txt` row for `rag/ingestion/orchestrator.py` is at `:209` (recorded `:216`) and is unchanged by this row. `tools/detect_stale_references.py` reports no stale reference for this document. The recorded file size 14309 B is not HEAD's (13818 B); the file grew to 14127 B with this row because the dataclass and its docstring outweigh the removed parameters, so the recorded "shrinks" claim does not hold, and no `tools/check_module_size_baseline.txt` row moves either way. Recorded baselines are generation-time: `tests/rag/ingestion` measured 537, `tests/rag` 1120 after this row, mypy 507 source files, and the companion test file measured 33 at HEAD → 34 with the new test.
- Execution results: `AC-1` green — each helper takes `self` plus `session` and the per-URL values, maximum three plus `self`; `AC-2` green, `rg -n "queue: asyncio\.Queue,"` returns no hit and mypy reports the item type at the enqueue and dequeue sites; `AC-4` green, the four bounds and the shared-access operations are in `_CrawlSession`'s docstring at `scripts/rag/ingestion/orchestrator.py:44`-`:53`; `AC-5` green, `test_crawler_retry_boundary.py` unchanged; `AC-6` green, no session field holds `robots_cache` or `max_depth`; `AC-7` green from the pre-refactor mutation check below; `AC-8` green. Landed positions: `_CrawlSession` at `:43`, `crawl_site` at `:110`, the session built at `:135`, the three helpers at `:207`, `:225`, `:308`, and `session.queue` passed at `:305` and `:323`.
- Mutation evidence for `AC-7` (run before the first edit, then reverted): swapping the `visited` and `origin` arguments at the task-creation site made `uv run pytest tests/rag/ingestion -q` fail 22 tests, which is the positional-swap hazard the plan records; the file was reverted before the refactor began, so no test asserting the swap is left in the suite.
- Phase order as executed: phase A added `session` as an extra first parameter plus the single build site with the suite green; phase B deleted one per-crawl parameter at a time from the process helper, then the dequeue helper, then the discovery helper, with `uv run pytest tests/rag/ingestion -q` green after each removal; phase C made `crawl_site` read the bounds through the session fields. The refactor was driven by the transient script `/tmp/opencode/reduce_helper_params.py`, which is not a project `tools/` file and is not registered in `tools/TOOL_DESCRIPTIONS.md`.
- Documentation: `N/A: no docs/00_index.md task-scope mapping for this change`; `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` and `docs/21_rag/rag_05_01-configuration-reference.md` were read and still match the concurrency bound, scheduling headroom, visited dedup, and both caps per `crawl_site` call, so no `docs/` file was written in this cycle.
- Deploy hand-off: not this row's step — the plan's step 6. `scripts/` is changed and `deploy.sh` rsyncs it, so the hand-off modifies shared infrastructure and needs user confirmation; it was not run and stays `Pending` in the plan's Execution Status table.

## Completion criteria
- `_CrawlSession` (new) holds the nine REQ-001 fields and its docstring names the four bounds and the safe shared operations; `crawl_site` builds it in one place and keeps the connection open and close visible; the three helpers take the session plus per-URL values only, with no helper above five parameters; every queue annotation in the module carries the item type; `enqueue_links`' signature is unchanged; no session field holds `robots_cache` or `max_depth`; the new budget-sharing test asserts identity and the counter value; and the characterization pins pass unmodified (`AC-1` through `AC-7` for this row).

## Out of Scope
- Config parsing and the constructor shape (crawlrev003), the robots-cache collaborator decision and its three parameter removals (crawlrev008), the `max_depth` bound owner (crawlrev004), the conditional-header connection contract (crawlrev006), the hop constants and origin spellings (crawlrev010), the wrapper-module merge (crawlrev011), the docstring and argparse claims (crawlrev012), the request headers (crawlrev013), the `enqueue_links` signature, `pending` as loop state, and the `SCHEDULED_BUDGET_MULTIPLIER` value.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Run the pre-refactor mutation check and record the failure | Completed | 20261217-203142 | 20261217-203142 | Plan step 1, `AC-7`; evidence only, no file change: swapping `visited` and `origin` at the task-creation site failed 22 tests in `tests/rag/ingestion`, then reverted before the refactor began |
| 2 | Add `_CrawlSession` (new) with the nine fields and the bounds docstring | Completed | 20261217-203142 | 20261217-203142 | Plan step 1; landed at `orchestrator.py:43`; the execution-order caveat was superseded — crawlrev003/004/008 procedures for this file already landed, so the starting parameter counts were 7/10/6 and `config: dict` was absent. `pending` kept as the `crawl_site` local, not a field |
| 3 | Build the session in `crawl_site` and pass it as one extra argument | Completed | 20261217-203142 | 20261217-203142 | Plan step 1; suite green at this step; built once at `:135`; the connection open and the `finally` close stayed in `crawl_site` (`UNK-02`) |
| 4 | Reduce `_process_crawl_url_async` to the session plus `url` and `depth` | Completed | 20261217-203142 | 20261217-203142 | Plan step 2; `uv run pytest tests/rag/ingestion -q` green after each removal; landed at `:225` |
| 5 | Reduce `_drain_queue_to_tasks` to the session | Completed | 20261217-203142 | 20261217-203142 | Plan step 3; targeted run green after each removal; landed at `:207` |
| 6 | Reduce `_discover_links_of_unchanged_page` and pass `session.queue` at the two call sites | Completed | 20261217-203142 | 20261217-203142 | Plan step 4; landed at `:308`, call sites `:305` and `:323`; `AC-2` read-back green (no bare `queue: asyncio.Queue,` annotation remains) |
| 7 | Add the budget-sharing test in the companion test file | Completed | 20261217-203142 | 20261217-203142 | Plan step 5; `TestSharedCrawlSession.test_helpers_read_one_shared_session` at `tests/rag/ingestion/test_crawler_integration.py:923`-`:927`; file 33 passed at HEAD → 34 |
| 8 | Run the validation sequence (`rules/toolchain.md`) and the coverage run | Completed | 20261217-203142 | 20261217-203142 | Fast gates green on the changed files; `--full` green including ruff format/check with `PLC0415,I`, mypy (507 source files), lint-imports 10 contracts, bandit, the filtered full suite, and `diff-cover` at 100 percent on the cycle's changed lines against the 90 gate |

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
