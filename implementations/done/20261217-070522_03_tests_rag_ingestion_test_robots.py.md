## Goal
- Re-pin the two `CrawlOrchestrator` fixtures so the cache enters through the constructor, move the patch seam off `LinkDiscovery`'s private attribute, and add the two pins the old wiring could not express (REQ-005, REQ-007).

## Scope
**Release unit**: the injected collaborator and its wiring

## Assumptions
- `UNK-03` recommendation taken: the pin for the fail-loudly expectation is `TypeError` on construction without the argument, which is the construction contract, not a runtime validation.
- `UNK-04` recommendation taken: the existing `fetch_host()` call site is not renamed, so the eager-fetch pin keeps patching the method the code calls, which is `fetch_host()` at `scripts/rag/ingestion/orchestrator.py:118` (re-verified at execution; recorded cite `:137`).
- The five private-attribute reads the consumer scan lists are the assertions this row re-expresses: `tests/rag/ingestion/test_robots.py:406`, `tests/rag/ingestion/test_robots.py:416`, `tests/rag/ingestion/test_robots.py:548`, `tests/rag/ingestion/test_robots.py:553`, and `tests/rag/ingestion/test_robots.py:560` (re-verified at execution; recorded cites `:400`, `:410`, `:542`, `:547`, `:554` drift by 6 lines against HEAD). The identity comparison at `tests/rag/ingestion/test_robots.py:555` (recorded cite `:549`) is not one of them; it is crawlrev013's single re-pointed assertion and stays as that plan expects.
- This cycle's overlap finding for this file records that the identity comparison lives inside `test_respect_robots_true_injects_cache`, which this row also changes because it reads `crawler.link_discovery._robots_cache` at `tests/rag/ingestion/test_robots.py:548` (recorded cite `:547`). The compatible form is to change how the test obtains the cache and leave what the identity comparison compares to crawlrev013. Executed form: the comparison still compares the same two objects, but both are now the values captured from the two constructor calls, so no private read of `LinkDiscovery` remains in this file. Finding for crawlrev013: its row assumes a private read at this node to re-point, and this row removed it, so that plan's assumption for this file needs the owner's re-judgment; report-only, no change made here.
- The three pins named by the issue's Constraints keep their asserted behavior: fetch before the loop when a cache is present, no robots action when the policy is off, one `ensure_host()` per host, refusal before the request. `test_fetch_called_before_loop_when_cache_present` at `tests/rag/ingestion/test_robots.py:395` (recorded cite `:389`) is the assertion that must keep its meaning.
- Supplied values in the two fixtures stay the same; only the call shape changes, because crawlrev003 already owns the constructor call shape of the same two fixtures.
- File baseline: 30 passed before and after, which crawlrev013's row also expects. Measured at execution: 30 at HEAD, 32 after this row, which is 30 plus the two new pins.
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
- Add the `robots_cache` argument to the two `CrawlOrchestrator` constructions in `TestOrchestratorEagerFetch._orchestrator()` at `tests/rag/ingestion/test_robots.py:370` and `TestOrchestratorRobotsGuard._orchestrator()` at `tests/rag/ingestion/test_robots.py:434` (re-verified at execution; recorded cites `:367` and `:428` drift by 3 and 6 lines); `LinkDiscovery` keeps receiving the same value, so both sites are supplied explicitly (`REQ-005`).
- Move the patch seam from `disc._robots_cache.fetch_host` at `tests/rag/ingestion/test_robots.py:406` (recorded cite `:400`) to the injected instance passed to the constructor, so the spy is attached to the object the orchestrator acts on (`REQ-007`).
- Re-express `test_fetch_not_called_when_cache_absent` at `tests/rag/ingestion/test_robots.py:412` (recorded cite `:406`) so it asserts no robots request happens when the constructor receives `None`, instead of asserting on `disc._robots_cache` at `tests/rag/ingestion/test_robots.py:416` (recorded cite `:410`). Form confirmed with the owner before implementing: the pin asserts observable behavior at the mocked `fetch_html` boundary — no robots carrier and the page still fetched — in the same style as the existing `test_policy_off_takes_no_robots_action`, with no `patch(` added for it.
- Re-express `TestCrawlerWiring`'s three pins as observable behavior at the composition root: capture what `WebCrawler` supplies to the `LinkDiscovery` and `CrawlOrchestrator` constructors by patching those two module-level names in `rag.ingestion.crawler`, which asserts the composition root's public contract instead of reading `LinkDiscovery`'s private field. Form confirmed with the owner before implementing; the checker was run against the file after the change and reports no finding, and the same instance is still pinned to both sites.
- Add the two new pins: constructing `CrawlOrchestrator` without `robots_cache` raises `TypeError`, and an orchestrator injected with a cache and a `LinkDiscovery` built without one still issues the start-host fetch (`REQ-005`).
- Run `uv run pytest tests/rag/ingestion/test_robots.py -q` after each change rather than batching, per the issue's implementation instruction.

