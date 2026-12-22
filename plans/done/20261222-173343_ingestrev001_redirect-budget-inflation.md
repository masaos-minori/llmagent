# Plan: Count scheduled fetches in a dedicated counter instead of the visited set

## Goal
- Separate URL dedup from schedule counting in the crawl session: a dedicated `scheduled` counter owns the `max_scheduled` bound, `visited` holds only normalized URLs, and the scheduling-budget log reports schedule points, restoring the documented `2 * max_pages` headroom semantics.

## Priority
Medium

## Scope
- **In-Scope**: dedicated schedule-point counter in the crawl session state; normalized-only `visited` add at the persist point; a redirect-heavy budget test; a characterization test pinning hop-target dedup.
- **Out-of-Scope**: redirect trust policy (ragrev012 settled); crawler module internals owned by the crawler pass; `max_pages` value tuning (Issue Out of Scope).
- **Dependencies**: `raging009` (landed, commit `f127f0a027a63b51d9e2b2899cb6753bebef24b2`) — the budget semantics this restores; `ragrev012` (landed, commit `91a8077394d30807b4eb1b89e9e5f5d4731c`; archived issue) — the path that re-introduced the counter channel. Both closed, no `Depends on` bullet.

## Background
- `scripts/rag/ingestion/orchestrator.py`: the `max_scheduled` bound is read as `len(session.visited)` at both crawl-loop sites (`:160` loop check, `:214` drain check); scheduling adds `session.visited.add(url)` (`:212-216`) where `url` is a `normalize_url(...)` result (`scripts/rag/ingestion/crawler_utils.py:138` (`normalize_url`)), and after a successful persist `_process_crawl_url_async` adds `session.visited.add(final_url)` again (`:299`). `max_scheduled` is `self._max_pages * SCHEDULED_BUDGET_MULTIPLIER` (`:137`, `SCHEDULED_BUDGET_MULTIPLIER = 2` `:33`).
- Docs state the headroom as `2 * max_pages` scheduled URLs: `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:48`, `docs/21_rag/rag_05_01-configuration-reference.md:36` (checked in Step 2).
- `raging009` fixed the persisted-vs-scheduled conflation for non-persisted fetches; `ragrev012` re-introduced a second channel into the same counter via the same-host-redirect follow path tested by `tests/rag/ingestion/test_crawler_redirects.py:226` (`test_same_host_upgrade_followed_and_persisted_under_final_url`) (confirmed, checked in Step 2).

## Problem
- On redirect-heavy sites one scheduled page consumes two budget entries on any redirect hop (schedule-point add plus the post-persist final_url add), so the crawl can stop while persisted < max_pages and the `BFS stop` line (`scripts/rag/ingestion/orchestrator.py:179`) (`scheduled`) over-reports schedule points.
- Adversarial correction (Step 2): the Issue's sub-claim that the un-normalized persist-point entry can fail to dedup the same URL seen later as a link does not reproduce on the current source — every `Fetched.final_url` that reaches the persist point is already in normalized form (redirect targets pass `scripts/rag/ingestion/http_fetcher.py:347` (`resolve_redirect_target`), fragment-strip plus trailing-slash strip, equal to `normalize_url` output; non-redirect fetches return the queue URL, normalized at enqueue). The behavioral defect is limited to the double count; the normalized add remains as the explicit contract pinning this invariant.

## Reason for Change
- raging009's settled decision is that scheduling budget counts schedule points; the redirect channel violates it. Separating dedup from counting restores the documented budget semantics.

## Implementation Intent
- Add a dedicated `scheduled` counter incremented only at the schedule point and use it for the `max_scheduled` bound; keep `visited` purely for dedup and add `normalize_url(final_url)` (not the raw value) at the persist point so the entry matches future queue entries.

