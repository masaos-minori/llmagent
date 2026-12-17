## Goal
- Re-pin the four `should_enqueue_link` `is True`/`is False` assertions of the enqueue-filter class to the value contract, with unchanged decisions (`REQ-004`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `test_nofollow_links_excluded_when_skip_nofollow_true`-style tests at the four call sites (nofollow excluded, nofollow included, cross-origin excluded, same-origin included).

## Assumptions
- The Plan was re-verified at HEAD `5e8a0d425` after crawlrev001-004 landed; locate every site by content, not by line number (the Plan's line references predate those commits). The Plan's `Depends on` bullet (crawlrev001) is satisfied: its decision point `_hop_policy` is in `http_fetcher.py`.
- Runs after procedure 04 (the return type changes there).
- Findings: the four call sites were located by their docstrings; inputs and decisions are unchanged, and the expected strings are `http://example.com/link` and `http://same-origin.com/page` (neither has a trailing slash to strip), so the value contract pins the same decisions as before. `test_enqueue_links_respects_max_depth` in `test_crawler_retry_boundary.py` stays unmodified.

## Design decisions
- Same rule as document 06: rejected links assert `is None`, accepted links assert the exact resolved URL.

## Alternatives considered
- N/A: the Plan records the alternatives.

## Implementation
### Target file
`tests/rag/ingestion/test_crawler_integration.py`

### Procedure
1. Update four assertions. 2. Run the module.

### Method
- Nofollow excluded: `assert result is None`. Nofollow included (`http://start.com/` base, `href="http://example.com/link"`): `assert result == "http://example.com/link"`. Cross-origin excluded: `assert result is None`. Same-origin included (`href="/page"` against `http://same-origin.com/page`): `assert result == "http://same-origin.com/page"`.

### Details
- Locate the four tests by their docstrings (`Links with rel=nofollow ...`, `Cross-origin links are excluded ...`, `Same-origin links are included ...`); inputs stay unchanged.

## Compatibility considerations
- Other tests in the file stay unmodified.

## Security considerations
- N/A: test-only change.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_crawler_integration.py -q`; `ruff`; gates.

## Completion criteria
- The four assertions pin the value contract and pass with unchanged decisions (`REQ-004`).

## Out of Scope
- Production code; the robots-side pins (document 06).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-pin the four `should_enqueue_link` assertions to the value contract | Completed | 2026-12-17 | 2026-12-17 | four assertions re-pinned by value; module green |
| 2 | Run the module and the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-17 | 2026-12-17 | four assertions re-pinned by value; module green |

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
- **Requirement ID**: `REQ-004` (value contract)
- **Source issue**: issues/20261214-221010_crawlrev010_hop-constants-normalization-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-153328_crawlrev010_hop-constants-normalization-duplication.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-154343
- **Related target files**: `tests/rag/ingestion/test_crawler_integration.py`
