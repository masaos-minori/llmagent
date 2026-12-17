## Goal
- Add the new tests that pin the shared hop vocabulary: defrag parity (failing before document 03, passing after), hop-cap parity, and the origin port case (`REQ-007`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: one new test module `tests/rag/ingestion/test_crawler_utils_hops.py` (new). Test files are exempt from the module-size gate.

## Assumptions
- The Plan was re-verified at HEAD `5e8a0d425` after crawlrev001-004 landed; locate every site by content, not by line number (the Plan's line references predate those commits). The Plan's `Depends on` bullet (crawlrev001) is satisfied: its decision point `_hop_policy` is in `http_fetcher.py`.
- The defrag parity test is written to fail against the pre-change robots loop and pass after procedure 03: record the failing run in this procedure's Execution Status Notes by running it before procedure 03 lands when the procedures are executed in one session, or by `git stash`-free means (a worktree) otherwise.
- Uses the existing `stub_dns` fixture of `tests/conftest.py` and `respx` as `test_robots.py` does (`PUBLIC_IP`-style constants are redefined locally, not imported).
- Finding against the Method as written: the defrag parity cannot be pinned through the recorded request URL. `httpx` drops the fragment when it builds the request, so `respx` records `http://93.184.216.34/a/` for both the join-only target and the defragged target — the wire request is identical. The pin therefore reads the `robots hop` line the robots loop logs for the target it judged, which is the observable boundary of the resolver result; the request-URL assertion stays as the record that the wire request is unchanged.
- Red-then-green evidence: against HEAD's join-only robots loop the pin failed with `AssertionError: 'robots hop: http://example.com/robots.txt -> http://example.com/a/#frag' != '... -> http://example.com/a/'`; after procedure 03 the module is green (12 passed). The red run used a single-path `git checkout` of `scripts/rag/ingestion/robots.py` and the file was restored afterwards.

## Design decisions
- Test the two loops through their public entry points (`HttpFetcher.fetch_html`, `RobotsCache.ensure_host`) with `respx`, not through private helpers, so the tests observe the shared behavior.

## Alternatives considered
- N/A: the Plan records the alternatives.

## Implementation
### Target file
`tests/rag/ingestion/test_crawler_utils_hops.py` (new)

### Procedure
1. Create the module. 2. Run it against the robots loop before procedure 03 (defrag parity red), then after (green). 3. Run the whole module.

### Method
- Module docstring naming the three behaviors; local `PUBLIC_IP = "93.184.216.34"`.
- Defrag parity: a hop `Location: /a/#frag` from `http://example.com/start` resolves to `http://example.com/a/` in the robots loop and, after the page loop's own slash strip, to `http://example.com/a` there; assert via the request URL `respx` records that the robots request path carries no fragment (the pre-change robots loop sent the fragment's resolved string).
- Hop-cap parity: `respx` returns a 302 to a new URL for every request; assert the page loop (`fetch_html`) returns `FetchFailed()` after exactly `MAX_REDIRECT_HOPS` requests and the robots loop issues exactly `MAX_REDIRECT_HOPS` requests and then `is_allowed(...)` is `False`.
- Origin port case: `same_host("http://example.com:8080/a", "http://example.com/b") is True`, `same_origin(...)` with equal schemes is `True`, and `origin_of("http://example.com:8080/a") == "http://example.com:8080"`.
- Direct unit tests for `resolve_redirect_target` (relative, absolute, fragment) and `REDIRECT_STATUSES` membership.

### Details
- Mark the file `(new)` in this document's Target file line; the stale detector then skips the existence check.
- Place it in the existing `tests/rag/ingestion/` package (it already has tests; follow its `__init__`/conftest layout).

## Compatibility considerations
- N/A: test-only addition.

## Security considerations
- N/A: no secrets, no network: `respx` mocks all requests and `stub_dns` stubs resolution.

## Rollback considerations
- N/A: delete the new file.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_crawler_utils_hops.py -q`; `uv run pytest tests/rag/ingestion -q`; `ruff`; `uv run python tools/check_test_taxonomy.py`.

## Completion criteria
- Three behaviors pinned; the defrag parity test failed before procedure 03 and passes after, recorded in Notes (`REQ-007`).

## Out of Scope
- Production code; changing existing characterization tests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create the module with the resolver, origin and constant tests | Completed | 2026-12-17 | 2026-12-17 | defrag parity red at the join-only loop, green after procedure 03; 12 passed |
| 2 | Add the defrag parity and hop-cap parity tests; record the failing-then-passing sequence | Completed | 2026-12-17 | 2026-12-17 | defrag parity red at the join-only loop, green after procedure 03; 12 passed |
| 3 | Run the module and the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-17 | 2026-12-17 | defrag parity red at the join-only loop, green after procedure 03; 12 passed |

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
- **Requirement ID**: `REQ-007` (new tests)
- **Source issue**: issues/20261214-221010_crawlrev010_hop-constants-normalization-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-153328_crawlrev010_hop-constants-normalization-duplication.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-154343
- **Related target files**: `tests/rag/ingestion/test_crawler_utils_hops.py`