## Requirements
- `REQ-001`: The `max_scheduled` bound reads a dedicated schedule-point counter on `_CrawlBudget`, incremented only in `_drain_queue_to_tasks`; both bound sites (`scripts/rag/ingestion/orchestrator.py:160`, `scripts/rag/ingestion/orchestrator.py:214`) and the `scheduling budget reached` (`:162`) and `BFS stop` (`:179`) log figures report that counter, not `len(session.visited)`.
- `REQ-002`: `visited` receives only `normalize_url(...)` results; the persist-point add becomes `visited.add(normalize_url(final_url))` (`scripts/rag/ingestion/orchestrator.py:299`) — a contract clarification, behavior-neutral on the current source.
- `REQ-003`: A redirect-heavy budget test asserts both the persisted count (`persisted == max_pages` still reachable) and the reported scheduled count (equals the number of schedule points); a characterization test in `tests/rag/ingestion/test_crawler_redirects.py` pins that a hop target re-discovered as a link is not fetched a second time.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/ingestion/orchestrator.py` | Modify: add the `scheduled` counter to `_CrawlBudget`, increment it only at the drain scheduling point, read it at both bound sites and both log lines; normalize the persist-point `visited` add | The bound and the reported figure must count schedule points, not `visited` entries | REQ-001, REQ-002; AC-1, AC-2, AC-3 | `scripts/rag/ingestion/orchestrator.py:160` `:179` `:212-216` `:299` (`visited` double channel); `scripts/rag/ingestion/crawler_utils.py:138` (`normalize_url`) (checked in Step 2) | `tests/rag/ingestion/test_crawler_integration.py`, `tests/rag/ingestion/test_crawler_redirects.py` | Verified |
| `tests/rag/ingestion/test_crawler_integration.py` | Modify: add the redirect-heavy budget test asserting `persisted == max_pages` and that the reported scheduled count equals the schedule points | Required Changes item 3; the budget test class lives here (`:209`) | REQ-003; AC-1, AC-2 | `tests/rag/ingestion/test_crawler_integration.py:209` (`raging009` budget class), `:345` (`len(respx.calls) <= 2 * max_pages`), `:350` (warning assertion) (checked in Step 3) | itself | Verified |
| `tests/rag/ingestion/test_crawler_redirects.py` | Modify: add the characterization assertion that a hop target re-discovered as a link is deduped in normalized form | Pins the REQ-002 invariant on the redirect path; the existing named test stays as-is per the Constraint | REQ-002, REQ-003; AC-3 | `tests/rag/ingestion/test_crawler_redirects.py:226` (`test_same_host_upgrade_followed_and_persisted_under_final_url`) exists; no existing dedup assertion on the hop path (checked in Step 3) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/rag/ingestion/http_fetcher.py` | `Fetched.final_url` origin and `_redirect_target` (`:347`) normalize hop targets; establishes that the persist-point entry form already matches `normalize_url` output | REQ-002; `scripts/rag/ingestion/orchestrator.py` |
| `tests/rag/ingestion/test_crawler_retry_boundary.py` | Pinned-count tests that read the same budget (`:174` exact call count, `:187` scheduling bound); must stay green without edit | REQ-001; `scripts/rag/ingestion/orchestrator.py` |

## Acceptance Criteria
- AC-1 (REQ-003): on a redirect-heavy site the crawl reaches `persisted == max_pages` without a premature scheduling stop.
- AC-2 (REQ-003): the `BFS stop: scheduled` figure equals the number of schedule points (the dedicated counter), not `len(visited)`.
- AC-3 (REQ-002): a hop target re-discovered as a link is not fetched a second time (dedup entry in normalized form, pinned by the characterization test).
- AC-4 (REQ-001): the existing budget tests (`tests/rag/ingestion/test_crawler_integration.py:348` (`respx.calls`), `tests/rag/ingestion/test_crawler_retry_boundary.py:177` (`respx.calls`), `:187`) pass unchanged; no redirect hop exists in their scenarios, so the counter equals the dedup set there.

## Tests
- Targeted pytest on `tests/rag/ingestion/test_crawler_integration.py` (REQ-003 new budget test, AC-1, AC-2) and `tests/rag/ingestion/test_crawler_redirects.py` (REQ-002 characterization test, AC-3). No full-suite run (Issue Testing Expectations).
- Existing redirect and budget tests must stay green unmodified (Constraints; AC-4).

## Documentation Impact
- N/A: no documentation file requires modification. `docs/21_rag/` (RAG crawler docs per `docs/00_index.md` task mapping) wording already describes `2 * max_pages` scheduled fetches as schedule points (`docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:48`, `docs/21_rag/rag_05_01-configuration-reference.md:36`), which the counter makes exactly true; expected to stay accurate as written (checked in Step 2).

