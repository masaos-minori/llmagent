# Plan: Pre-check freshness before paying embedding cost on replace candidates

## Goal
- Skip embedding for stale replace candidates by pre-checking the staleness verdict carried from the decision call's existing single freshness read, and make the remaining abort path's embedding counts reach the log line and the run summary.

## Priority
Low

## Scope
- **In-Scope**: staleness verdict carried through the `DocumentManager`/`DocumentStore` decide contract (from the existing single read, no new read); the pre-check skip path in `ingest_url_group`; embedding counts on the abort path reaching `log_ingestion_result` and the summary; additive summary counters distinguishing stale skips from already-registered skips; test updates; one sentence in `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md`.
- **Out-of-Scope**: embedding retry/worker tuning itself (embedw001); in-transaction guard semantics (unchanged); the pre-check as a replacement of the guard (it is an optimization only).
- **Dependencies**: plan 20261219-162036_embedw001_benchmark-embedding-worker-count (in progress) — the tuning work this feeds; per the recommended option recorded in Assumptions, this Plan lands separately, not folded into it. The single-SELECT invariant originates from the landed freshness-query-duplication plan (Reference Files; closed, no `Depends on` bullet).

## Background
- `scripts/rag/ingestion/ingester.py` order in `ingest_url_group`: `decide_existing_document` (`scripts/rag/ingestion/document_manager.py:187` (`decide_existing_document`)) → `ChunkFactory.prepare` embeds at `scripts/rag/ingestion/ingester.py:438` (`prepare`) → `commit_url_group` → `aborted_stale` branch at `scripts/rag/ingestion/ingester.py:468` (`aborted_stale`) returns `IngestUrlResult.skip` before the log call at `scripts/rag/ingestion/ingester.py:483` (`log_ingestion_result`), so the abort path's `embed_failed` counts never reach the log line or `_build_summary` (`scripts/rag/ingestion/ingester.py:568` (`_build_summary`)); `chunks_skipped` at `scripts/rag/ingestion/ingester.py:600` (`chunks_skipped`) mixes already-registered skips with stale skips.
- `scripts/rag/ingestion/document_manager.py` `handle_existing_document` (`scripts/rag/ingestion/document_manager.py:61` (`handle_existing_document`)) performs the decision's single freshness read at `scripts/rag/ingestion/document_manager.py:79` (`read_stored_freshness`) but returns only the `(doc_id, skip, replace)` shape: the staleness direction is not known at decision time, so the plan carries the verdict through the contract instead of adding a second read (Constraint).
- `scripts/rag/ingestion/etag_manager.py` `is_stale_incoming` (`scripts/rag/ingestion/etag_manager.py:98` (`is_stale_incoming`)) is the staleness contract the carried verdict must match; `read_stored_freshness` (`scripts/rag/ingestion/etag_manager.py:34` (`read_stored_freshness`)) owns the module's single freshness SELECT, and the counting test `tests/rag/ingestion/test_ingestion_freshness.py:978` (`test_resolve_incoming_stale_issues_single_read`) pins the ≤1-read-per-decision-call invariant.
- `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md:31` (`is_stale_incoming`) states the stale-skip rule at the DB level and the single-read invariant.

## Problem
- Embedding API spend for discarded generations is invisible in both the log line and the summary, so cost accounting cannot be verified and worker-count tuning runs without a measured discard cost.

## Reason for Change
- The cheap freshness read already exists; paying the expensive step before the cheap check inverts the ordering the stale-guard design implies.

## Implementation Intent
- Carry the staleness verdict from the decision call's existing single read through the decide contract, and pre-check it in `ingest_url_group` before `ChunkFactory.prepare` for replace candidates: a stale candidate is skipped before any embedding call, its files routed to `registered/` like the already-registered skip. The in-transaction guard stays the race-safe authority, untouched. On the race-window abort path, the group's embedding counts are reported through `log_ingestion_result` and an additive summary counter distinguishes stale skips from already-registered skips.

