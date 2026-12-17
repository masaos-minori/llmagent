## Goal
- Follow the source changes in `test_robots.py`: import the shared hop constant and re-pin the three `should_enqueue_link` assertions to the value contract, keeping every characterization assertion (`REQ-004`, `REQ-007`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the import line, `assert route.call_count == _MAX_ROBOTS_HOPS`, and the three `should_enqueue_link` pins in the robots-filter class (`is False`, `is True`, `is True`).

## Assumptions
- The Plan was re-verified at HEAD `5e8a0d425` after crawlrev001-004 landed; locate every site by content, not by line number (the Plan's line references predate those commits). The Plan's `Depends on` bullet (crawlrev001) is satisfied: its decision point `_hop_policy` is in `http_fetcher.py`.
- Runs after procedures 03 and 04 (the constant is removed and the return type changes there); until both land this file fails, so the three belong in one change set.
- Findings: the import block is ordered so `rag.ingestion.crawler_utils` sits between `crawler` and `http_fetcher`, which is the position `ruff` requires for the new import; the cap assertion now reads the shared constant. The three pins were located by their test names and re-pinned by value (`is None`, the two exact URL strings); the module passes (32 tests) and no characterization assertion changed.

## Design decisions
- Re-pin by value, not by truthiness: a rejected link asserts `is None`; an accepted link asserts the exact resolved URL string, so the test would fail if the method returned an unrelated string.

## Alternatives considered
- N/A: the Plan records the alternatives.

## Implementation
### Target file
`tests/rag/ingestion/test_robots.py`

### Procedure
1. Change the import. 2. Re-pin three assertions. 3. Run the module.

### Method
- `from rag.ingestion.robots import _MAX_ROBOTS_HOPS, RobotsCache` becomes `from rag.ingestion.crawler_utils import MAX_REDIRECT_HOPS` plus `from rag.ingestion.robots import RobotsCache` (keep import order for `ruff`); `route.call_count == _MAX_ROBOTS_HOPS` becomes `== MAX_REDIRECT_HOPS`.
- In the robots filter tests: the disallowed case asserts `... is None`; the two allowed cases assert `... == "http://example.com/public"` and `== "http://example.com/private/x"` respectively (the second is the `robots_cache=None` case, resolved and normalized).

### Details
- Locate the three call sites by their test names (`test_denied_url_not_enqueued...`, `test_allowed_url_enqueued_when_cache_present`, `test_none_cache_preserves_behavior`); decisions stay identical.

## Compatibility considerations
- Characterization tests (hop refusal, hop follow, missing `Location`, cap) keep their assertions; only the import line differs.

## Security considerations
- N/A: test-only change.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_robots.py -q`; `ruff`, `mypy` for the tests directory per `rules/toolchain.md`; gates.

## Completion criteria
- The module passes with the new import and the three value-contract assertions; no characterization assertion changed (`REQ-004`, `REQ-007`).

## Out of Scope
- New tests (document 08); production code.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update the import and the cap assertion; re-pin the three `should_enqueue_link` assertions | Completed | 2026-12-17 | 2026-12-17 | import and cap assertion updated; three pins re-pinned by value; module green |
| 2 | Run the module and the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-17 | 2026-12-17 | import and cap assertion updated; three pins re-pinned by value; module green |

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
- **Requirement ID**: `REQ-004` (value contract), `REQ-007` (tests)
- **Source issue**: issues/20261214-221010_crawlrev010_hop-constants-normalization-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-153328_crawlrev010_hop-constants-normalization-duplication.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-154343
- **Related target files**: `tests/rag/ingestion/test_robots.py`
