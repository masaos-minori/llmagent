## Goal
- Give `CrawlOrchestrator` the cache as its own field through a required named constructor argument, delete the cross-module private-attribute read, and read that field in the three orchestrator-internal signatures instead of taking the value as a parameter (REQ-001, REQ-002, REQ-003).

## Scope
**Release unit**: the injected collaborator and its wiring

## Assumptions
- `UNK-01` recommendation taken, not owner-confirmed: the composition root owns construction and hands the same instance to both sites, so this row reads an injected collaborator rather than looking one up through another object.
- `UNK-03` recommendation taken: no runtime validation is added, because `None` is the documented off state and the orchestrator cannot read `respect_robots` without the config dict. The required argument with no default is the fail-loudly mechanism, and every guard that reads the field keeps its `is not None` form.
- `UNK-02` recommendation taken: `HttpFetcher`'s two per-call parameters stay, so this row removes only the orchestrator's own three parameters. `fetch_html()`'s parameter at `scripts/rag/ingestion/http_fetcher.py:106` and `_hop_policy()`'s at `scripts/rag/ingestion/http_fetcher.py:238` are not touched (re-verified at execution; the recorded cites `:101` and `:233` do not land on parameter lines at HEAD).
- `UNK-04` recommendation taken: no new call site is created here, so the eager start-host call at `scripts/rag/ingestion/orchestrator.py:118` keeps `fetch_host()` (re-verified at execution; recorded cite `:137`); only new call sites would use `ensure_host()`.
- `AC-3` form requirement recorded by this cycle's verification: the post-change line count lands at `10` only when one comment line that names `robots_cache` covers both remaining per-call carriers, so the comment is written once at the first remaining per-call use site rather than once per carrier.
- Shape caveat at the current HEAD: `CrawlOrchestrator.__init__` still takes `config: dict` at `scripts/rag/ingestion/orchestrator.py:82`. The new argument is added in the named-argument form crawlrev003 defines, so this row runs after that plan's procedure for the same file, which is the order the recommended sequence gives. Superseded at execution: crawlrev003's procedure for this file is already in `plans/done/`, HEAD `__init__` takes value arguments and `config: dict` is absent, so the named-argument form applies directly.
- Name this document introduces: the orchestrator's `_robots_cache` field, the name `REQ-003` asserts through. `LinkDiscovery` keeps its own field of the same name at `scripts/rag/ingestion/link_discovery.py:39` (re-verified at execution; recorded cite `:42`); the two fields belong to different objects and are not the same storage.

## Design decisions
- A required named argument with no default is the design that satisfies the issue's fail-loudly expectation without runtime validation: a caller that wires the cache only to `LinkDiscovery` now fails at construction instead of skipping the eager start-host fetch.
- The field is read through `self._robots_cache` inside the orchestrator because the orchestrator is the loop that owns those three signatures; the value stops being a per-call carrier on the orchestrator side.
- The two `HttpFetcher` call sites keep passing the value, and one comment states why they are per-call while the orchestrator is per-collaborator, which is the `REQ-003` explanation requirement.

## Alternatives considered
- Keeping the `getattr` with a default: rejected, `mypy` cannot see the read through `getattr` and the default keeps the silent skip that the eager fetch exists to prevent.
- Making the cache a crawl-session field: rejected, crawlrev009's own `Depends on` bullet records that it holds no session field for the cache and takes this Plan's decision as frozen.

## Implementation
### Target file
`scripts/rag/ingestion/orchestrator.py`