## Assumptions
- The dedicated counter lives on `_CrawlBudget` (the Issue allows `_CrawlSession` or `_CrawlBudget`); chosen because `max_scheduled` is read from the same dataclass and the existing `_CrawlSession` docstring (`scripts/rag/ingestion/orchestrator.py:50-56`) already describes budget counters.
- The `normalize_url(final_url)` add is behavior-neutral on the current source (see Problem, adversarial correction); it is kept as the explicit contract required by the Issue.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Operational magnitude in this deployment (share of redirect chains in crawl logs) | No crawl-log measurement exists | Owner measurement or crawl-log inspection; frequency only — the defect mechanism is confirmed | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/ingestion/orchestrator.py` | Modify | Low (private crawl state; single importer `scripts/rag/ingestion/crawler.py:33` imports `CrawlOrchestrator`; `visited` read nowhere else, checked in Step 3) | N/A (Path A) | N/A (Path A) | not applicable (rsynced) |
| `tests/rag/ingestion/test_crawler_integration.py` | Modify | Low | N/A (Path A) | N/A (Path A) | not applicable (rsynced) |
| `tests/rag/ingestion/test_crawler_redirects.py` | Modify | Low | N/A (Path A) | N/A (Path A) | not applicable (rsynced) |

## Design
- Consumer scan: `not affected` — no shared constant, public API, schema, or removed/renamed symbol; `visited` and the new counter are read only inside `scripts/rag/ingestion/orchestrator.py` (`rg` in Step 3), and no test constructs `_CrawlSession` directly (`rg "tests/rag/ingestion/"` for `_CrawlSession(` found none).
- Predictable fallout check: module size `scripts/rag/ingestion/orchestrator.py` 13,971 B < 32,768 B gate (`rules/tool-gates.md` `check_module_size.py`), no split row. Pinned counts: `tests/rag/ingestion/test_crawler_integration.py:348` (`respx.calls`), `tests/rag/ingestion/test_crawler_retry_boundary.py:177` (`respx.calls`), `:187` scheduling bound — no redirect hop in their scenarios so the counter equals the dedup set size and the assertions stay valid, `not affected` (checked in Step 3). No covered instruction file gains text (Documentation Impact N/A); no tool inventory or generated-block change.
- Validation quality baseline (Step 5): tree clean against `master`, so `diff-cover` measures no changed lines before implementation. Filtered suite baseline recorded 2026-12-22 at `bca66ea45e6a86bf778ce7e25ca0e09eba59a6ac`: 1 failed (flaky, `tests/integration/test_session_sqlite.py::test_b04_concurrent_writes_no_corruption` passed on single re-run), 20291 passed, 1 skipped; overall `scripts/` coverage 97.08%. The 90% diff-coverage threshold applies to this Plan's changed `scripts/` lines.
- Log lines report the counter: `scheduling budget reached` (`scripts/rag/ingestion/orchestrator.py:162`) and `BFS stop` (`:179`) switch from `len(session.visited)` to the counter; log-text assertions in tests (`tests/rag/ingestion/test_crawler_integration.py:350`) pin only the line presence, not the figure, so they stay green.

## Implementation steps
1. **Phase 1: Counter and normalized persist-point add**
   - [ ] Add `scheduled` to `_CrawlBudget`, increment it only at the scheduling point in `_drain_queue_to_tasks`, read the `max_scheduled` bound at `scripts/rag/ingestion/orchestrator.py:160` and `:214`, and report it in the `scheduling budget reached` (`:162`) and `BFS stop` (`:179` figures) lines (REQ-001; `scripts/rag/ingestion/orchestrator.py`).
   - [ ] Change the persist-point add to `visited.add(normalize_url(final_url))` (REQ-002; `scripts/rag/ingestion/orchestrator.py`).
2. **Phase 2: Tests**
   - [ ] Add the redirect-heavy budget test asserting `persisted == max_pages` and the reported scheduled count equal to schedule points (REQ-003; AC-1, AC-2; `tests/rag/ingestion/test_crawler_integration.py`).
   - [ ] Add the characterization test pinning hop-target dedup in normalized form (REQ-002; AC-3; `tests/rag/ingestion/test_crawler_redirects.py`).
3. **Phase 3: Deployment & Verification**
   - [ ] Run targeted pytest on `tests/rag/ingestion/test_crawler_integration.py` and `tests/rag/ingestion/test_crawler_redirects.py`, `uv run python tools/run_validation_gates.py`, and the `rules/toolchain.md` section 7 diff-cover sequence with `--fail-under=90` on changed `scripts/` lines (REQ-001, REQ-002, REQ-003; `scripts/rag/ingestion/orchestrator.py`, `tests/rag/ingestion/test_crawler_integration.py`, `tests/rag/ingestion/test_crawler_redirects.py`).
   - [ ] Hand off to `skills/deploy/SKILL.md`: the change is committed and pushed first, and deploying is the user's decision (approval gate); required because a `scripts/` file changes (REQ-001, REQ-002; `scripts/rag/ingestion/orchestrator.py`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/orchestrator.py` | Unit (existing budget and redirect tests, no full suite) | `uv run pytest tests/rag/ingestion/test_crawler_integration.py tests/rag/ingestion/test_crawler_redirects.py`; `uv run python tools/run_validation_gates.py` | Existing tests green unchanged (AC-4); ruff/mypy clean; diff-cover ≥ 90 on changed `scripts/` lines |
| `tests/rag/ingestion/test_crawler_integration.py` | Integration-style respx test, new | same pytest run above | AC-1, AC-2 pass |
| `tests/rag/ingestion/test_crawler_redirects.py` | Integration-style respx test, new | same pytest run above | AC-3 pass; existing named test unchanged and green |

## Risks
- **Risk**: a scenario with redirect hops in the pinned call-count tests could shift the exact counts (`tests/rag/ingestion/test_crawler_retry_boundary.py:177` (`respx.calls`)) → **Mitigation**: verified in Step 3 that those scenarios contain no redirect hop, so the counter equals the dedup set size; targeted run at the gate confirms.
- **Risk**: the `BFS stop` figure change alters operator-facing log semantics → **Mitigation**: AC-2 defines the new semantics (schedule points); the figure becomes correct rather than over-reported, matching the docs.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: Counter and normalized persist-point add (`scripts/rag/ingestion/orchestrator.py`) | Completed | — | 20261223-073542 |  |
| 2 | Phase 2: Tests (`tests/rag/ingestion/test_crawler_integration.py`, `tests/rag/ingestion/test_crawler_redirects.py`) | Completed | — | 20261223-073542 |  |
| 3 | Phase 3: Deployment & Verification | In Progress | — | — |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261222-201825_01_scripts_rag_ingestion_orchestrator.py.md | 1,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261221-043850_ingestrev001_redirect-budget-inflation.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261222-173343
- **Evidence revision**: bca66ea45e6a86bf778ce7e25ca0e09eba59a6ac
- **Related target files**: `scripts/rag/ingestion/orchestrator.py`, `tests/rag/ingestion/test_crawler_integration.py`, `tests/rag/ingestion/test_crawler_redirects.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes item 1; bound sites confirmed in Step 2 (`scripts/rag/ingestion/orchestrator.py:160` and `:214`) | `scripts/rag/ingestion/orchestrator.py` | 1, 3 | AC-2, AC-4 | Validation plan row 1 | Confirmed by repository evidence |
| REQ-002 | Required Changes item 2; Problem adversarial correction (Step 2) | `scripts/rag/ingestion/orchestrator.py` | 1, 3 | AC-3, AC-4 | Validation plan row 1 | Confirmed by repository evidence |
| REQ-003 | Required Changes item 3; Acceptance Criteria | `tests/rag/ingestion/test_crawler_integration.py` | 2, 3 | AC-1, AC-2 | Validation plan row 2 | Explicit in issue |
| REQ-002 | Testing Expectations; Step 3 finding: no existing dedup assertion on the hop path | `tests/rag/ingestion/test_crawler_redirects.py` | 2, 3 | AC-3 | Validation plan row 3 | Derived from confirmed evidence |
| REQ-003 | Testing Expectations (targeted pytest on the two test files) | `tests/rag/ingestion/test_crawler_redirects.py` | 2, 3 | AC-3 | Validation plan row 3 | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261222-201825 -->
