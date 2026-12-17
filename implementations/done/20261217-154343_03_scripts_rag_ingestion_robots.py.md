## Goal
- Make the robots loop read the shared hop vocabulary and resolve hop targets through the shared resolver, so a `Location` with a fragment resolves to the same string as in the page loop (`REQ-001`), keeping the disallow-all outcome and its cap log (`REQ-005`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `_REDIRECT_STATUS`, `_MAX_ROBOTS_HOPS` and `_hop_target`'s resolution. The first behavior change here is the defrag by construction; document 08 records it as a failing-then-passing test.

## Assumptions
- The Plan was re-verified at HEAD `5e8a0d425` after crawlrev001-004 landed; locate every site by content, not by line number (the Plan's line references predate those commits). The Plan's `Depends on` bullet (crawlrev001) is satisfied: its decision point `_hop_policy` is in `http_fetcher.py`.
- `_MAX_ROBOTS_HOPS` is imported by `tests/rag/ingestion/test_robots.py` (document 06 changes that import); this procedure removes the name, so document 06 must follow it in the same change.
- Depends on procedure 01 for `REDIRECT_STATUSES`, `MAX_REDIRECT_HOPS`, `resolve_redirect_target`.
- Findings: the completion grep is clean after the edit; the cache key stays `parsed.netloc` (REQ-006), so no `origin_of` call belongs in this module. The defrag is not observable through the wire request, because `httpx` drops the fragment when it builds the request; document 08 pins it at the logged hop target instead. `test_robots.py` passes with the import updated by document 06 in the same change set (32 tests).

## Design decisions
- The resolver result is used as is (no slash strip) so the request path and the `robotparser` prefix match do not change (Plan UNK-03).

## Alternatives considered
- N/A: the Plan records the alternatives.

## Implementation
### Target file
`scripts/rag/ingestion/robots.py`

### Procedure
1. Switch the constants. 2. Switch the resolver in `_hop_target`. 3. Remove the now unused import.

### Method
- Import `MAX_REDIRECT_HOPS`, `REDIRECT_STATUSES`, `resolve_redirect_target` from `rag.ingestion.crawler_utils` (extend the existing import); delete `_REDIRECT_STATUS` and `_MAX_ROBOTS_HOPS` and their comments.
- In `ensure_host` use `range(MAX_REDIRECT_HOPS)`, `response.status_code in REDIRECT_STATUSES`, and `MAX_REDIRECT_HOPS` in the cap log.
- In `_hop_target` replace `target = str(urljoin(url, location))` by `target = resolve_redirect_target(url, location)`; keep the missing-`Location` warning and the `robots hop` info log.
- Remove `urljoin` from the `urllib.parse` import (keep `urlparse`).

### Details
- Both outcomes stay: a refused destination, a transport error, a missing `Location` and a cap overrun each store `_disallow_all_parser()`; the cap log text stays `redirect chain exceeds %d hops, refusing: %s`.
- After the edit `rg -n "_REDIRECT_STATUS|_MAX_ROBOTS_HOPS|urljoin" scripts/rag/ingestion/robots.py` returns nothing.

## Compatibility considerations
- A robots redirect whose `Location` carries a fragment now requests the defragged URL; the wire request for a fragment-free target is unchanged.

## Security considerations
- N/A: fail-closed behavior is unchanged: every failure row still stores disallow-all.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_robots.py -q` after document 06 updates the import; the four hop characterization tests keep their assertions; `ruff`, `mypy`, gates.

## Completion criteria
- No private hop constant remains in `robots.py`; hop targets resolve through the shared resolver; the disallow-all outcomes and the cap log are unchanged (`REQ-001`, `REQ-005`).

## Out of Scope
- The disallow-all policy change; the robots-cache wiring (crawlrev008); the test file edits (document 06).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Switch the status set and the hop cap to the shared vocabulary | Completed | 2026-12-17 | 2026-12-17 | shared vocabulary adopted; completion grep clean; robots module green with document 06 |
| 2 | Resolve hop targets through `resolve_redirect_target` | Completed | 2026-12-17 | 2026-12-17 | shared vocabulary adopted; completion grep clean; robots module green with document 06 |
| 3 | Run the validation sequence (`rules/toolchain.md`) and the robots tests | Completed | 2026-12-17 | 2026-12-17 | shared vocabulary adopted; completion grep clean; robots module green with document 06 |
| 4 | N/A: documentation is covered by the separate procedure for the crawler doc | N/A | 2026-12-17 | — | documentation covered by the separate procedure for the crawler doc |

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
- **Requirement ID**: `REQ-001` (shared vocabulary), `REQ-005` (distinct outcomes)
- **Source issue**: issues/20261214-221010_crawlrev010_hop-constants-normalization-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-153328_crawlrev010_hop-constants-normalization-duplication.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-154343
- **Related target files**: `scripts/rag/ingestion/robots.py`
