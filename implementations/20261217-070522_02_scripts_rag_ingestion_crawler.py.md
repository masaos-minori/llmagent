## Goal
- Make the composition root hand the one constructed cache to `CrawlOrchestrator` as well as to `LinkDiscovery`, from the same construction it already performs (REQ-001).

## Scope
**Release unit**: the injected collaborator and its wiring

## Assumptions
- `UNK-01` recommendation taken, not owner-confirmed: the composition root owns construction and hands the same instance to both, so no second `RobotsCache` is constructed here; `scripts/rag/ingestion/crawler.py:104` stays the single construction site, which the consumer scan confirms.
- The conditional construction stays: the value is `None` when `respect_robots` is off, and `None` is still a legal value for a required argument, so the off state does not need a default.
- Only one keyword argument is added at `scripts/rag/ingestion/crawler.py:112`, the `CrawlOrchestrator` construction, because the value is already in scope from `scripts/rag/ingestion/crawler.py:104` and used at `scripts/rag/ingestion/crawler.py:109` for `LinkDiscovery`.
- Row 1 defines the constructor argument this row supplies; the two rows are one release unit because neither passes validation alone.

## Design decisions
- Passing the same instance rather than constructing a second cache keeps one parser cache per crawl, which is what the per-host idempotent load and the outcome-table tests assume.
- No import edge is added: `RobotsCache` is already imported at module level in `scripts/rag/ingestion/crawler.py`, so `lint-imports` cannot be affected.

## Alternatives considered
- Constructing a second cache for the orchestrator: rejected, it would duplicate the parser cache and give the two sites different views of the same host.
- Keeping the private read and passing nothing: rejected by `REQ-001`, which is what makes the silent skip a construction error.

## Implementation
### Target file
`scripts/rag/ingestion/crawler.py`

### Procedure
- Pass the constructed cache to `CrawlOrchestrator` at `scripts/rag/ingestion/crawler.py:112` as the `robots_cache` keyword argument, from the same value `LinkDiscovery` receives at `scripts/rag/ingestion/crawler.py:109` (`REQ-001`).

### Method
- The argument name matches the constructor parameter row 1 creates; the value expression is unchanged, so the `respect_robots` conditional remains the single place the off state is decided.

### Details
- The module is 9805 B against the 32768 B gate and has no `tools/check_module_size_baseline.txt` row; `bandit` reports 0 findings.
- The file is absent from `tools/check_docstrings_baseline.txt`, and this row does not touch its module docstring, so the docstring checker's work on this file is unchanged.

### Companion test files
- N/A: the test row of this plan is row 3, which has its own document.

## Compatibility considerations
- Eight test modules execute this construction: `tests/rag/ingestion/test_robots.py` and the seven other `WebCrawler`-constructing modules named in the plan's Tests section, so the added keyword argument must not change any of their supplied values; they construct `WebCrawler` with a config dict and do not name the cache.
- `TestCrawlerWiring`'s three pins keep their meaning: flag off leaves the cache `None`, flag on injects a `RobotsCache`, absent flag defaults to off. This row does not change the flag semantics, which `REQ-006` freezes.
- Overlap with crawlrev013 on this file is compatible: that plan replaces the class-level identity used by the same `RobotsCache` construction and records that its row lands after this plan's construction site.
- `scripts/` is rsynced as a whole by `deploy/deploy.sh` and no `cp` line changes; the change reaches the running ingestion path only after `tools/manage_binaries.py check` and the rebuild or process restart the deploy skill requires.

## Security considerations
- N/A: no policy or trust-boundary decision; the fail-closed address policy and the allowlist ownership are unchanged.

## Rollback considerations
- N/A: revert the commit; this row is a release-unit member and reverts with rows 1 and 3.

## Validation plan
- `uv run pytest tests/rag/ingestion -q` at the 514 baseline, then `uv run pytest tests/rag -q` at the 1050 baseline (AC-6).
- `uv run ruff check`, `uv run ruff format --check`, `uv run mypy scripts` at the 512-file baseline, `PYTHONPATH=tools uv run lint-imports` (AC-8).
- Read-back for `AC-1`: one `RobotsCache` construction in `scripts/rag/ingestion/crawler.py` and the same value supplied to both collaborators.

## Completion criteria
- The composition root passes the constructed instance to both collaborators from one construction, the eight executing test modules pass unmodified, and `AC-1` reads as stated (AC-1, AC-8 for this row).

## Out of Scope
- The constructor shape and the field read (row 1), the test re-pinning (row 3), the precondition statement (row 4), the crawl-session object (crawlrev009), the class-level identity and header dict (crawlrev013), and the docstring and argparse claims (crawlrev012).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Pass the constructed cache to `CrawlOrchestrator` from the same construction | Pending | — | — | Document generated this cycle (row 2); release-unit member with rows 1 and 3 |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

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
- **Requirement ID**: `REQ-001` (the composition root hands the same instance to both sites)
- **Source issue**: issues/20261214-221008_crawlrev008_robots-cache-plumbing.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-143223_crawlrev008_robots-cache-plumbing.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-070522
- **Related target files**: `scripts/rag/ingestion/crawler.py`
