## Goal
- Re-pin the two `CrawlOrchestrator` fixtures so the cache enters through the constructor, move the patch seam off `LinkDiscovery`'s private attribute, and add the two pins the old wiring could not express (REQ-005, REQ-007).

## Scope
**Release unit**: the injected collaborator and its wiring

## Assumptions
- `UNK-03` recommendation taken: the pin for the fail-loudly expectation is `TypeError` on construction without the argument, which is the construction contract, not a runtime validation.
- `UNK-04` recommendation taken: the existing `fetch_host()` call site is not renamed, so the eager-fetch pin keeps patching the method the code calls, which is `fetch_host()` at `scripts/rag/ingestion/orchestrator.py:137`.
- The five private-attribute reads the consumer scan lists are the assertions this row re-expresses: `tests/rag/ingestion/test_robots.py:400`, `tests/rag/ingestion/test_robots.py:410`, `tests/rag/ingestion/test_robots.py:542`, `tests/rag/ingestion/test_robots.py:547`, and `tests/rag/ingestion/test_robots.py:554`. The identity comparison at `tests/rag/ingestion/test_robots.py:549` is not one of them; it is crawlrev013's single re-pointed assertion and stays as that plan expects.
- This cycle's overlap finding for this file records that the identity comparison lives inside `test_respect_robots_true_injects_cache`, which this row also changes because it reads `crawler.link_discovery._robots_cache` at `tests/rag/ingestion/test_robots.py:547`. The compatible form is to change how the test obtains the cache and leave what the identity comparison compares to crawlrev013.
- The three pins named by the issue's Constraints keep their asserted behavior: fetch before the loop when a cache is present, no robots action when the policy is off, one `ensure_host()` per host, refusal before the request. `test_fetch_called_before_loop_when_cache_present` at `tests/rag/ingestion/test_robots.py:389` is the assertion that must keep its meaning.
- Supplied values in the two fixtures stay the same; only the call shape changes, because crawlrev003 already owns the constructor call shape of the same two fixtures.
- File baseline: 30 passed before and after, which crawlrev013's row also expects.
- `check_test_taxonomy.py` reports nothing for this file, so no taxonomy registration is created by the additions.

## Design decisions
- The patch seam moves to the injected instance's public method, because asserting on another object's private attribute is what `REQ-007` forbids and what the old wiring could not express.
- The two new pins are expressed through observable behavior: construction raises `TypeError`, and an orchestrator injected with a cache while `LinkDiscovery` was built without one still issues the start-host fetch. Both are behavior the old wiring could not distinguish.

## Alternatives considered
- Keeping the private-attribute assertions and adding the pins on top: rejected by `REQ-007`, since the affected tests would still assert on another object's private attribute.
- Asserting the field through `orchestrator._robots_cache`: rejected, it is the same forbidden read under a different object.

## Implementation
### Target file
`tests/rag/ingestion/test_robots.py`

### Procedure
- Add the `robots_cache` argument to the two `CrawlOrchestrator` constructions in `TestOrchestratorEagerFetch._orchestrator()` at `tests/rag/ingestion/test_robots.py:367` and `TestOrchestratorRobotsGuard._orchestrator()` at `tests/rag/ingestion/test_robots.py:428`; `LinkDiscovery` keeps receiving the same value, so both sites are supplied explicitly (`REQ-005`).
- Move the patch seam from `disc._robots_cache.fetch_host` at `tests/rag/ingestion/test_robots.py:400` to the injected instance passed to the constructor, so the spy is attached to the object the orchestrator acts on (`REQ-007`).
- Re-express `test_fetch_not_called_when_cache_absent` at `tests/rag/ingestion/test_robots.py:406` so it asserts no robots request happens when the constructor receives `None`, instead of asserting on `disc._robots_cache` at `tests/rag/ingestion/test_robots.py:410`.
- Add the two new pins: constructing `CrawlOrchestrator` without `robots_cache` raises `TypeError`, and an orchestrator injected with a cache and a `LinkDiscovery` built without one still issues the start-host fetch (`REQ-005`).
- Run `uv run pytest tests/rag/ingestion/test_robots.py -q` after each change rather than batching, per the issue's implementation instruction.

