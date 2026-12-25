## Goal
- Turn a page body-read error into `FetchFailed` and bound the `robots.txt` download.

## Priority
Medium

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: Retry policy for status errors.
- **Dependencies**: N/A: none

## Background
`HttpFetcher.fetch_html` documents `FetchFailed` for every refusal or failure; page bodies are bounded by `max_body_bytes`.

## Problem
- `HttpFetcher._read_body_within_limit` iterates `aiter_bytes()` outside any `except`. Reproduced: a body that raises `httpx.ReadTimeout` makes `fetch_html` raise; the streamed response is not closed and no retry happens.
- The error then surfaces in `CrawlOrchestrator._run_crawl_loop` as `Crawl task error: <text>` with no URL.
- `RobotsCache._request` uses `client.get`, which loads the whole body of an untrusted server into memory.

## Reason for Change
Operators cannot tell which page failed, and a hostile host can exhaust memory through robots.txt.

## Implementation Intent
Turn a body-read `httpx.HTTPError` into `FetchFailed` with the URL logged and the response closed. Read robots.txt through the same kind of bounded read, disallowing all when it is over the bound.

## Requirements
- `REQ-001`: An `httpx.HTTPError` during the page body read returns `FetchFailed`, logs the URL, and closes the response.
- `REQ-002`: `robots.txt` is read with a fixed 500 KiB bound (`ROBOTS_MAX_BYTES`); over the bound or a read error stores the disallow-all parser.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/ingestion/http_fetcher.py` | Modify `_final_result`; move the bounded read to a module function `read_body_within_limit`. | Read errors escape `fetch_html`; robots needs the same read. | REQ-001, REQ-002 / AC-1, AC-2 | `scripts/rag/ingestion/http_fetcher.py` `_read_body_within_limit`, `aiter_bytes()` outside `except` (checked in Step 2) | `tests/rag/ingestion/test_crawler_network_policy.py` | Verified |
| `scripts/rag/ingestion/robots.py` | Modify `_request` to stream with a bound. | `client.get` loads the whole body. | REQ-002 / AC-2 | `scripts/rag/ingestion/robots.py` `_request`, `client.get` (checked in Step 2) | `tests/rag/ingestion/test_robots.py` | Verified |
| `tests/rag/ingestion/test_crawler_network_policy.py` | Modify: add a body-read-error case. | Covers REQ-001. | REQ-001 / AC-1 | existing module (checked in Step 3) | itself | Verified |
| `tests/rag/ingestion/test_robots.py` | Modify: mock `send` instead of `get`; add bound and read-error cases. | The request call changes. | REQ-002 / AC-2 | `tests/rag/ingestion/test_robots.py` `client.get = AsyncMock` (checked in Step 3) | itself | Verified |
| `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` | Modify the Robots.txt Policy bullet. | State the bound. | REQ-002 / AC-2 | `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` "Robots.txt Policy" (checked in Step 3) | N/A | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/rag/ingestion/orchestrator.py` | Caller of both; no change. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): A body read error returns `FetchFailed` and logs the URL.
- `AC-2` (`REQ-002`): An oversized or unreadable `robots.txt` disallows the host without holding more than the bound.

## Tests
- `REQ-001`: A body read error returns `FetchFailed` and logs the URL.
- `REQ-002`: An oversized or unreadable `robots.txt` disallows the host without holding more than the bound.

## Documentation Impact
State the `robots.txt` bound in the crawler doc.

## Assumptions
- The batch owner instruction applies: an open question takes the recommended option.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/ingestion/http_fetcher.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/rag/ingestion/robots.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/rag/ingestion/test_crawler_network_policy.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/rag/ingestion/test_robots.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
- Task path: B (5 files).
- Decision (owner item): a fixed constant, not `max_body_bytes` (RFC 9309 asks for at least 500 KiB). Only a 200 body is read: the other statuses are decided by the status alone. No retry is added for read errors.

## Implementation steps
1. **Phase 1**
   - [ ] Change `scripts/rag/ingestion/http_fetcher.py`, `tests/rag/ingestion/test_crawler_network_policy.py` (REQ-001, REQ-002).
2. **Phase 2**
   - [ ] Change `scripts/rag/ingestion/robots.py`, `tests/rag/ingestion/test_robots.py` (REQ-002).
3. **Phase 3**
   - [ ] Change `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` (REQ-002).
4. **Phase 4**
   - [ ] Run the validation plan; hand off deployment to `skills/deploy/SKILL.md` after push (owner decides) (all requirements).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | `uv run pytest tests/rag -q` | pass | Not measured at plan time; the batch runs the full suite once |

## Risks
- **Risk**: A legitimate `robots.txt` above 500 KiB now disallows the host. → **Mitigation**: Fail-closed and logged with its own message; documented.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1 | Completed | 2026-12-25 | 2026-12-25 | |
| 2 | Phase 2 | Completed | 2026-12-25 | 2026-12-25 | |
| 3 | Phase 3 | Completed | 2026-12-25 | 2026-12-25 | |
| 4 | Phase 4 | Completed | 2026-12-25 | 2026-12-25 | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| 20261225-215404_01_scripts_rag_ingestion_http_fetcher.py.md | 1 | implementation-procedure | Completed | — | — |
| 20261225-215404_02_scripts_rag_ingestion_robots.py.md | 2 | implementation-procedure | Completed | — | — |
| 20261225-215404_05_docs_21_rag_rag_02_02_ingestion_pipeline-crawler.md.md | 3 | implementation-procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-211413_crawlbody001_contain-crawler-body-reads.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-215357
- **Evidence revision**: c42be874c5baca1ed53810fc1b6f6dd8e8c32453
- **Related target files**: `scripts/rag/ingestion/http_fetcher.py`, `scripts/rag/ingestion/robots.py`, `tests/rag/ingestion/test_crawler_network_policy.py`, `tests/rag/ingestion/test_robots.py`, `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/rag/ingestion/http_fetcher.py` | 1 | AC-1, AC-2 | `tests/rag/ingestion/test_crawler_network_policy.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/rag/ingestion/http_fetcher.py` | 1 | AC-1, AC-2 | `tests/rag/ingestion/test_crawler_network_policy.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/rag/ingestion/robots.py` | 2 | AC-2 | `tests/rag/ingestion/test_robots.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/rag/ingestion/test_crawler_network_policy.py` | 1 | AC-1 | `tests/rag/ingestion/test_crawler_network_policy.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/rag/ingestion/test_robots.py` | 2 | AC-2 | `tests/rag/ingestion/test_robots.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` | 3 | AC-2 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-215404 -->
