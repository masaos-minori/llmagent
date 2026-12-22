# Plan: Test and document the stale-skip artifact disposition

## Goal
- Pin the stale-abort artifact disposition with a test (destination, journal status, summary counters) and state it in the routing documentation, closing the unverified acceptance criterion left open by the ragrev016 plan.

## Priority
Low

## Scope
- **In-Scope**: the missing AC-3 test in `tests/rag/ingestion/test_ingester.py`; the stale-skip disposition sentence in `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`; the side action closing the ragrev016 plan's Execution Status rows when the test lands.
- **Out-of-Scope**: the distinct-`RoutingStatus` route (owner decision; the recommended option, recorded in Assumptions, is the document-only route, so no production code changes); stale-guard semantics (settled, Issue Out of Scope); `rag_02_06` (DB-level statement already exists).
- **Dependencies**: the ragrev016 plan as REQ-003/AC-3 origin (closed, landed at the code level; only its Execution Status record is open). No `Depends on` bullet: the test closes that plan's open record, the plan does not wait for another plan. The sequencing note for the compatible overlap named in Risks names the other Plan by id only.

## Background
- On the stale-abort path, `scripts/rag/ingestion/ingester.py` `commit_url_group` routes `prepared_paths` before returning regardless of the commit outcome: `scripts/rag/ingestion/ingester.py:551` (`_record_routing`); `scripts/rag/ingestion/ingester.py:152` (`exit_code`) returns 0 because the skipped group is not counted as a failure; `scripts/rag/ingestion/ingester.py:71` (`skip`) produces the plain skip result the `scripts/rag/ingestion/ingester.py:468` (`aborted_stale`) branch returns.
- The tests pin only the other sides: `tests/rag/ingestion/test_ingestion_freshness.py:581` (`test_stale_http_commit_skips_replacement`) asserts the commit-level tuple and row state with no artifact assertion (the freshness module has no journal assertion); `tests/rag/ingestion/test_ingester.py:1777` (`test_ingest_all_ingests_only_the_active_generation`) pins the selection-side rule (the stale generation stays in `chunk/`).
- The ragrev016 plan's AC-3 (`plans/done/20261108-170725_ragrev016_stale-recrawl-replaces-content.md:60` (`skip`)) already required this test through its `tests/rag/ingestion/test_ingester.py` target row (`plans/done/20261108-170725_ragrev016_stale-recrawl-replaces-content.md:46` (`ingest_url_group`)): "skip-routing test with a stale payload"; it was never landed — the Step 2 scan finds no stale test in that module. Its Execution Status table reads In Progress/Pending (`plans/done/20261108-170725_ragrev016_stale-recrawl-replaces-content.md:140` (`Phase`)).
- `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md:120` (`statuses`) lists the routing statuses without naming the stale-skip case; the routing section never uses the word stale (checked in Step 2).

## Problem
- An operator auditing `registered/` against the DB cannot distinguish stale-skip artifacts from genuinely ingested ones, and the frozen plan's AC-3 remains unverified.

## Reason for Change
- An acceptance criterion of a frozen plan is unverified, and operator-visible artifact behavior should be documented where operators read routing semantics.

## Implementation Intent
- Add the missing AC-3 test in `tests/rag/ingestion/test_ingester.py`, pinning the destination, journal status, and summary counters for the stale-abort path, and document the disposition next to the routing status list in `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`. The distinct-`RoutingStatus` route is not taken; the recommended option (document-only) proceeds per the memo1 policy.