## Requirements
- `REQ-001`: `handle_existing_document` computes the stale verdict from the `stored` snapshot it already reads (same strict `new_dt < stored_dt` rule, same validation contract as `is_stale_incoming`; the file-URL unchanged/changed exceptions are preserved, so the verdict is False on the file path) and carries it through `decide_existing_document` as an additional contract element fed by the ingester's `new_fetched_at`; no new freshness read is added anywhere. `ingest_url_group` pre-checks the carried verdict for replace candidates before `ChunkFactory.prepare`: a stale candidate performs zero embedding calls and its files are routed to `registered/` like the already-registered skip.
- `REQ-002`: the in-transaction guard (`is_stale_incoming` called by `TransactionManager.commit`) remains the authority for the race window and is not modified; the pre-check is an optimization. The `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md` stale-skip section gains one sentence on the pre-check ordering and the race window.
- `REQ-003`: the race-window abort path reports the group's embedding counts: `log_ingestion_result` is called on that path before returning, `IngestUrlResult.skip` carries the stale verdict, and `IngestionRunSummary` gains additive counters distinguishing stale skips (embedded-then-discarded, and pre-check-skipped without embedding) from already-registered skips; existing counter semantics stay unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/ingestion/document_manager.py` | Modify: `handle_existing_document` computes the stale verdict from its existing read and carries it through `decide_existing_document` (new `new_fetched_at` input) | The Constraint's single-read invariant forbids a second read per decision; the verdict's inputs (`stored`, incoming `fetched_at`) are already in hand at decision time | REQ-001; AC-1, AC-2 | `scripts/rag/ingestion/document_manager.py:61` (`handle_existing_document`), `:79` (`read_stored_freshness`), `:187` (`decide_existing_document`) (checked in Step 2) | `tests/rag/ingestion/test_ingestion_freshness.py` | Verified |
| `scripts/rag/ingestion/ingester.py` | Modify: pre-check before `prepare`; abort path calls `log_ingestion_result` and flags the skip as stale; additive summary counters | The Issue's primary defect: embedding paid before the cheap check, counts lost on the abort path | REQ-001, REQ-003; AC-1, AC-3 | `scripts/rag/ingestion/ingester.py:438` (`prepare`), `:468` (`aborted_stale`), `:483` (`log_ingestion_result`), `:600` (`chunks_skipped`) (checked in Step 2) | `tests/rag/ingestion/test_ingestion_summary.py`, `tests/rag/ingestion/test_rag_ingester.py` | Verified |
| `tests/rag/ingestion/test_ingestion_freshness.py` | Modify: pre-check test asserting zero embedding calls; extend the counting fixture to pin the decide-path single read; update the two decide-shape tests | Required Changes item 1; Constraint must not regress | REQ-001; AC-1, AC-2 | `tests/rag/ingestion/test_ingestion_freshness.py:255` (`test_decide_not_registered_shape`), `:273` (`test_decide_reused_as_is_shape`), `:978` (`test_resolve_incoming_stale_issues_single_read`) (checked in Step 2) | itself | Verified |
| `tests/rag/ingestion/test_ingestion_summary.py` | Modify: pin the summary distinction (stale skip versus already-registered) and the abort-path counts | Required Changes item 2 | REQ-003; AC-3 | `tests/rag/ingestion/test_ingestion_summary.py:212` (`chunks_skipped`) (checked in Step 2) | itself | Verified |
| `tests/rag/ingestion/test_rag_ingester.py` | Modify: the seven `handle_existing_document` mock return shapes gain the carried verdict | Consumer scan: mock pins break on the contract change | REQ-001; AC-1 | `tests/rag/ingestion/test_rag_ingester.py:150` (`handle_existing_document`) plus the pins at `:173`, `:207`, `:273`, `:314`, `:355`, `:397` (checked in Step 3) | itself | Verified |
| `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md` | Modify: one sentence on the pre-check ordering and the race window in the stale-skip section | Issue Documentation Impact | REQ-002; AC-4 | `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md:31` (`is_stale_incoming`) states the guard rule, silent on the pre-check (checked in Step 2) | N/A: no test for docs prose | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/rag/ingestion/etag_manager.py` | `is_stale_incoming` contract (strict `new_dt < stored_dt`, validation-before-decision, file exceptions) the carried verdict must match; the guard call stays unchanged | REQ-001, REQ-002 |
| `tests/rag/ingestion/test_ingester_etag_guard.py` | The guard matrix pins that must stay green unmodified (guard untouched) | REQ-002; AC-4 |
| `plans/done/20261217-175723_ingestrev003_freshness-query-duplication.md` | Origin of the single-SELECT counting invariant cited by the Constraint | REQ-001; AC-2 |

## Acceptance Criteria
- AC-1 (REQ-001): a test shows a pre-check-skipped replace candidate performs zero embedding calls and its files land in `registered/`.
- AC-2 (Constraint): the decision call still reads the stored row at most once; the existing counting test passes unmodified, and the extended decide-path pin asserts the same.
- AC-3 (REQ-003): the race-window abort path's embedding counts appear in the log line and in the summary; the summary distinguishes stale skips from already-registered skips.
- AC-4 (REQ-002): the guard is unmodified (`tests/rag/ingestion/test_ingester_etag_guard.py` green unmodified) and `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md` states the pre-check ordering and the race window.

## Tests
- Targeted pytest on `tests/rag/ingestion/test_ingestion_freshness.py`, `tests/rag/ingestion/test_ingestion_summary.py`, `tests/rag/ingestion/test_rag_ingester.py`, `tests/rag/ingestion/test_ingester_etag_guard.py` (Issue Testing Expectations; no full-suite run).
- New tests: zero-embedding-call pre-check (AC-1), extended single-read pin on the decide path (AC-2), abort-path counts and summary distinction (AC-3). Updated pins: the two decide-shape tests, the seven mock return shapes, the summary counter pins.

## Documentation Impact
- `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md` stale-skip section gains the pre-check ordering sentence (task mapping: RAG pipeline spec, `docs/00_index.md`); driven by REQ-002.

## Assumptions
- Step 8b overlap judgment: compatible. The open plan 20261222-175438_ingestrev002_free-text-failure-reasons also targets `scripts/rag/ingestion/ingester.py` (enum member and failed-entry shape, not this Plan's pre-check or counters) and `tests/rag/ingestion/test_ingestion_summary.py` (text-pinned assertions and the journal key set, not this Plan's counter pins); the designs do not contradict on either file.
- Owner decision recorded per the memo1 policy with the recommended option: land this Plan separately, not folded into the embedw001 plan. Rationale: that plan is Frozen with its own frozen scope, so folding would require amending it; the pre-check and counters are separate concerns that feed its tuning interpretation. This is an assumption to confirm, not a resolved fact.
- Design decision: the staleness verdict is carried through the decide contract rather than computed by a new `is_stale_incoming` call in the ingester. The Constraint forbids two reads per decision, and the ingester call would add one; the verdict's inputs are already in `handle_existing_document`. The alternative was rejected on this ground.
- The pre-check skip routes files to `registered/` like the already-registered skip path (the Issue's "like the existing already-registered skip" pattern), keeping the artifact disposition consistent with the stale-skip disposition documented by the open ingestrev003 plan.
- Summary counters are additive only; existing field names and semantics (`chunks_skipped` counts all skips) stay unchanged so existing pins stay green.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Fold the counter-emit minimum into embedw001 or land separately — the owner sequencing decision | Owner intent is not in the repository | Owner confirmation; the recommended option (separate) proceeds meanwhile | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/ingestion/document_manager.py` | Modify | Medium (decide contract shape change; single production consumer `ingest_url_group`, seven mock pins in tests, checked in Step 3) | 4 | High (95% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/ingester.py` | Modify | Medium (pre-check branch and additive counters; `IngestUrlResult`/`IngestionRunSummary` consumers are the module itself plus tests, checked in Step 3) | 15 | High (98% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_ingestion_freshness.py` | Modify | Low | 5 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_ingestion_summary.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_rag_ingester.py` | Modify | Low | 8 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md` | Modify | Low | 5 | High (100% single author) | not applicable (rsynced) |

## Design
- Consumer scan (Path B): `decide_existing_document` production callers are `scripts/rag/ingestion/ingester.py` only; `handle_existing_document` production callers are `decide_existing_document` in the same module; `IngestUrlResult` and `IngestionRunSummary` consumers are the `ingester.py` log line (`scripts/rag/ingestion/ingester.py:303` (`skipped`)) and the tests — no tools/, db/, or `mcp_servers/` consumer reads the counters.
- Architecture analysis (Path B): all target modules stay inside the `rag` package layer; `.importlinter` re-run at this cycle: 10 kept, 0 broken. No new import is needed: `document_manager.py` already imports `read_stored_freshness` from `etag_manager.py` (`scripts/rag/ingestion/document_manager.py:24` (`read_stored_freshness`)), so computing the verdict there stays inside the existing contract. The guard call in `scripts/rag/ingestion/transaction_commit.py` is unchanged.
- Historical analysis (Path B): `Churn (30d)` and `Bus Factor` are filled by `tools/fill_affected_areas.py` at the implementation gate run.
- Operational dependency inspection (Path B): N/A — no MCP server, DB, or dependency change, so no `ss`/`fuser`/`pip-audit` targets; recorded as not applicable.
- Persisted schema check: N/A for SQLite (no DDL, schema version, or migration). The journal and sidecar shapes are unchanged; the summary is not persisted.
- Predictable fallout check: `scripts/rag/ingestion/ingester.py` is 30,660 B against the 32,768 B size gate (`rules/tool-gates.md` `check_module_size.py`); the pre-check branch and counters add roughly 15 lines, so the gate stays green — confirm at the gate run. Pinned shapes: the two decide-shape tests (`:255`, `:273`) and the seven mock returns (`test_rag_ingester.py`) change with the contract; the summary pin `tests/rag/ingestion/test_ingestion_summary.py:212` (`chunks_skipped`) stays green because existing semantics are preserved; no exact-count pins on the log line format were found (Step 3 grep: `=== done` is not asserted in tests). The validation-contract behavior on the decision path gains parse-error raises (same contract as `is_stale_incoming`); a zero-reads-on-malformed mirror test is added for the decide path.
- Validation quality baseline (Step 5): batch baseline recorded 2026-12-22 at `bca66ea45e6a86bf778ce7e25ca0e09eba59a6ac` (one run for the batch, idempotent-command rule): filtered suite 1 failed (flaky, `tests/integration/test_session_sqlite.py::test_b04_concurrent_writes_no_corruption` passed on single re-run), 20291 passed, 1 skipped; overall `scripts/` coverage 97.08%. The 90% diff-coverage threshold applies to this Plan's changed `scripts/` lines.

## Implementation steps
1. **Phase 1: Decide contract**
   - [ ] Compute the stale verdict from the existing read in `handle_existing_document` and carry it through `decide_existing_document` with the `new_fetched_at` input (REQ-001; AC-1, AC-2) (`scripts/rag/ingestion/document_manager.py`, row 1).
2. **Phase 2: Pre-check and abort counts**
   - [ ] Pre-check the carried verdict before `ChunkFactory.prepare` in `ingest_url_group`; route the stale pre-check skip to `registered/` like the already-registered skip (REQ-001; AC-1) (`scripts/rag/ingestion/ingester.py`, row 2).
   - [ ] Call `log_ingestion_result` on the abort path and add the stale-skip flag plus the additive summary counters (REQ-003; AC-3) (`scripts/rag/ingestion/ingester.py`, row 2).
3. **Phase 3: Tests**
   - [ ] Add the zero-embedding-call pre-check test and the extended decide-path single-read pin; update the two decide-shape tests (REQ-001; AC-1, AC-2) (`tests/rag/ingestion/test_ingestion_freshness.py`, row 3).
   - [ ] Add the summary-distinction and abort-path-count pins (REQ-003; AC-3) (`tests/rag/ingestion/test_ingestion_summary.py`, row 4).
   - [ ] Update the seven mock return shapes (REQ-001; AC-1) (`tests/rag/ingestion/test_rag_ingester.py`, row 5).
4. **Phase 4: Documentation**
   - [ ] Add the pre-check ordering and race-window sentence to the stale-skip section (REQ-002; AC-4) (`docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md`, row 6).
5. **Phase 5: Deployment & Verification**
   - [ ] Run targeted pytest on the four test modules, `uv run python tools/run_validation_gates.py`, `uv run lint-imports`, and the `rules/toolchain.md` section 7 diff-cover sequence with `--fail-under=90` on changed `scripts/` lines.
   - [ ] Hand off to `skills/deploy/SKILL.md`: the change is committed and pushed first, and deploying is the user's decision (approval gate); required because `scripts/` files change.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/document_manager.py` | Unit | `uv run pytest tests/rag/ingestion/test_ingestion_freshness.py` | AC-1, AC-2 |
| `scripts/rag/ingestion/ingester.py` | Unit | `uv run pytest tests/rag/ingestion/test_rag_ingester.py tests/rag/ingestion/test_ingestion_summary.py` | AC-1, AC-3 |
| `tests/rag/ingestion/` | Targeted pytest, four modules | `uv run pytest tests/rag/ingestion/test_ingestion_freshness.py tests/rag/ingestion/test_ingestion_summary.py tests/rag/ingestion/test_rag_ingester.py tests/rag/ingestion/test_ingester_etag_guard.py` | AC-1 through AC-4 pass |
| `scripts/` diff coverage | Coverage on changed lines | `uv run python tools/run_validation_gates.py`; diff-cover `--fail-under=90` | new branches covered by the new tests |
| `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md` | Manual review against the guard section | `uv run python tools/run_validation_gates.py` | AC-4 |

## Risks
- **Risk**: the pre-check changes behavior on malformed incoming timestamps for the decision path (parse raises before the skip decision, previously only at the guard) → **Mitigation**: the carried verdict follows the same validation contract as `is_stale_incoming`; a decide-path zero-reads-on-malformed test is added; flagged as an intentional behavior addition per the shared contract.
- **Risk**: the file-URL paths must keep their existing replace semantics (older-mtime file replaces, no stale skip) → **Mitigation**: the carried verdict is computed only on the HTTP validator branch; `tests/rag/ingestion/test_ingestion_freshness.py:691` (`test_file_payload_older_mtime_replaces_with_incoming_metadata`) stays green as the pin.
- **Risk**: the contract change breaks the seven mock pins in `tests/rag/ingestion/test_rag_ingester.py` and the two decide-shape tests → **Mitigation**: updated in the same cycle (target rows 3, 5); targeted run confirms.
- **Risk**: overlap with the open plan 20261222-175438 (test and docs targets) → **Mitigation**: judged compatible at Step 8b (different test functions and different docs file), recorded in Assumptions; no dependency order required.
- **Risk**: `scripts/rag/ingestion/ingester.py` is close to the module-size gate → **Mitigation**: estimated addition is small (roughly 15 lines); `check_module_size.py` at the gate confirms before commit.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: Decide contract (`scripts/rag/ingestion/document_manager.py`) | Completed | — | 20261223-082345 |  |
| 2 | Phase 2: Pre-check and abort counts (`scripts/rag/ingestion/ingester.py`) | Completed | — | 20261223-082345 |  |
| 3 | Phase 3: Tests (`tests/rag/ingestion/test_ingestion_freshness.py`, `tests/rag/ingestion/test_ingestion_summary.py`, `tests/rag/ingestion/test_rag_ingester.py`) | Completed | — | 20261223-082345 |  |
| 4 | Phase 4: Documentation (`docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md`) | Completed | — | 20261223-082345 |  |
| 5 | Phase 5: Deployment & Verification | Completed | 20261223-082412 | 20261223-082412 | Targeted pytest (52+164+101), lint-imports, run_validation_gates Pass, diff-cover 95% (document_manager.py 100%). Deploy hand-off stays gated on user approval after push, same as the ingestrev001/002 hand-offs. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261222-205448_01_scripts_rag_ingestion_document_manager.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261222-205448_02_scripts_rag_ingestion_ingester.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261222-205448_06_docs_21_rag_rag_02_06_ingestion_pipeline-supporting-components.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261221-043853_ingestrev004_embed-cost-before-stale.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261222-182335
- **Evidence revision**: bca66ea45e6a86bf778ce7e25ca0e09eba59a6ac
- **Related target files**: `scripts/rag/ingestion/document_manager.py`, `scripts/rag/ingestion/ingester.py`, `tests/rag/ingestion/test_ingestion_freshness.py`, `tests/rag/ingestion/test_ingestion_summary.py`, `tests/rag/ingestion/test_rag_ingester.py`, `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 |  | `scripts/rag/ingestion/document_manager.py` | 1 | AC-1, AC-2 | `tests/rag/ingestion/test_ingestion_freshness.py` |  |
| REQ-001 |  | `scripts/rag/ingestion/ingester.py` | 2 | AC-1, AC-3 | `tests/rag/ingestion/test_ingestion_summary.py`, `tests/rag/ingestion/test_rag_ingester.py` |  |
| REQ-003 |  | `scripts/rag/ingestion/ingester.py` | 2 | AC-1, AC-3 | `tests/rag/ingestion/test_ingestion_summary.py`, `tests/rag/ingestion/test_rag_ingester.py` |  |
| REQ-001 |  | `tests/rag/ingestion/test_ingestion_freshness.py` | 3 | AC-1, AC-2 | `tests/rag/ingestion/test_ingestion_freshness.py` |  |
| REQ-003 |  | `tests/rag/ingestion/test_ingestion_summary.py` | 3 | AC-3 | `tests/rag/ingestion/test_ingestion_summary.py` |  |
| REQ-001 |  | `tests/rag/ingestion/test_rag_ingester.py` | 3 | AC-1 | `tests/rag/ingestion/test_rag_ingester.py` |  |
| REQ-002 |  | `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md` | 4 | AC-4 | N/A |  |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261222-205448 -->