### Method
- Each pin asserts call order, refusal before the request, or a raised `TypeError`; no changed test reads another object's leading-underscore attribute (`AC-7`).
- The `stub_dns` fixture and the mocked-client tests in `TestRobotsCache` are untouched, so the outcome-table pins pass unmodified (`REQ-006`).
- The mutation check is run against this file's eager-fetch pin: delete the eager-fetch call, confirm `TestOrchestratorEagerFetch` fails, then restore.

### Details
- `TestCrawlerWiring` keeps its three pins and its meaning; the change is how the cache is obtained, not what the flag decides.
- `tools/check_mock_patch_targets.py` stays green because this file contains no `patch(` literal; the tests assign spy functions to injected instances, which is outside the checker's scope.

### Companion test files
- N/A: this row is the test row itself.

## Compatibility considerations
- The constructor contract change is matched by rows 1 and 2 in the same release unit, so this file cannot pass validation before those two rows land.
- The seven other `WebCrawler`-constructing test modules execute the composition root but do not name the cache, so they pass unmodified.
- Overlap with crawlrev010 on this file is compatible: that plan re-pins three `should_enqueue_link` assertions in `TestLinkDiscoveryRobots` at `tests/rag/ingestion/test_robots.py:327`, `tests/rag/ingestion/test_robots.py:343`, and `tests/rag/ingestion/test_robots.py:357`, which this row does not touch.
- Overlap with crawlrev013 is compatible only in the form recorded in Assumptions: this row changes how `test_respect_robots_true_injects_cache` obtains the cache and leaves the identity comparison for crawlrev013 to re-point.

## Security considerations
- N/A: test changes only; no policy or trust-boundary decision.

## Rollback considerations
- N/A: revert the commit; this row is a release-unit member and reverts with rows 1 and 2.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_robots.py -q` is green before and after at the 30 passed baseline, including the two new pins and the eager-fetch pin (AC-5).
- Mutation check: delete the eager-fetch call in `scripts/rag/ingestion/orchestrator.py`, confirm `TestOrchestratorEagerFetch` fails, restore, and confirm it passes (Tests section mutation check, AC-5).
- `uv run pytest tests/rag/ingestion -q` at 514, then `uv run pytest tests/rag -q` at 1050, then the coverage run and `diff-cover` with `--fail-under=90` (AC-6).
- `uv run python tools/check_mock_patch_targets.py` and `uv run python tools/check_test_taxonomy.py` report nothing (AC-7, AC-8).

## Completion criteria
- The two fixtures pass the cache through the constructor, no changed test asserts on another object's private attribute, the eager-fetch pin still pins fetch-before-loop, the two new pins pass, the mutation check fails as stated with the call deleted and passes when restored, and the file's 30 passed baseline holds (AC-5, AC-7, AC-8 for this row).

## Out of Scope
- The `should_enqueue_link` re-pinning crawlrev010 owns, the identity comparison crawlrev013 re-points, the constructor implementation (row 1), the composition-root wiring (row 2), the precondition statement (row 4), and the crawl-session object (crawlrev009).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the `robots_cache` argument to the two fixtures | Pending | — | — | Document generated this cycle (row 3); release-unit member |
| 2 | Move the patch seam onto the injected instance | Pending | — | — | |
| 3 | Re-express the cache-absent pin as behavior | Pending | — | — | |
| 4 | Add the `TypeError` pin and the injected-cache-with-no-`LinkDiscovery`-cache pin | Pending | — | — | |
| 5 | Run the validation sequence (`rules/toolchain.md`) and the mutation check | Pending | — | — | Targeted run after each change |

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
- **Requirement ID**: `REQ-005` (constructor injection pins and the two new pins), `REQ-007` (observable behavior, no private-attribute assertion)
- **Source issue**: issues/20261214-221008_crawlrev008_robots-cache-plumbing.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-143223_crawlrev008_robots-cache-plumbing.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-070522
- **Related target files**: `tests/rag/ingestion/test_robots.py`
