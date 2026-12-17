## Goal
- Add the shared hop vocabulary to `crawler_utils.py` (`REQ-001`: one status set, one hop cap, one resolver, one origin spelling), state `normalize_url`'s scope (`REQ-002`), and make same_host the single origin comparison used by `same_origin` and `redirect_allowed` (`REQ-003`).

## Scope
**Release unit**: origin comparison alignment

- In scope: the symbols below and the two docstrings. The Plan's phases 1 and 5 both touch this file; one document carries both because one document covers one file. The origin-comparison part (same_host, the `same_origin` and `redirect_allowed` edits) is the release unit and is validated on its own after the vocabulary part is green.

## Assumptions
- The Plan was re-verified at HEAD `5e8a0d425` after crawlrev001-004 landed; locate every site by content, not by line number (the Plan's line references predate those commits). The Plan's `Depends on` bullet (crawlrev001) is satisfied: its decision point `_hop_policy` is in `http_fetcher.py`.
- `normalize_url` equals the page loop's inline resolver body (`urldefrag` then `rstrip("/")`); the shared resolver deliberately omits the slash strip (Plan UNK-03).
- The chosen origin rule is hostname-based (Plan UNK-01, recommended and pinned by `test_default_port_normalized`); the only behavior change is that a same-host non-default-port link passes the enqueue prefilter.
- `crawler_utils.py` is excluded from the coverage report by `pyproject.toml`, so the new unit tests (document 08) are its coverage.
- Findings recorded at this run's HEAD (pre-implementation): the two duplicate status literals are confirmed (`http_fetcher.py` `_REDIRECT_STATUS`, `robots.py` `_REDIRECT_STATUS`); the hop caps are private to those two modules plus `test_robots.py`, which imports `_MAX_ROBOTS_HOPS`. `normalize_url` equals the page-loop resolver body (`urldefrag` then `rstrip("/")`); the robots resolver is join-only, so UNK-03's no-strip rule is required. `same_origin` did compare `netloc` while its docstring stated hostname, confirmed at HEAD. `test_default_port_normalized` still asserts hostname equality, so UNK-01's hostname rule stands and the procedure was executed as written.
- Drift against the Plan: `uv run mypy scripts` reports 502 source files at this HEAD, not the 508 the Plan cites; the file is 14286 B, still below the 32768 B gate.

## Design decisions
- Public names without underscore (REDIRECT_STATUSES, MAX_REDIRECT_HOPS) because two modules import them. origin_of keeps the `scheme://netloc` spelling so the cache key and the hop anchor still carry a non-default port.

## Alternatives considered
- N/A: the Plan records the rejected alternatives (a new `hop_vocab.py` module; per-loop constants with an alias).

## Implementation
### Target file
`scripts/rag/ingestion/crawler_utils.py`

### Procedure
1. Add the constants and the three helpers. 2. Add same_host and rewire `same_origin` and `redirect_allowed`. 3. Update the `normalize_url` and `same_origin` docstrings.

### Method
- Import: extend the `urllib.parse` import to `ParseResult, urldefrag, urljoin, urlparse`.
- Add `REDIRECT_STATUSES` (new) as `frozenset[int]` of `{301, 302, 303, 307, 308}` and `MAX_REDIRECT_HOPS` (new) set to 8, with a comment that the page loop and the robots loop share one hop bound.
- Add `resolve_redirect_target` (new) taking `current_url` and `location` strings: `target, _ = urldefrag(urljoin(current_url, location))` and return `target` (no trailing-slash strip).
- Add `origin_of` (new) taking a `url` string: `parsed = urlparse(url)` and return `f"{parsed.scheme}://{parsed.netloc}"`.
- Add `same_host` (new) taking `url` and `base` strings: `urlparse(url).hostname == urlparse(base).hostname`.
- `same_origin`: return `p1.scheme == p2.scheme and same_host(url, base)`; the docstring keeps "(scheme + hostname)" and adds that default and non-default ports are not compared.
- `redirect_allowed`: replace `p_origin.hostname != p_target.hostname` by `not same_host(origin, target)`; keep the scheme-upgrade rule and the docstring.
- `normalize_url` docstring: canonical for queue entries and persisted URLs; the page loop applies the trailing-slash strip to hop targets; the shared resolver does not strip it because on the robots path a slash change alters the request and the `robotparser` prefix-rule match.

### Details
- The module stays far below the 32768 B gate (12378 B at `5e8a0d425`). Do not touch `resolve_and_classify`, `pinned_url` or the address policy.
- `test_default_port_normalized` and the whole `test_crawler_redirects.py` table must pass unmodified.

## Compatibility considerations
- Callers see no change until documents 02, 03, 05 adopt the symbols; `same_origin`'s enqueue-prefilter behavior changes only for a same-host non-default-port link, pinned in document 08.

## Security considerations
- N/A: no new trust boundary; the address policy, the SSRF checks and the cross-host refusal at the decision point are unchanged (`redirect_allowed` still refuses a different host).

## Rollback considerations
- N/A: revert the commit; phases are independent so the origin part can be reverted alone.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_crawler_redirects.py tests/rag/ingestion/test_crawler_network_policy.py -q`; `uv run ruff check .`, `uv run mypy scripts`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- All five symbols exist and are used by documents 02, 03, 05; `same_origin` and `redirect_allowed` both call same_host; the docstrings state the scope (`REQ-001`, `REQ-002`, `REQ-003`).

## Out of Scope
- Changing which hops are allowed; the hop cap value; the failure outcomes; the robots-cache wiring; `resolve_and_classify`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add REDIRECT_STATUSES, MAX_REDIRECT_HOPS, resolve_redirect_target, origin_of, and the `normalize_url` docstring statement | Completed | 2026-12-17 | 2026-12-17 | implemented at HEAD; redirect/network-policy pins pass unmodified (49 passed) |
| 2 | Add same_host and rewire `same_origin` and `redirect_allowed` (release unit part) | Completed | 2026-12-17 | 2026-12-17 | implemented at HEAD; redirect/network-policy pins pass unmodified (49 passed) |
| 3 | Run the validation sequence (`rules/toolchain.md`) and the redirect and network-policy tests | Completed | 2026-12-17 | 2026-12-17 | implemented at HEAD; redirect/network-policy pins pass unmodified (49 passed) |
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
- **Requirement ID**: `REQ-001` (shared vocabulary), `REQ-002` (normalize_url scope), `REQ-003` (single origin comparison)
- **Source issue**: issues/20261214-221010_crawlrev010_hop-constants-normalization-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-153328_crawlrev010_hop-constants-normalization-duplication.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-154343
- **Related target files**: `scripts/rag/ingestion/crawler_utils.py`