### Procedure
- Add `robots_cache: RobotsCache | None` as a required named argument to `CrawlOrchestrator.__init__` and store it as `self._robots_cache`, in the named-argument form crawlrev003 defines for this constructor (`REQ-001`).
- Delete the `getattr` read at `scripts/rag/ingestion/orchestrator.py:116` (re-verified at execution; recorded cite `:135`) and make the eager start-host fetch at `scripts/rag/ingestion/orchestrator.py:118` read the field (`REQ-002`).
- Drop the `robots_cache` parameter from `_drain_queue_to_tasks()` at `scripts/rag/ingestion/orchestrator.py:184`, `_process_crawl_url_async()` at `scripts/rag/ingestion/orchestrator.py:226`, and `_discover_links_of_unchanged_page()` at `scripts/rag/ingestion/orchestrator.py:315` (re-verified at execution; recorded cites `:214`, `:258`, `:338` drift, and `:338` is past the end of the 337-line HEAD file), and remove the call-site arguments that pass the value at `scripts/rag/ingestion/orchestrator.py:147` and `scripts/rag/ingestion/orchestrator.py:220` (recorded cites `:166` and `:239`) (`REQ-003`).
- Write one comment at the first remaining per-call use site stating that the `HttpFetcher` carriers stay per-call because the fetcher is not the loop owner (`REQ-003`).
- Run `uv run pytest tests/rag/ingestion/test_robots.py -q` after each signature change, one at a time, per the issue's implementation instruction.

### Method
- The guard shape is unchanged: the field is read with `is not None`, so `None` still means the policy is off and `TestOrchestratorRobotsGuard`'s policy-off pin keeps its meaning.
- The three signatures keep every other parameter, so the change is the removal of one parameter each plus the matching call-site arguments.
- The `HttpFetcher` calls at `scripts/rag/ingestion/orchestrator.py:268`, `scripts/rag/ingestion/orchestrator.py:273`, and `scripts/rag/ingestion/orchestrator.py:330` (re-verified at execution; recorded cites `:283`, `:288`, `:345`, the last past the end of the HEAD file) keep passing the value, now read from the field.

### Details
- The post-change `rg -c "robots_cache"` reading is `10`: eight surviving lines read the field or pass it to `HttpFetcher`, plus the field assignment and the one comment. Measured at execution: 10, with the comment placed at `scripts/rag/ingestion/orchestrator.py:257`, the first remaining per-call use site (the recorded AC-3 form). HEAD read 14 before the change, so the target is a landing count, not a drop from an already-10 file.
- `radon cc` before any change is `crawl_site` C (11) and the class B (7); removing the parameter and the read does not raise either — confirmed after the change (crawl_site C (11), class B (7)).
- The file is 13818 B at HEAD against the 32768 B gate, not the 14309 B recorded at generation, and it grew to 14127 B with this row (the comment line and the field assignment outweigh the removed parameters), so no `tools/check_module_size_baseline.txt` row moves; `bandit` reports 0 findings for it.

### Companion test files
- N/A: the plan's test row is its own target row with its own document; this document does not change it.

## Compatibility considerations
- Consumer scan records exactly three construction sites for this constructor: `scripts/rag/ingestion/crawler.py` (row 2) and the two fixtures in `tests/rag/ingestion/test_robots.py` (row 3), all inside this plan's allocation, so a required argument is a public contract change with no out-of-repo caller documented.
- The `AsyncMock` and spy doubles in `tests/rag/ingestion/test_robots.py` are argument-shape agnostic once the fixtures pass the cache, so the assertions that survive mean the same behavior; the file's 30 passed baseline must hold.
- `PYTHONPATH=tools uv run lint-imports` keeps the 10 contracts: no contract mentions `rag.ingestion.robots`, and this row adds no import edge.
- `uv run mypy scripts` is green at 512 source files after the change; the read becomes visible to mypy because it is a field read rather than a `getattr`.
- Recorded coverage state, not re-measured this cycle: this file is at 99 percent with line 176 uncovered, and `tests/rag/ingestion -q` is 514 passed.

## Security considerations
- N/A: no policy or trust-boundary decision; the robots outcome table, the fail-closed rows, and the opt-in `respect_robots = false` default are unchanged (`REQ-006`).

## Rollback considerations
- N/A: revert the commit. This row is a release-unit member, so it reverts together with rows 2 and 3; reverting this row alone leaves `crawler.py` and the fixtures passing an argument the constructor does not take.

