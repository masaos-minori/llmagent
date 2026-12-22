# Implementation procedure: scripts/rag/ingestion/orchestrator.py

## Goal
- Give the crawl session a dedicated `scheduled` counter that owns the `max_scheduled` bound and the schedule-point log figures, and normalize the persist-point `visited` add, so `visited` counts only normalized URLs and the documented `2 * max_pages` headroom semantics (raging009) hold on redirect-heavy crawls (REQ-001, REQ-002).

## Scope
**Release unit**: N/A: no release unit (Plan Release units).

## Assumptions
- Evidence freshness judgment: `check_evidence_freshness.py` exit 0 (14 evidence rows `unchanged` at revision bca66ea45e6a). The 5 `unchecked` citations were manually verified: `scripts/rag/ingestion/orchestrator.py:160-166` (`len(session.visited) >= max_scheduled` bound and the `scheduling budget reached` log), `:177-181` (`BFS stop: scheduled=%d` line), `:210-218` (`_drain_queue_to_tasks` visited-check/add), `:299` (persist-point `session.visited.add(final_url)`), `tests/rag/ingestion/test_crawler_integration.py:348-350` (`len(respx.calls) <= 2 * max_pages` and the `scheduling budget reached` assertion), `tests/rag/ingestion/test_crawler_redirects.py:226` (`test_same_host_upgrade_followed_and_persisted_under_final_url` exists).
- UNK-01 (non-blocking, operational magnitude): no crawl-log measurement of redirect-chain share exists; frequency only — the counter-channel defect is confirmed in code (visited receives both scheduling adds and persist-point `final_url` adds). Proceed; no per-document caveat beyond this note.
- `normalize_url` (`scripts/rag/ingestion/crawler_utils.py:136-142`, strip fragment and trailing slash) is already imported in `orchestrator.py` (`:21`); the queue is fed normalized URLs (`:146` seeds `normalize_url(start_url)`), so the normalized persist-point add is the piece that keeps hop targets deduped.

## Design decisions
- Dedicated counter, not a `visited` redefinition: the bound and both log lines switch to `session.budget.scheduled`; `visited` keeps its dedup role only (Plan Design). The two bound sites and the two log lines keep their existing wording — only the counted value changes (the pins at `tests/rag/ingestion/test_crawler_integration.py:350` match log text, not the number).
- Increment point is exactly the drain scheduling point (`_drain_queue_to_tasks`, beside the scheduling `visited.add`), so every URL that gets a crawl task counts once and nothing else (start URL included: `crawl_site` seeds it through the queue, `:146`).
- Persist-point add becomes `visited.add(normalize_url(final_url))`: the queue holds normalized entries, so a hop target that differs only by trailing slash or fragment is deduped; a raw `final_url` add is the re-introduced channel (ragrev012 path) that inflated `visited` past the schedule bound.

## Alternatives considered
- Counting `len(visited)` at the bound and normalizing only the add: rejected — `visited` would still receive the (fewer, but real) scheduling adds and persist adds through two channels, so the reported `scheduled=` figure would keep overcounting schedule points (REQ-001 separates the channels).

## Implementation
### Target file
`scripts/rag/ingestion/orchestrator.py`

### Procedure
- `_CrawlBudget` (`:40-42`): add `scheduled: int = 0` beside `persisted`, `max_persist`, `max_scheduled`.
- `_drain_queue_to_tasks` (`:210-218`): beside `session.visited.add(url)`, increment `session.budget.scheduled += 1` (the only increment site); replace the bound test `if len(session.visited) >= session.budget.max_scheduled:` with `if session.budget.scheduled >= session.budget.max_scheduled:`.
- Loop bound site (`:160`): same replacement — compare `session.budget.scheduled` against `session.budget.max_scheduled`; the `scheduling budget reached: scheduled=%d max_pages=%d` warning (`:161-165`) reports `session.budget.scheduled` instead of `len(session.visited)`.
- `BFS stop` line (`:177-181`): report `session.budget.scheduled` for the `scheduled=%d` figure; `persisted=%d`/`max_pages=%d` unchanged.
- Persist point (`:299`): `session.visited.add(final_url)` becomes `session.visited.add(normalize_url(final_url))`.
- `_CrawlSession` docstring (`:45-56`): extend the budget sentence to name `budget.scheduled` as the schedule-point counter behind `budget.max_scheduled`, and state `visited` holds normalized URLs only (dedup role).

### Method
- Counter discipline: increment in exactly one helper (drain), reads in three sites (two bounds, two log lines share the value). No change to the `if url in session.visited: continue` dedup check or the queue normalization (`:146`).
- The docstring's concurrency note ("budget counter is incremented by one helper at a time") stays accurate: `scheduled` follows the same single-helper discipline as `persisted`.

### Details
- Log wording stays byte-identical ("scheduling budget reached: scheduled=%d max_pages=%d", "BFS stop: scheduled=%d persisted=%d max_pages=%d"); only the substituted value changes (test text pins at `test_crawler_integration.py:350` keep passing).
- `max_scheduled` construction (`:137`, `max_pages * SCHEDULED_BUDGET_MULTIPLIER`) is untouched; the fix restores the multiplier's headroom semantics on the right counter.