## Requirements
- `REQ-001`: a test drives `ingest_url_group` through the stale-abort branch (the commit outcome stubbed as `aborted_stale`, the real `route()` kept via the existing `_route_capture` fixture pattern, `tests/rag/ingestion/test_ingester.py:219` (`_route_capture`)) and asserts: chunk files land in `registered/`, the `journal.jsonl` entry records status `moved`, the summary reports the group as skipped (`n_success=0`, `n_failed=0`, `skipped=True`) with exit code 0.
- `REQ-002`: `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` names the stale-skip disposition next to the routing status list: a stale-aborted group's files still route to `registered/` with status `moved` while the group reports a plain skip; the artifact is not evidence of inserted chunks.
- `REQ-003`: when the REQ-001 test lands, the ragrev016 plan's Execution Status rows are closed (side action per the Issue Constraint).

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/rag/ingestion/test_ingester.py` | Add: stale-skip artifact test (destination, journal status, summary counters, exit code) | The unverified ragrev016 AC-3; the module already carries the route-capture and journal-pin fixtures, and the Issue names it first of the two allowed homes | REQ-001; AC-1 | `tests/rag/ingestion/test_ingester.py:204` (`_journal_reasons`), `:219` (`_route_capture`), `:1777` (`test_ingest_all_ingests_only_the_active_generation`) pins only the selection side (checked in Step 2) | itself | Verified |
| `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` | Modify: name the stale-skip disposition in the routing status section | Issue Documentation Impact; operators read routing semantics here | REQ-002; AC-2 | `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md:120` (`statuses`) lists statuses, no stale-skip case named (checked in Step 2) | N/A: no test for docs prose | Verified |
| `plans/done/20261108-170725_ragrev016_stale-recrawl-replaces-content.md` | Modify: close the Execution Status rows as the side action of landing the test | Issue Constraint: closing the record is a side action | REQ-003; AC-3 | `plans/done/20261108-170725_ragrev016_stale-recrawl-replaces-content.md:140` (`Phase`) rows, AC-3 at `:60` (`skip`) (checked in Step 2) | N/A: no test for plan records | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/rag/ingestion/transaction_commit.py` | `CommitResult.aborted_stale` contract the test stubs | REQ-001 |
| `tests/rag/ingestion/test_ingestion_freshness.py` | The existing stale-commit test the new test complements without duplication | REQ-001 |

## Acceptance Criteria
- AC-1 (REQ-001): the new test pins destination `registered/`, journal status `moved`, skipped counters, and exit code 0 for the stale-abort path.
- AC-2 (REQ-002): `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` names the stale-skip disposition.
- AC-3 (REQ-003): the ragrev016 plan's Execution Status rows read Done with the test cited.

## Tests
- Targeted pytest on `tests/rag/ingestion/test_ingester.py` and `tests/rag/ingestion/test_ingestion_freshness.py` (Issue Testing Expectations; the freshness module stays green unmodified). No full-suite run.

## Documentation Impact
- `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` gains the stale-skip disposition sentence (task mapping: RAG pipeline spec, `docs/00_index.md`); driven by REQ-002.

## Assumptions
- Step 8b overlap judgment: compatible. The open plan 20261222-175438_ingestrev002_free-text-failure-reasons updates text-pinned assertions in `tests/rag/ingestion/test_ingester.py` and the reason-vocabulary section of `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`; this Plan adds a new test function and one sentence in the status section, so the two designs do not contradict on either file.
- Owner decision recorded per the memo1 policy with the recommended option: the document-only route (no distinct `RoutingStatus` value). Rationale: the Issue's own AI instruction defaults to test-plus-docs and requires an explicit owner decision for a status change; no production code change keeps the routing contract stable. This is an assumption to confirm, not a resolved fact.
- Test home is `tests/rag/ingestion/test_ingester.py` (the Issue allows either module): the route-capture and journal-pin fixtures and the summary-counter pattern live there; the freshness module has no router or journal fixture (checked in Step 2).
- Stubbing the commit outcome (not the stale guard itself) is sufficient: the guard is already pinned by `tests/rag/ingestion/test_ingestion_freshness.py:581` (`test_stale_http_commit_skips_replacement`); the new test pins only the artifact side.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether operators treat `registered/` as an audit of DB state or only consumed-artifact storage — the owner decision that would open the distinct-status route | Operator practice is not in the repository | Owner confirmation; the recommended option proceeds meanwhile | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/rag/ingestion/test_ingester.py` | Modify | Low | 12 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` | Modify | Low | 11 | High (100% single author) | not applicable (rsynced) |
| `plans/done/20261108-170725_ragrev016_stale-recrawl-replaces-content.md` | Modify | Low | 0 | High (100% single author) | not applicable (not rsynced) |

## Design
- Path A: test-plus-docs only, no production code change; no consumer scan, import-contract, or operational dependency targets to inspect.
- Design decision: the test stubs `TransactionManager.commit` to return `aborted_stale=True` while keeping the real `route()` through the existing `_route_capture` fixture pattern, so the assertion covers the routing/journal/summary path without re-running the DB stale guard.
- Validation quality baseline (Step 5): no target row changes a `scripts/` Python file, so no diff-cover run is required for this Plan; the batch baseline recorded 2026-12-22 at `bca66ea45e6a86bf778ce7e25ca0e09eba59a6ac` (one run for the batch, idempotent-command rule) applies: filtered suite 1 failed (flaky, `tests/integration/test_session_sqlite.py::test_b04_concurrent_writes_no_corruption` passed on single re-run), 20291 passed, 1 skipped; overall `scripts/` coverage 97.08%.