## Validation plan
- Read-back: `rg -n "getattr\(" scripts/rag/ingestion` returns no hit, and `rg -c "robots_cache" scripts/rag/ingestion/orchestrator.py` is at most 10 with every remaining occurrence the field, the guard that reads it, or a `HttpFetcher` call argument covered by the comment (AC-2, AC-3).
- `uv run pytest tests/rag/ingestion/test_robots.py -q` after each signature change, then `uv run pytest tests/rag/ingestion -q` at the 514 baseline and `uv run pytest tests/rag -q` at the 1050 baseline (AC-5, AC-6).
- `uv run mypy scripts`, `PYTHONPATH=tools uv run lint-imports`, `uv run ruff check`, `uv run ruff format --check`, `uv run python tools/check_docstrings.py`, `uv run python tools/check_mock_patch_targets.py` (AC-8).
- Findings recorded at execution: every line cite in this document drifted by 19–21 lines against HEAD; `tools/detect_stale_references.py` reports no stale reference because the constructs still resolve, and the cites above carry the verified HEAD positions. `tests/rag/ingestion` measured 537 passed and `tests/rag` 1120 passed, so the recorded 514 and 1050 baselines are generation-time values.
- Execution results: read-back green (`getattr(` no hit in `scripts/rag/ingestion`, `rg -c "robots_cache"` = 10, comment at `:257`); `tests/rag/ingestion/test_robots.py -q` green after each signature change; `uv run python tools/run_validation_gates.py --full` green (mypy on the primary invocation, `lint-imports` 10 contracts, `check_docstrings.py` no new violation, `check_mock_patch_targets.py` no finding, `diff-cover` 100 percent on this file's changed lines against the 90 gate).
- Documentation: `N/A: no docs/00_index.md task-scope mapping for scripts/rag/ingestion/orchestrator.py`; no `docs/` file written in this cycle.
- Deploy hand-off: not this row's step — the plan's step 6. `scripts/` is changed and `deploy.sh` rsyncs it, so the hand-off modifies shared infrastructure and needs user confirmation; it was not run and stays `Pending` in the plan's Execution Status table.

## Completion criteria
- `CrawlOrchestrator.__init__` has `robots_cache` with no default and stores it as the orchestrator's own field; no read of another object's leading-underscore attribute remains in `scripts/rag/ingestion`; the three internal signatures read the field; the construction-contract pin and the observable-behavior pins pass, and the read-back counts read as stated (AC-1, AC-2, AC-3, AC-8 for this row).

## Out of Scope
- The composition-root wiring (row 2) and the test re-pinning (row 3), the `HttpFetcher` shape decision deferred to crawlrev009, the crawl-session object, the hop constants and hop-URL normalization (crawlrev010), and the single precondition statement in `scripts/rag/ingestion/robots.py` (row 4).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the required named argument and the field | Completed | 20261217-203142 | 20261217-203142 | Document generated this cycle (row 1); runs after crawlrev003's procedure for this file — already archived, so the caveat was superseded; landed at `:83` and `:97`. Per-step execution times earlier in this session were not recorded, so Started carries the completion-pass timestamp |
| 2 | Delete the `getattr` read and read the field in the eager fetch | Completed | 20261217-203142 | 20261217-203142 | Read at `:152`/`:153`; no leading-underscore cross-object read remains in `scripts/rag/ingestion` |
| 3 | Drop the parameter from the three internal signatures and the matching call-site arguments | Completed | 20261217-203142 | 20261217-203142 | Targeted test run green after each change (`tests/rag/ingestion/test_robots.py -q`) |
| 4 | Write the one comment covering both remaining per-call carriers | Completed | 20261217-203142 | 20261217-203142 | `AC-3` lands at 10 only with a single comment line; written once at the first remaining per-call use site (`:257`) |
| 5 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261217-203142 | 20261217-203142 | Fast gates green on the changed files; `--full` green including mypy, lint-imports, bandit, the filtered full suite, and `diff-cover` at 100 percent on this file's changed lines |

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
- **Requirement ID**: `REQ-001` (required named argument and field), `REQ-002` (no cross-module private read), `REQ-003` (field read inside the orchestrator), `REQ-006` (unchanged policy outcomes)
- **Source issue**: issues/20261214-221008_crawlrev008_robots-cache-plumbing.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-143223_crawlrev008_robots-cache-plumbing.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-070522
- **Related target files**: `scripts/rag/ingestion/orchestrator.py`
