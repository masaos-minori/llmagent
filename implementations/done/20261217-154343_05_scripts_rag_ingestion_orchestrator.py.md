## Goal
- Spell the origin string once through `origin_of` in both `orchestrator.py` derivations, with no key behavior change (`REQ-006`).

## Scope
**Release unit**: origin comparison alignment

- In scope: the start-anchor derivation `f"{parsed_start.scheme}://{parsed_start.netloc}"` and the per-URL robots key `f"{parsed_url.scheme}://{parsed_url.netloc}"`. Both belong to the release unit (Plan phase 5).

## Assumptions
- The Plan was re-verified at HEAD `5e8a0d425` after crawlrev001-004 landed; locate every site by content, not by line number (the Plan's line references predate those commits). The Plan's `Depends on` bullet (crawlrev001) is satisfied: its decision point `_hop_policy` is in `http_fetcher.py`.
- The two spellings produce identical strings for the same URL (`normalize_url` cannot change scheme or netloc), so this is single-spelling only (Plan Step 2 correction).
- Depends on procedure 01 for `origin_of`.
- Findings: both sites were located by their content, as the procedure states. Both parsed locals became unused and were dropped, which left the `urllib.parse` import unused in this module, so it was removed to keep `ruff` clean. `normalize_url(start_url)` remains for the queue entry, so the anchor and the key are the same strings as before.

## Design decisions
- Keep the robots cache keyed by host exactly as today; only the string construction moves.

## Alternatives considered
- N/A: the Plan records the alternatives.

## Implementation
### Target file
`scripts/rag/ingestion/orchestrator.py`

### Procedure
1. Import `origin_of`. 2. Replace the two f-string derivations. 3. Drop `parsed_start`/`parsed_url` locals only if they become unused.

### Method
- Import `origin_of` from `rag.ingestion.crawler_utils` (extend the existing import).
- Replace `origin = f"{parsed_start.scheme}://{parsed_start.netloc}"` by `origin = origin_of(start_url)` and `url_origin = f"{parsed_url.scheme}://{parsed_url.netloc}"` by `url_origin = origin_of(url)`; keep any other use of the parsed objects.

### Details
- Locate both sites by content: the comment `The crawl start origin (scheme://netloc) is the hop-policy anchor` and the `ensure_host(url_origin, client)` call.
- The existing eager-fetch and robots-disallow tests in `test_crawler_integration.py` and `test_robots.py` pin the behavior and stay unmodified.

## Compatibility considerations
- The strings are identical to today's, so cache keys and hop anchors do not change.

## Security considerations
- N/A: no trust boundary change.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion -q`; `ruff`, `mypy`, gates.

## Completion criteria
- Both derivations call `origin_of`; no other spelling of `scheme://netloc` remains in the file (`REQ-006`).

## Out of Scope
- Any change to the robots-cache key; the crawl loop structure.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the two origin derivations with `origin_of` | Completed | 2026-12-17 | 2026-12-17 | both derivations call origin_of; unused locals and the unused import dropped |
| 2 | Run the validation sequence (`rules/toolchain.md`) and `tests/rag/ingestion` | Completed | 2026-12-17 | 2026-12-17 | both derivations call origin_of; unused locals and the unused import dropped |
| 3 | N/A: documentation is covered by the separate procedure for the crawler doc | Completed | 2026-12-17 | 2026-12-17 | both derivations call origin_of; unused locals and the unused import dropped |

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
- **Requirement ID**: `REQ-006` (single origin spelling)
- **Source issue**: issues/20261214-221010_crawlrev010_hop-constants-normalization-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-153328_crawlrev010_hop-constants-normalization-duplication.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-154343
- **Related target files**: `scripts/rag/ingestion/orchestrator.py`
