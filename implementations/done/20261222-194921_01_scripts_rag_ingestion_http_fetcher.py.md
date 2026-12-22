## Goal
- Give `fetch_html` a caller-supplied conditional lookup consulted for each redirect target before the hop request, so a hop to a URL with a stored validator is requested conditionally and a 304 yields `NotModified` through the existing result path (REQ-001), and state the re-lookup identity rule in the `get_conditional_headers` docstring (REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Evidence freshness judgment: `check_evidence_freshness.py` exit 1 lists only the two archived source issues (moved to `issues/done/` in commit 9e1443f38) and the crawlrev001 Plan (its Step 4 status update); all listed changes are workflow artifacts, not code drift. Every code evidence row is `unchanged` at revision ce4c9bee2aba, and the five `unchecked` citations (`scripts/rag/ingestion/orchestrator.py:250` `:246-256`, `scripts/rag/ingestion/http_fetcher.py:370`, `tests/rag/ingestion/test_crawler_integration.py:962`, `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:99`) were manually verified against the current source.
- Cross-plan overlap judgment (`scripts/rag/ingestion/http_fetcher.py` shared with the crawlrev001, crawlrev004 and crawlrev006 Frozen Plans): compatible. The crawlrev001 procedure (generated earlier in this batch, `implementations/20261222-194245_01_scripts_rag_ingestion_http_fetcher.py.md`) inserts the self-redirect guard between `:175-177` and the `_hop_policy` call; this document's header-building edit sits in the request-construction region (`:119`, `:144-149`) and the hop-assignment tail (`:184`). The Plan's `Depends on` bullet pins crawlrev001 first; implement this document after it.
- Hop requests today reuse the pre-fetch lookup's validators (`req_headers` built once at `scripts/rag/ingestion/http_fetcher.py:119` and sent at `:144-149` on every hop); the per-hop re-lookup replaces them with the target's own validators (Plan Design "Secondary correction").

## Design decisions
- `fetch_html` gains an optional keyword parameter `conditional_lookup` (new), a callable `str -> dict[str, str] | None` defaulting to None: every existing call signature keeps working (Plan Design compatibility note; the only production caller is `orchestrator.py`, verified by `rg 'fetch_html('` at Plan Step 5).
- Lookup ownership stays with the orchestrator (crawlrev006 landed): `fetch_html` never opens a connection; the callable arrives already bound to the caller's session state, so no new module dependency or cross-layer import is added (`http_fetcher` keeps importing only `crawler_utils` and stdlib; `lint-imports` 10 contracts kept at Plan Step 5).
- The alias route (persist an alias of the pre-redirect URL and look up both) stays rejected: `documents.url` is UNIQUE-keyed and the alias would trigger the persisted-schema change gate (Plan Design).

## Alternatives considered
- Persisted pre-redirect alias with dual lookup: rejected in the Plan (schema change gate, no owner request for pre-redirect queryability); recorded here for traceability. No further alternative applies to this row.

## Implementation
### Target file
`scripts/rag/ingestion/http_fetcher.py`

### Procedure
- Add `conditional_lookup: Callable[[str], dict[str, str] | None] | None = None` as a keyword parameter of `fetch_html` (after `robots_cache`, `:96-102`).
- In the hop loop, after `current_url = target` is accepted (post-guard, post-`_hop_policy`, `:184`), rebuild the next hop's request headers from the lookup: when `conditional_lookup` (new) is not None, the headers for the next request are `conditional_lookup(current_url) or {}`; when it is None, keep today's `req_headers` behavior (`:119` unchanged). The initial request keeps using `extra_headers` (orchestrator pre-fetch lookup, per REQ-002 in the sibling document).
- Keep the existing 304 handling untouched: a conditional hop answering 304 already returns `NotModified()` through the in-loop 304 branch.
- Extend the `get_conditional_headers` docstring with the identity rule: the lookup follows the URL the fetch resolved to (per-hop re-lookup at the final URL), with no alias of the pre-redirect URL (REQ-003).

### Method
- Plain callable parameter, consulted once per accepted hop before the request is built; a lookup returning None or an empty dict issues the hop request with no validators. The lookup never mutates crawl state; only header construction changes.
- Header application stays inside the existing `self._request_headers(...)` shape (`:145`) so Host/SNI handling is unaffected.

### Details
- Import `Callable` from `collections.abc` (stdlib import, contract-safe).
- The loop's request call site (`:144-149`) takes the per-hop headers; extract the per-hop headers into a loop-local variable so the initial request (before any hop) still uses the `extra_headers`-derived `req_headers`.

## Compatibility considerations
- Existing behavior when `conditional_lookup` (new) is omitted is byte-for-byte today's behavior, so all current callers and pins stay green unchanged (AC-2).
- `orchestrator.py` is edited by the sibling document of this Plan to pass the lookup; validate the two files in the same implementation pass.

## Security considerations
- N/A: no trust-boundary change; the address policy, hop policy and pinned-connection request path are untouched by this row.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_crawler_integration.py tests/rag/ingestion/test_crawler_redirects.py -q` (Plan Validation plan row 1, with the sibling test document): the new two-run test sends `If-None-Match` on the hop to `/b` and takes the not-modified path; existing pins green.
- `uv run python tools/run_validation_gates.py`, then the `rules/toolchain.md` section 7 sequence (parallel suite with `--cov=scripts`, `coverage xml`, `diff-cover --fail-under=90`; baseline 97% TOTAL recorded in the Plan Design).

## Completion criteria
- A hop target with a stored validator row is requested conditionally and its 304 yields `NotModified` (AC-1 via the sibling test document); the `get_conditional_headers` docstring names the resolved-final-URL identity rule (AC-4); omitting the parameter reproduces today's behavior.

## Out of Scope
- `visited`/budget counter semantics (ingestrev001 Plan); ETag/last-modified parsing rules; the self-redirect cycle guard (crawlrev001, sequenced earlier); NotModified link-discovery re-fetch semantics (ragrev011, landed).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the `conditional_lookup` (new) parameter and per-hop header rebuild to `fetch_html` | Completed | — | 20261222-220400 | Changed files: scripts/rag/ingestion/http_fetcher.py (line refs shifted +4 by the crawlrev001 guard landed earlier in this batch) conditional_lookup keyword added after robots_cache; per-hop headers via loop-local hop_headers (request site now self._request_headers(hop_headers, ...)), rebuilt from conditional_lookup(current_url) or {} after the hop is accepted; Callable added to the collections.abc import; lint-imports 10 contracts KEPT |
| 2 | State the identity rule in the `get_conditional_headers` docstring | Completed | — | 20261222-220430 | identity-rule sentences appended to the get_conditional_headers docstring body (resolved-final-URL lookup, no pre-redirect alias); method docstrings are outside check_docstrings scope so the module-level grandfather is unaffected |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261222-223411 | Validate with the sibling orchestrator and test documents fast gates Pass, ruff and mypy Pass, targeted pair 53 passed with the change; the diff-cover run and the mutation check for the new branch are deferred to the sibling test document (cycle 5 of this batch), which is the test that covers this branch - validate the three crawlrev002 files as one pass validated as one crawlrev002 pass in the test cycle: fast gates Pass, full filtered suite Pass, diff-cover Pass (--fail-under 90); the mutation check for the new hop branch (lookup bypassed) was caught by the sibling test in that cycle |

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
- **Requirement ID**: `REQ-001` (per-hop conditional lookup), `REQ-003` (docstring identity rule)
- **Source issue**: `issues/20261221-045556_crawlrev002_conditional-lookup-final-url.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261222-185256_crawlrev002_conditional-lookup-final-url.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-194921
- **Related target files**: `scripts/rag/ingestion/http_fetcher.py`, `scripts/rag/ingestion/orchestrator.py`, `tests/rag/ingestion/test_crawler_integration.py`
