## Goal
- Replace the orchestrator's eight `config.get` fallbacks with named constructor arguments, so the four required keys that today get contradicting defaults are supplied by the single parse point (REQ-001, one read per required key; REQ-004, named arguments).

## Scope
**Release unit**: single parse point and its three component signatures

## Assumptions
- Per the plan's Design, this row adds no validation: the required-key `ValueError` stays in `scripts/rag/ingestion/crawler.py`.
- Cross-plan overlaps on this file are compatible (plan Assumptions): crawlrev002 reads the imported language constant at the guard, crawlrev004 removes this file's own copy of the depth bound, crawlrev005 moves imports, crawlrev006 moves a deferred import, crawlrev008 adds a cache constructor argument, crawlrev009 adds a session parameter, crawlrev010 calls the shared origin vocabulary, crawlrev013 deletes class-level copies; none of them reads a config fallback. Recorded line numbers shift once those plans land, so regions are re-located by content.
- The comment at `scripts/rag/ingestion/orchestrator.py:94` must stay truthful: after the move the values arrive as arguments, so the comment names the parse point as their source instead of saying the values are parsed like `HttpFetcher`'s.

## Design decisions
- Eight keyword-only arguments with no defaults; the delay, depth, page, concurrency, timeout, and the three connection settings keep their names as fields so the BFS bounds and the sleep calls are untouched.
- `config: dict` is removed rather than kept as an optional override, because `REQ-004` forbids a dict-shaped boundary here.

## Alternatives considered
- Keeping `config: dict` for the optional settings only; rejected, it would leave two shapes for the same boundary and the plan's requirement forbids a `.get` read in this file.

## Implementation
### Target file
`scripts/rag/ingestion/orchestrator.py`

### Procedure
- Replace the `config: dict` parameter with required keyword-only arguments for the eight values read at `scripts/rag/ingestion/orchestrator.py:89-98`: fetch_timeout, crawl_delay, max_depth, crawl_concurrency, max_pages, rag_db_path, sqlite_timeout, sqlite_busy_timeout_ms.
- Assign each field from its argument, keeping the float, int, str conversions.
- Reword the comment at `scripts/rag/ingestion/orchestrator.py:94` to name the parse point as the source.

### Method
- Only the origin of the values moves; the field names, types, and the consumers stay.

### Details
- Consumer lines stay untouched: `scripts/rag/ingestion/orchestrator.py:103`, `:108-109`, `:115`, `:121`, `:125-127`, `:220`, `:277`, `:341`, `:343`.

## Compatibility considerations
- The call site `scripts/rag/ingestion/crawler.py:119` breaks until row 8 supplies the values, so this row is validated inside the release unit with phase 4.
- The values the two fixtures in `tests/rag/ingestion/test_robots.py` pass must be supplied with the same values the defaults produced, including the three settings those fixtures do not name today (row 7).

## Security considerations
- N/A: no policy decision moves here; the connection settings reach `scripts/rag/db_connection.py` with identical values.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_robots.py -q` after row 7 lands: green with the same values.
- `rg -c 'config\.get\("' scripts/rag/ingestion/orchestrator.py` reports zero (AC-1).
- `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` stays green at 730 source files; `PYTHONPATH=scripts uv run lint-imports` stays at 10 contracts kept.

## Completion criteria
- Zero `config.get` reads in this file, eight named arguments with no defaults, the comment truthful, and the recorded ingestion baseline green.

## Out of Scope
- The depth bound owner decision (crawlrev004); the dead dequeue clause; the cache argument (crawlrev008); the session parameter (crawlrev009); the language guard (crawlrev002); the parse point that supplies the values (row 8).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the config parameter with the eight named arguments | Completed | 20261217-122400 | 20261217-122400 | Files: scripts/rag/ingestion/orchestrator.py; Step 2 checks clean (structure no findings, stale clean, freshness re-verified after the change). Line drift: procedure cites the read block at :89-98, current pre-change source was :90-101 and the config parameter at :84 was :84. Applied the eight required keyword-only arguments after the five collaborator arguments, each field assigned from its argument with the float, int, and str conversions kept, so field names and types are unchanged and the consumers the procedure lists stay untouched |
| 2 | Reword the comment so it names the parse point | Completed | 20261217-122400 | 20261217-122400 | The comment now names the single parse point in scripts/rag/ingestion/crawler.py as the source of the three connection settings instead of saying they are parsed like HttpFetcher's, which is what the change makes true |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261217-122400 | 20261217-124630 | AC-1 reports zero config.get for this file. ruff format check and check pass; run_validation_gates.py fast mode all Pass for this file; vulture clean; bandit at the CI gate level reports no finding; radon reports no C or higher; lint-imports stays at 10 contracts kept. Targeted tests are 27 passed 3 failed at 20261217-122400; the 3 failures are the TypeError from the WebCrawler construction path, scripts/rag/ingestion/crawler.py:103, attributed to row 8 inside the release unit. mypy reports call-arg findings at crawler.py for this constructor, the same recorded red state. File count is 728 source files at HEAD, not the recorded 730 Cleared at the end-of-unit run, mypy reports no issues across scripts/ tests/eventbus tools, so the call-arg findings for this constructor are gone. Target module test_robots.py is 30 passed at 20261217-124630. Full suite 19849 passed 1 skipped, this file 100 percent in diff-cover. The call at scripts/rag/ingestion/orchestrator.py:127 that feeds scripts/rag/db_connection.py receives identical values, so the plan's consumer scan stays not affected |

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
- **Requirement ID**: `REQ-001` (one read per required key), `REQ-004` (component constructors take named arguments, no fallback)
- **Source issue**: issues/done/20261214-221003_crawlrev003_crawler-config-parse-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-235722_crawlrev003_crawler-config-parse-duplication.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-214858
- **Related target files**: `scripts/rag/ingestion/orchestrator.py`
