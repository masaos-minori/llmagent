## Goal
- Enforce `max_body_bytes` at download time: send the page request with `stream=True`, read the body against a running byte bound that aborts as soon as the total passes `max_body_bytes`, and close redirect/304/refused responses per hop without reading their bodies (REQ-001, REQ-002, REQ-003).

## Scope
**Release unit**: N/A: no release unit — Phase 1 lands only with its tests in the same validated change (Plan Release units).

## Assumptions
- Evidence freshness judgment: `check_evidence_freshness.py` exit 1 lists only the archived source issue and the crawlrev001/crawlrev002 Plans (this session's Step 4 updates); all code evidence rows are `unchanged` at revision ce4c9bee2aba. The `unchecked` citations were manually verified: `scripts/rag/ingestion/http_fetcher.py:206-222` (non-streaming `client.get` in `_request_with_retry`), `:325-339` (`_body_within_limit` post-buffer `len(response.content)` check), `:342-347` (`_redirect_target` header-only hop decision), `scripts/rag/ingestion/robots.py:154-158` (robots uses its own `client.get`, out of scope), `tests/rag/ingestion/test_crawler_network_policy.py:305` `:328` `:444` (body-bound pins), `tests/rag/ingestion/test_crawler_retry_boundary.py:63` (`test_retry_on_503_then_succeeds`), `docs/21_rag/rag_05_01-configuration-reference.md:35`.
- UNK-01 (non-blocking, the Issue's sizing `Needs confirmation`): proceed with the recommended streaming route per the Issue's AI Implementation Instruction and the Plan Design (pre-close-only cannot bound a lying or absent `Content-Length`). Caveat: if the owner vetoes the diff size before implementation, re-scope to the pre-close route plus a documented weaker guarantee.
- Sequencing (Plan `Depends on`): implement this document after `implementations/20261222-194245_01_scripts_rag_ingestion_http_fetcher.py.md` (crawlrev001, self-redirect guard) and `implementations/20261222-194921_01_scripts_rag_ingestion_http_fetcher.py.md` (crawlrev002, per-hop conditional lookup) — all three edit the `fetch_html` hop loop; their already-generated edits keep this document's diff symbol-anchored.
- Resource lifecycle invariant (Plan Design): `send(stream=True)` transfers body-stream ownership to the caller, so every acquired response closes on every path — retry attempt closes the error response before the next try, hop exits close redirect/304/refusal responses, the bounded reader closes at completion or abort.

## Design decisions
- Streaming route over pre-close-only: headers arrive before any body read with `stream=True`, and the hop loop already reads only headers for hop decisions, so the redirect loop is not complicated (Plan Design route decision).
- `_body_within_limit` becomes the async bounded reader (private method rename allowed: no test references the private helpers by name, Plan Design fallout check); its docstring states the enforcement point (Issue instruction).
- Public contract untouched: `Fetched`/`NotModified`/`FetchFailed`, the "refused body size" / "refused content type" / hop-refusal log reasons, `get_conditional_headers`, `_hop_policy`, `_redirect_target` semantics stay as-is (REQ-002).

## Alternatives considered
- Pre-close on a trusted `Content-Length` with the non-streaming request kept: rejected in the Plan — a lying or absent `Content-Length` cannot be bounded without an incremental read, failing AC-1. Recorded for traceability.

## Implementation
### Target file
`scripts/rag/ingestion/http_fetcher.py`

### Procedure
- `_request_with_retry` (`:206-222`): build the request (`client.build_request("GET", url, headers=req_headers, extensions=extensions)`) and send it with `await client.send(request, stream=True)`. Keep the retry posture: `is_error` / `raise_for_status` classification unchanged; before the next retry attempt and before raising out of the loop, `await response.aclose()` the error response; on a non-error response return the streaming response as today.
- Replace `_body_within_limit` (`:325-339`) with an async bounded read: first check the `Content-Length` header — over-cap or unparseable handling follows REQ-001/REQ-004 (over-cap closes the response before any body read and reports over-limit; unparseable falls through to the streamed count, keeping today's pin at `tests/rag/ingestion/test_crawler_network_policy.py:444` green) — then read incrementally (`response.aiter_bytes()`) accumulating a running total, aborting with an over-limit result and closing the response as soon as the total passes `max_body_bytes`; a body within the bound returns the assembled bytes for the parse path.
- `fetch_html` hop loop: after the content-type gate (headers only), consume the body through the bounded read; on any loop exit that does not read a body — redirect hop, 304 `NotModified`, refused content type, refused hop — `await response.aclose()` before continuing or returning (REQ-003).
- Docstrings: the fetch_html body-size sentence and the bounded reader's docstring state the download-time guarantee (abort once the running total passes the bound; over-cap `Content-Length` closes before body read).

### Method
- Close-before-continue on every stream-acquiring exit is the new invariant; httpx completes the read path with `await response.aread()` inside the bounded reader when the total stays within the bound.
- The bounded reader returns either the body bytes or an over-limit sentinel so the caller logs the existing "refused body size" reason unchanged (REQ-002) and returns `FetchFailed`.

### Details
- Keep the per-attempt retry log (`fetch failed (%s/%s)`) wording unchanged; only the response lifecycle lines are added.
- Unparseable `Content-Length` keeps falling back to the streamed count rather than trusting the header (existing pin semantics).

### Companion test files
- `tests/rag/ingestion/test_crawler_network_policy.py`
  - Procedure: beside the existing body-bound class (`test_oversized_body_refused_via_content_length` at `:305`, `test_lying_content_length_refused_by_read_length` at `:328`, `test_unparseable_content_length_falls_back_to_read_length` at `:444`), add streamed body-bound cases (new): a body far above `max_body_bytes` with a lying `Content-Length` and with an absent `Content-Length` each yield `FetchFailed` with the "refused body size" reason, one request issued (respx call count 1), and the abort observable at the stream-abort path (AC-1); keep the three existing pins green.
  - Validation: `uv run pytest tests/rag/ingestion/test_crawler_network_policy.py tests/rag/ingestion/test_crawler_retry_boundary.py tests/rag/ingestion/test_crawler_redirects.py -q` (Plan Validation plan row 1).

## Compatibility considerations
- No public signature changes (Path A private-method restructuring, Plan Design): existing call sites and pins compile unchanged.
- `test_crawler_retry_boundary.py` (`test_retry_on_503_then_succeeds` at `:63`) and the redirect pins in `tests/rag/ingestion/test_crawler_redirects.py` must stay green unmodified (AC-2/AC-3); the 304 pin in the freshness re-lookup sibling (crawlrev002's test) exercises the per-hop 304 close path added here.
- Deploy check: no `deploy.sh` change needed — the changed `scripts/` file is rsynced (Plan Phase 3).

## Security considerations
- The change is itself a memory-exposure fix: a lying or absent `Content-Length` can no longer drive the crawler process's memory before refusal (REQ-001). Closing unconsumed streams also prevents connection/stream leaks per hop.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_crawler_network_policy.py tests/rag/ingestion/test_crawler_retry_boundary.py tests/rag/ingestion/test_crawler_redirects.py -q`: new streamed cases pass (AC-1, AC-2); body/retry/redirect pins green (AC-2, AC-3).
- `uv run python tools/run_validation_gates.py`, then the `rules/toolchain.md` section 7 sequence with `diff-cover --fail-under=90` (baseline 97% TOTAL recorded in the Plan Design).

## Completion criteria
- Over-cap `Content-Length` closes before body read; lying/absent `Content-Length` with an oversized streamed body aborts at the running total with `FetchFailed` and the "refused body size" reason after exactly one request (AC-1, AC-2); redirect/304 responses close without body reads and the redirect/hop pins stay green (AC-3).

## Out of Scope
- `max_body_bytes` value tuning; content-type policy; robots body-size handling (`scripts/rag/ingestion/robots.py` own `client.get`); `visited`/budget counters (ingestrev001 Plan).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Streaming send and close-before-retry in `_request_with_retry` | Pending | — | — | Implement after the crawlrev001/002 sibling documents |
| 2 | Add the streamed body-bound companion tests | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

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
- **Requirement ID**: `REQ-001` (streaming send, bounded read, over-cap pre-close), `REQ-002` (retry posture and log reasons unchanged), `REQ-003` (hop-loop per-hop close), `REQ-004` (streamed body-bound tests, companion)
- **Source issue**: `issues/20261221-045558_crawlrev004_post-download-body-cap.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261222-190401_crawlrev004_post-download-body-cap.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-195804
- **Related target files**: `scripts/rag/ingestion/http_fetcher.py`, `tests/rag/ingestion/test_crawler_network_policy.py`
