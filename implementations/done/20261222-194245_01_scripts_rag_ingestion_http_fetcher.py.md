## Goal
- Add the `target == current_url` self-redirect cycle guard to the `fetch_html` hop loop with a distinct self-redirect log reason, so a trailing-slash canonicalizing server fails fast instead of burning the hop budget (REQ-001 guard, REQ-002 distinct reason).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Cross-plan overlap judgment (`scripts/rag/ingestion/http_fetcher.py` shared with the crawlrev002, crawlrev004 and crawlrev006 Frozen Plans): compatible sequencing dependency; the crawlrev004 Plan pins the order crawlrev001 → crawlrev002 → crawlrev004 via its `Depends on` bullets, and crawlrev006 deletes a module-level constant outside this document's edit region.
- Cross-plan overlap judgment (`tests/rag/ingestion/test_crawler_redirects.py` shared with the ingestrev001 Frozen Plan): compatible; that Plan adds a dedup characterization assertion to the existing `test_same_host_upgrade_followed_and_persisted_under_final_url` (`tests/rag/ingestion/test_crawler_redirects.py:226`), this document adds a new self-redirect case to `TestCrawlRedirects` — no shared test function or assertion.
- The guard compares after `_redirect_target`'s `.rstrip("/")` normalization (`scripts/rag/ingestion/http_fetcher.py:347`); a queued slashless URL plus a trailing-slash `Location` therefore collapses to a fixed point and is refused.

## Design decisions
- The guard sits between the None check and `_hop_policy`, reusing the existing `refused redirect hop: %s (%s)` log shape (`scripts/rag/ingestion/http_fetcher.py:182`) with the new reason string `self-redirect refused`; the refusal issues no request and mutates no state, matching the four existing refusal reasons.
- `_redirect_target` and `_hop_policy` stay unmodified; the hop budget semantics stay as-is (multi-URL cycles remain bounded by `MAX_REDIRECT_HOPS`, per the Plan Out-of-Scope).

## Alternatives considered
- N/A: the Plan resolved the guard-vs-preserve-slash question in favor of the refusal guard (the Issue's recorded default route); no further alternative applies to this row.

## Implementation
### Target file
`scripts/rag/ingestion/http_fetcher.py`

### Procedure
- In the `fetch_html` hop loop, insert the guard after `target = self._redirect_target(response, current_url)` and its None check (`:175-177`) and before the `_hop_policy` call (`:178`): when `target == current_url`, log `refused redirect hop: %s (self-redirect refused)` with the target and return `FetchFailed`.

### Method
- Plain equality on the normalized strings: `current_url` is either the queued URL or the previous hop's already-`rstrip`-normalized target assigned at `:184`, so the comparison after `_redirect_target` catches the trailing-slash fixed point on the first hop and any later identical hop.
- Return `FetchFailed` immediately: the hop budget is not consumed further and no request leaves the client (REQ-001).

### Details
- Log wording stays one distinct reason string inside the existing error call shape so operators can tell a self-redirect apart from `cross-origin hop refused`, `same-host downgrade refused`, `non-public destination`, and `robots denied` (REQ-002).

### Companion test files
- `tests/rag/ingestion/test_crawler_redirects.py`
  - Procedure: add `test_self_redirect_trailing_slash_refused` (new) to `TestCrawlRedirects`: queue the slashless form, answer with a 301 whose `Location` carries the trailing slash, assert exactly one route call, `_saved_urls(config["rag_src_dir"]) == []`, and the self-redirect reason in the log (caplog); keep the multi-hop cap test in `tests/rag/ingestion/test_crawler_utils_hops.py` green unmodified.
  - Validation: `uv run pytest tests/rag/ingestion/test_crawler_redirects.py tests/rag/ingestion/test_crawler_utils_hops.py -q` — new case passes, cap-exhaustion test still reaches the cap.

## Compatibility considerations
- Public result types (`Fetched`, `FetchFailed`) and the existing four refusal reasons are unchanged; only a new reason string and one early return appear. `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`'s refusal inventory is a dependent doc, owned by the seq 03 document of this Plan.

## Security considerations
- N/A: no trust-boundary change; the address policy and hop policy still run for every accepted hop.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_crawler_redirects.py tests/rag/ingestion/test_crawler_utils_hops.py -q` (Plan Validation plan row 1): new self-redirect test passes with 1 request, `FetchFailed`, self-redirect reason logged, nothing persisted; both files green including the cap-exhaustion test.
- `uv run python tools/run_validation_gates.py`, then the `rules/toolchain.md` section 7 sequence (`uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not integration and not production_paths_allowed and not repo_scan"`, `uv run coverage xml`, `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90`).

## Completion criteria
- A queued slashless URL answered with a trailing-slash `Location` produces exactly one HTTP request, one `FetchFailed`, a log line naming `self-redirect refused`, and no persisted crawl result (AC-1/AC-2); the existing hop-cap and refusal-reason tests stay green.

## Out of Scope
- `visited`/budget counter semantics (open ingestrev001 Plan); `MAX_REDIRECT_HOPS` value tuning; multi-URL (length > 1) redirect cycles; the conditional-header lookup-key mismatch (crawlrev002 Plan).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the self-redirect guard to the `fetch_html` hop loop | Completed | 20261222-215200 | 20261222-215300 | guard added at :178 after the None check, before _hop_policy; line refs :175-177/:178/:184/:347 and the em-dash docstring verified against current source; logger call emitted on one line (ruff format, line-length 88) as the procedure's snippet implies; correction recorded: Source issue is archived at issues/done/ (content identical to the cited revision ce4c9bee2aba), Traceability path updated. check_docstrings gate scope is module-level only, so the method docstring rewrite is a convention change, not gate-enforced |
| 2 | Add the companion regression test per Companion test files | Completed | 20261222-215300 | 20261222-215430 | test added after test_redirect_loop_refused_with_distinct_log with the class fixtures; caplog at WARNING per the class convention (the guard logs at error level); respx call pin asserted inside the mock block because the calls recorder clears at context exit; mutation check caught: removing the guard burns the hop budget and logs the cap message, test fails |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-215430 | 20261222-215744 | gates Pass; mypy Pass on http_fetcher.py; full filtered suite 20346 passed / 1 skipped; diff-cover 100% (3 lines, http_fetcher.py measurable); one unrelated failure under random ordering (tests/agent/test_orchestrator.py::TestTaskStatusPerTurnOutcome::test_cancellation_records_halted_and_propagates) passes in isolation and in the deterministic re-run - classified flaky, not this cycle |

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
- **Requirement ID**: `REQ-001` (cycle guard before hop policy), `REQ-002` (distinct self-redirect log reason)
- **Source issue**: `issues/done/20261221-045555_crawlrev001_trailing-slash-self-redirect.md` (archived after generation; content identical to the cited revision)
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261222-184029_crawlrev001_trailing-slash-self-redirect.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-194245
- **Related target files**: `scripts/rag/ingestion/http_fetcher.py`, `tests/rag/ingestion/test_crawler_redirects.py`