### Method
- Each pin asserts call order, refusal before the request, or a raised `TypeError`; no changed test reads another object's leading-underscore attribute (`AC-7`).
- The `stub_dns` fixture and the mocked-client tests in `TestRobotsCache` are untouched, so the outcome-table pins pass unmodified (`REQ-006`).
- The mutation check is run against this file's eager-fetch pin: delete the eager-fetch call, confirm `TestOrchestratorEagerFetch` fails, then restore.

### Details
- `TestCrawlerWiring` keeps its three pins and its meaning; the change is how the cache is obtained, not what the flag decides.
- `tools/check_mock_patch_targets.py` stays green. As recorded at generation this file contained no `patch(` literal, which is no longer true after execution: the wiring pins add two `patch(` calls on `rag.ingestion.crawler.LinkDiscovery` and `rag.ingestion.crawler.CrawlOrchestrator`. The checker reports no finding because each patch targets the module that uses the name at module level, which is the composition root under test, so the mock takes effect.

### Companion test files
- N/A: this row is the test row itself.

## Compatibility considerations
- The constructor contract change is matched by rows 1 and 2 in the same release unit, so this file cannot pass validation before those two rows land.
- The seven other `WebCrawler`-constructing test modules execute the composition root but do not name the cache, so they pass unmodified.
- Overlap with crawlrev010 on this file is compatible: that plan re-pins three `should_enqueue_link` assertions in `TestLinkDiscoveryRobots` at `tests/rag/ingestion/test_robots.py:327`, `tests/rag/ingestion/test_robots.py:343`, and `tests/rag/ingestion/test_robots.py:360` (re-verified at execution; recorded cites `:327`, `:343`, `:357`, the last landing on a constructor argument line at HEAD), which this row does not touch.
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
- Findings recorded at execution: the file's line cites drift by 3–6 lines against HEAD and are corrected above; `tools/detect_stale_references.py` reports no stale reference. The recorded 30 passed baseline is HEAD's count; after this row the file is 32 passed (the two new pins), which is the 30 plus two, so the baseline claim holds in form.
- Execution results: the file's pins are green at 32 passed; the mutation check was run as stated — with the eager-fetch call in `scripts/rag/ingestion/orchestrator.py` deleted, `TestOrchestratorEagerFetch` fails 2, and the file is green again when it is restored; `tests/rag/ingestion` 537 and `tests/rag` 1120 passed; `check_mock_patch_targets.py` and `check_test_taxonomy.py` report nothing; the gates run green, `diff-cover` on the cycle's changed lines at 100 percent against the 90 gate.
- Documentation: `N/A: no docs/00_index.md task-scope mapping for tests/`; no `docs/` file written in this cycle.
- Deploy hand-off: `N/A` for this row — `tests/` is not rsynced by `deploy.sh`; the plan's step 6 belongs to the `scripts/` rows and is `Pending` in the plan's Execution Status table, pending user confirmation.

## Completion criteria
- The two fixtures pass the cache through the constructor, no changed test asserts on another object's private attribute, the eager-fetch pin still pins fetch-before-loop, the two new pins pass, the mutation check fails as stated with the call deleted and passes when restored, and the file's 30 passed baseline holds (AC-5, AC-7, AC-8 for this row).

## Out of Scope
- The `should_enqueue_link` re-pinning crawlrev010 owns, the identity comparison crawlrev013 re-points, the constructor implementation (row 1), the composition-root wiring (row 2), the precondition statement (row 4), and the crawl-session object (crawlrev009).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the `robots_cache` argument to the two fixtures | Completed | 20261217-203142 | 20261217-203142 | Document generated this cycle (row 3); release-unit member; cites corrected against HEAD before implementing; the targeted run was green after each change |
| 2 | Move the patch seam onto the injected instance | Completed | 20261217-203142 | 20261217-203142 | Spy attached to the instance passed to the constructor, so the pin asserts the orchestrator's own path |
| 3 | Re-express the cache-absent pin as behavior | Completed | 20261217-203142 | 20261217-203142 | Owner-confirmed form: observable behavior at the mocked `fetch_html` boundary, no private read, matching `test_policy_off_takes_no_robots_action` |
| 4 | Re-express `TestCrawlerWiring`'s three pins at the constructor boundary | Completed | 20261217-203142 | 20261217-203142 | Owner-confirmed form: the two module-level names in `rag.ingestion.crawler` are patched and the supplied `robots_cache` values captured; adds `patch(` to the file, checker clean; crawlrev013's private-read assumption for this file no longer holds (report-only) |
| 5 | Add the `TypeError` pin and the injected-cache-with-no-`LinkDiscovery`-cache pin | Completed | 20261217-203142 | 20261217-203142 | Both pass; the file is 32 passed |
| 6 | Run the validation sequence (`rules/toolchain.md`) and the mutation check | Completed | 20261217-203142 | 20261217-203142 | Mutation check: eager-fetch call deleted → `TestOrchestratorEagerFetch` 2 failed, restored → green; `check_mock_patch_targets.py` and `check_test_taxonomy.py` clean; Started carries the completion-pass timestamp because the per-step time was not recorded in-session |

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