## Implementation steps
1. **Phase 1: Test**
   - [ ] Add the stale-skip artifact test in `tests/rag/ingestion/test_ingester.py` (REQ-001; AC-1).
2. **Phase 2: Documentation**
   - [ ] Add the stale-skip disposition sentence to the routing status section of `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` (REQ-002; AC-2).
3. **Phase 3: Record close (side action)**
   - [ ] Close the Execution Status rows of `plans/done/20261108-170725_ragrev016_stale-recrawl-replaces-content.md` citing the landed test (REQ-003; AC-3).
4. **Phase 4: Verification**
   - [ ] Run targeted pytest on the two test modules and `uv run python tools/run_validation_gates.py` (docs change). Deployment: not applicable (no `scripts/` file changes).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/rag/ingestion/test_ingester.py` | Unit | `uv run pytest tests/rag/ingestion/test_ingester.py tests/rag/ingestion/test_ingestion_freshness.py` | AC-1; freshness module green unmodified |
| `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` | Manual review against the status section | `uv run python tools/run_validation_gates.py` | AC-2 |
| `plans/done/20261108-170725_ragrev016_stale-recrawl-replaces-content.md` | Manual review | `uv run python tools/check_workitem_structure.py --file` | AC-3 |

## Risks
- **Risk**: the new test and the open ingestrev002 plan (id 20261222-175438) both target `tests/rag/ingestion/test_ingester.py` and `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` → **Mitigation**: judged compatible at Step 8b (new test addition versus text-pinned assertion updates; different docs sections, see Assumptions); no design contradiction, no dependency order required.
- **Risk**: stubbing the commit outcome can drift from the real stale guard over time → **Mitigation**: the freshness module keeps pinning the guard itself; the new test asserts only the artifact disposition, the documented division of coverage.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: Test (`tests/rag/ingestion/test_ingester.py`) | Completed | — | 20261223-075348 |  |
| 2 | Phase 2: Documentation (`docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`) | Completed | — | 20261223-075348 |  |
| 3 | Phase 3: Record close (`plans/done/20261108-170725_ragrev016_stale-recrawl-replaces-content.md`) | Completed | — | 20261223-075348 |  |
| 4 | Phase 4: Verification | Completed | 20261223-075418 | 20261223-075418 | Targeted pytest (test_ingester.py + test_ingestion_freshness.py, 103 passed) and run_validation_gates fast mode Pass on 2026-12-23; no scripts/ rows, so no diff-cover run per the Plan Validation plan |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261222-204325_01_tests_rag_ingestion_test_ingester.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261222-204325_02_docs_21_rag_rag_02_04_ingestion_pipeline-ingester.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261222-204325_03_plans_done_20261108-170725_ragrev016_stale-recrawl-replaces-content.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261221-043852_ingestrev003_stale-skip-test-gap.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261222-180847
- **Evidence revision**: bca66ea45e6a86bf778ce7e25ca0e09eba59a6ac
- **Related target files**: `tests/rag/ingestion/test_ingester.py`, `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`, `plans/done/20261108-170725_ragrev016_stale-recrawl-replaces-content.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Background; the missing AC-3 test gap and fixture pattern confirmed in Step 2 (`tests/rag/ingestion/test_ingester.py:1777` (`test_ingest_all_ingests_only_the_active_generation`), `tests/rag/ingestion/test_ingester.py:219` (`_route_capture`)) | `tests/rag/ingestion/test_ingester.py` | 1 | AC-1 | `tests/rag/ingestion/test_ingester.py` | Confirmed by repository evidence |
| REQ-002 | Documentation Impact; status-list section confirmed in Step 2 (`docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md:120` (`statuses`)) | `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` | 2 | AC-2 | N/A | Explicit in issue |
| REQ-003 | Constraint (side action); record state confirmed in Step 2 (`plans/done/20261108-170725_ragrev016_stale-recrawl-replaces-content.md:140` (`Phase`)) | `plans/done/20261108-170725_ragrev016_stale-recrawl-replaces-content.md` | 3 | AC-3 | N/A | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261222-204325 -->
