## Goal
- Pass the orchestrator's session-bound conditional lookup into `fetch_html` as the `conditional_lookup` callable, keeping the pre-fetch lookup on the queue URL unchanged and opening no per-hop connection (REQ-002).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Evidence freshness judgment: shared with the sibling http_fetcher document of this Plan — the only freshness changes are workflow artifacts (archived issues, crawlrev001 Plan update); the code evidence at `scripts/rag/ingestion/orchestrator.py:246-256` `:250` was verified unchanged at revision ce4c9bee2aba.
- Cross-plan overlap judgment (`scripts/rag/ingestion/orchestrator.py` shared with the ingestrev001 Frozen Plan): compatible; ingestrev001 edits the crawl-session counter state (`scheduled` counter, `visited` adds), this document edits only the fetch call site's argument list at `:246-256` — no shared statement.

## Design decisions
- The callable is built once per URL at the existing call site and closes over `session.session_db`: with a session connection the lookup is `self._http_fetcher.get_conditional_headers(target, db=session.session_db)`; with no session connection (`session.session_db is None`, the branch at `:246-249` that already issues no pre-fetch lookup) the parameter stays None and no connection is opened (crawlrev006 ownership: one open/one close per session, pinned by `TestSessionConnectionLifecycle`).
- The pre-fetch `extra_headers` lookup on the queue URL keeps its current behavior (REQ-002); only the new keyword argument is added to the `fetch_html` call.

## Alternatives considered
- Passing the raw `session_db` handle into `fetch_html`: rejected — it would move lookup ownership into the fetcher, breaking the crawlrev006 ownership fix and the Plan's no-new-module-dependency constraint (import of the db helper across the ingestion boundary).

## Implementation
### Target file
`scripts/rag/ingestion/orchestrator.py`

### Procedure
- At the fetch call site (`:246-256`): when `session.session_db is not None`, build `conditional_lookup = lambda target: self._http_fetcher.get_conditional_headers(target, db=session.session_db)`; otherwise `conditional_lookup = None`.
- Add `conditional_lookup=conditional_lookup` to the `self._http_fetcher.fetch_html(...)` call (`:254-256`).
- Leave the pre-fetch `extra_headers` block (`:246-250`) and `final_url` handling (`:269`, persist under `final_url`) untouched.

### Method
- Local closure over the already-open session connection; no new imports, no connection lifecycle change. Assign the callable before the `fetch_html` call in the same statement block so the None branch is explicit.
- Correction (Step 3a): a lambda assignment violates ruff `E731`, which is selected by `[tool.ruff.lint] select = ["E", ...]`, so the callable is a local `def` inside the session-connection branch with `else: conditional_lookup = None`; the closure captures a narrowed local `db` because mypy does not keep the `session.session_db is not None` narrowing inside the function body. No `Callable` import is added, so the no-new-imports rule holds.

### Details
- Keep the existing comment explaining the no-session-connection branch; extend it by one clause noting the same None rule applies to the per-hop lookup.

## Compatibility considerations
- `fetch_html`'s new parameter is optional and defaults to None, so this call site change is the only production signature change and existing pins stay green (AC-2).
- Depends on the sibling document (`implementations/20261222-194921_01_scripts_rag_ingestion_http_fetcher.py.md`) landing first: the keyword does not exist until that edit lands.

## Security considerations
- N/A: no trust-boundary change; the lookup only reads validator columns already readable from the session connection.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_crawler_integration.py tests/rag/ingestion/test_crawler_redirects.py -q` (Plan Validation plan row 1): the two-run test passes through this call site; `TestSessionDbParameter` and `TestSessionConnectionLifecycle` stay green (one open/one close per session).
- `uv run python tools/run_validation_gates.py`, then the `rules/toolchain.md` section 7 sequence.

## Completion criteria
- Each crawl URL's `fetch_html` call carries a lookup bound to the session connection (or None without one), with no additional connection open/close in the crawl session (AC-2).

## Out of Scope
- Crawl-session counter state (ingestrev001 Plan); the persist-under-`final_url` behavior (ragrev012, landed); queue pre-fetch lookup semantics (unchanged).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Pass the session-bound `conditional_lookup` into the `fetch_html` call | Completed | — | 20261222-220600 | Land after the sibling http_fetcher document Changed files: scripts/rag/ingestion/orchestrator.py; sibling http_fetcher document landed first (keyword exists); lambda form corrected to a local def per ruff E731 call site now passes conditional_lookup=hop_lookup when session.session_db is not None, else None; comment extended with the same None rule for the per-hop lookup; implemented as a local def (ruff E731 correction recorded in Method), closure captures narrowed local db; the second fetch_html call site is untouched (optional parameter keeps it working) |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261222-223411 | ruff and mypy Pass on orchestrator.py; targeted pair 53 passed, TestSessionDbParameter + TestSessionConnectionLifecycle 8 passed (one open/one close per session, no new connection); diff-cover and the mutation check for the closure body are run in cycle 5 with the sibling test document that covers them validated as one crawlrev002 pass in the test cycle: ruff and mypy Pass, pins green, full filtered suite and diff-cover Pass; the mutation check for the closure body (wiring bypassed) was caught by the sibling test |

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
- **Requirement ID**: `REQ-002` (session-bound lookup, no per-hop connection)
- **Source issue**: `issues/20261221-045556_crawlrev002_conditional-lookup-final-url.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261222-185256_crawlrev002_conditional-lookup-final-url.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-194921
- **Related target files**: `scripts/rag/ingestion/orchestrator.py`, `scripts/rag/ingestion/http_fetcher.py`