### Companion test files
- `tests/rag/ingestion/test_crawler_integration.py`
  - Procedure: in `TestMaxPagesBoundaryCondition` (`:209`, raging009 budget class), add the redirect-heavy budget test (new): a start page schedules `max_pages` distinct URLs where each scheduled URL 302-redirects to its own fresh final page (persisted final URL differs from the scheduled URL), with persist-length-neutral pages built by the class's `_page` helper; assert `persisted == max_pages` (persist count from the crawler's summary/`budget.persisted` observation the class already uses) and that the reported scheduled figure equals the schedule points (BFS stop `scheduled=` value equals scheduled task count, parsed from caplog at `logger="rag.ingestion.orchestrator"`); keep the existing `len(respx.calls) <= 2 * mock_config["max_pages"]` posture (`:348`) so the 2x headroom is proven on a redirect-heavy crawl (AC-1, AC-2).
  - Validation: `uv run pytest tests/rag/ingestion/test_crawler_integration.py tests/rag/ingestion/test_crawler_redirects.py -q` (Plan Phase 3).
- `tests/rag/ingestion/test_crawler_redirects.py`
  - Procedure: keep `test_same_host_upgrade_followed_and_persisted_under_final_url` (`:226`) as-is per the row Constraint; add a new characterization test in the same class (new): the redirect hop lands on `/landing/` (trailing slash), the start page also links `/landing` (and a `/landing#frag` variant), and the test asserts exactly one GET of the landing path across the crawl — the normalized persist-point add dedups the re-discovered hop target (REQ-002, AC-3). Normalize-variant choice is pinned to `normalize_url`'s documented forms (trailing slash, fragment).
  - Validation: same targeted pytest command as above.

## Compatibility considerations
- No public signature changes; `_CrawlBudget` is private (Path A internal restructuring). `SCHEDULED_BUDGET_MULTIPLIER` and `max_scheduled` construction unchanged.
- Existing pins that must stay green unmodified: `TestMaxPagesBoundaryCondition` budget tests (`test_crawler_integration.py:209-350`), the redirect pins in `test_crawler_redirects.py`, and `test_crawler_retry_boundary.py` (`:177` respx-call pin verified `at`).
- Deploy check: a `scripts/` file changes; the hand-off per Plan Phase 3 is `skills/deploy/SKILL.md` after commit+push — deploying is the user's decision (approval gate).

## Security considerations
- None beyond correctness: the schedule bound is what caps fetch fan-out; keeping it on schedule points preserves the crawl's DoS-self-protection semantics.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_crawler_integration.py tests/rag/ingestion/test_crawler_redirects.py -q` (Plan Phase 3): new tests pass (AC-1, AC-2, AC-3); existing budget/redirect pins green.
- `uv run python tools/run_validation_gates.py`, then the `rules/toolchain.md` section 7 sequence with `diff-cover --fail-under=90` on changed `scripts/` lines.

## Completion criteria
- `persisted == max_pages` on the redirect-heavy test and the reported scheduled figure equals schedule points (AC-1, AC-2); the hop-target dedup test fetches the landing path exactly once (AC-3); the two bound sites read `budget.scheduled` and no bound or log line reads `len(session.visited)`.

## Out of Scope
- Redirect trust policy (ragrev012, landed); crawler module internals owned by the crawler pass; `max_pages` value tuning (Issue Out of Scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the `scheduled` counter, switch bound sites and log figures | Completed | 20261223-073539 | 20261223-073539 | Added the scheduled counter to _CrawlBudget; both bound sites and both log figures now read budget.scheduled; increment only in _drain_queue_to_tasks |
| 2 | Normalize the persist-point `visited` add and update the session docstring | Completed | 20261223-073539 | 20261223-073539 | Persist point adds normalize_url(final_url); _CrawlSession docstring names the schedule-point counter and the normalized-only visited role |
| 3 | Add the companion redirect-heavy budget test and the dedup characterization test | Completed | 20261223-073539 | 20261223-073539 | test_crawler_integration.py: redirect-heavy budget test (BFS stop scheduled=3 persisted=3 max_pages=3, persisted == max_pages, calls within 2 * max_pages); test_crawler_redirects.py: variant-dedup characterization test (landing fetched exactly once). Adaptation: the redirect test drives the hop from a linked page because a redirecting start page exposes no links, and the hop resolver already normalizes final URLs (trailing-slash and fragment forms), so the dedup pins the canonical add |
| 4 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-073539 | 20261223-073539 | Targeted pytest 72 passed (integration/redirects/retry_boundary); ruff check/format pass; mypy clean on orchestrator.py; batch full suite re-run before commit. Deploy hand-off stays with the user approval gate |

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
- **Requirement ID**: `REQ-001` (dedicated scheduled counter at bound and log sites), `REQ-002` (normalized-only visited add), `REQ-003` (budget and dedup tests, companions)
- **Source issue**: `issues/done/20261221-043850_ingestrev001_redirect-budget-inflation.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261222-173343_ingestrev001_redirect-budget-inflation.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-201825
- **Related target files**: `scripts/rag/ingestion/orchestrator.py`, `tests/rag/ingestion/test_crawler_integration.py`, `tests/rag/ingestion/test_crawler_redirects.py`
