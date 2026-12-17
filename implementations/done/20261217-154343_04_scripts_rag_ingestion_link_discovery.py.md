## Goal
- Give `LinkDiscovery` a single join per anchor: `should_enqueue_link` returns the resolved URL or `None`, and `enqueue_links` enqueues that value (`REQ-004`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `should_enqueue_link` and the loop body of `enqueue_links`. The method's contract changes from `bool` to `str | None`; its only production caller is `enqueue_links`. `enqueue_links`' signature is untouched (crawlrev009's frozen constraint).

## Assumptions
- The Plan was re-verified at HEAD `5e8a0d425` after crawlrev001-004 landed; locate every site by content, not by line number (the Plan's line references predate those commits). The Plan's `Depends on` bullet (crawlrev001) is satisfied: its decision point `_hop_policy` is in `http_fetcher.py`.
- After crawlrev004 the depth gate is `depth_within_bound` at the top of `enqueue_links`; it stays as is.
- The decision logic (nofollow, `same_origin`, robots) is unchanged; only the return value changes, so an anchor that passed before returns a non-empty string and a rejected one returns `None`.
- Findings: the second join and the `href` local in `enqueue_links` were confirmed at HEAD and removed; `urljoin` now appears as the import plus one call inside `should_enqueue_link`. `depth_within_bound` at the top of `enqueue_links` stays as is. The signature change is internal: the only production caller is `enqueue_links`.

## Design decisions
- Return `str | None` rather than a tuple or a second helper: the resolved URL is the only extra datum, and `None` is the existing rejection signal.

## Alternatives considered
- N/A: the Plan records the alternatives.

## Implementation
### Target file
`scripts/rag/ingestion/link_discovery.py`

### Procedure
1. Change `should_enqueue_link`'s return type and returns. 2. Use the returned value in `enqueue_links`. 3. Drop the unused `urljoin` call in the loop.

### Method
- Signature: `def should_enqueue_link(self, a_tag: Tag, current_url: str, start_url: str) -> str | None:`; docstring says it returns the normalized absolute URL to enqueue, or `None` when the link is filtered.
- Body: a non-`str` `href` returns `None`; each `return False` becomes `return None`; the final `return True` becomes `return next_url`; the join `normalize_url(urljoin(current_url, str(href)))` stays once, inside this method.
- `enqueue_links`: `next_url = self.should_enqueue_link(a, current_url, start_url)`; `if next_url is None: continue`; `queue.put_nowait((next_url, depth + 1))`; delete the second `normalize_url(urljoin(...))` and the `href` local.
- Keep the `urljoin` import (still used once) and the `normalize_url` import.

### Details
- `rg -n "urljoin" scripts/rag/ingestion/link_discovery.py` shows the import and one call.
- Seven test call sites assert `is True`/`is False` and are re-pinned by documents 06 and 07 in the same release; `test_enqueue_links_respects_max_depth` in `test_crawler_retry_boundary.py` stays unmodified.

## Compatibility considerations
- Only an internal method contract changes; queue entries are identical strings to today's.

## Security considerations
- N/A: no trust boundary change.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_crawler_integration.py tests/rag/ingestion/test_robots.py tests/rag/ingestion/test_crawler_retry_boundary.py -q` after documents 06 and 07 re-pin the assertions; `ruff`, `mypy`, gates.

## Completion criteria
- One join per anchor; the enqueue decision and the enqueued value come from the same computation (`REQ-004`).

## Out of Scope
- The enqueue rules; `enqueue_links`' signature; the depth bound owner.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Change `should_enqueue_link` to return the resolved URL or `None` and enqueue that value | Completed | 2026-12-17 | 2026-12-17 | single join confirmed; pins re-pinned by docs 06 and 07; module green |
| 2 | Run the validation sequence (`rules/toolchain.md`) and the three affected test modules | Completed | 2026-12-17 | 2026-12-17 | single join confirmed; pins re-pinned by docs 06 and 07; module green |
| 3 | N/A: documentation is covered by the separate procedure for the crawler doc | Completed | 2026-12-17 | 2026-12-17 | single join confirmed; pins re-pinned by docs 06 and 07; module green |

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
- **Requirement ID**: `REQ-004` (single join per anchor)
- **Source issue**: issues/20261214-221010_crawlrev010_hop-constants-normalization-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-153328_crawlrev010_hop-constants-normalization-duplication.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-154343
- **Related target files**: `scripts/rag/ingestion/link_discovery.py`
