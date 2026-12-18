## Goal
- Retire the unreachable freshness write path of `ETagManager` (`update`, `_update_with_freshness`, `_log_updated`), record the verified production caller set in the class docstring, and make the live guard (`is_stale_incoming`, `resolve_incoming`) the one API whose guard matrix is tested, in one test class.

## Priority
Medium

## Scope
- **In-Scope**:
  - `scripts/rag/ingestion/etag_manager.py`: delete `update()`, `_update_with_freshness()` and `_log_updated()`; remove the module logger and its import when nothing else uses them; rewrite the class docstring to record the production callers (`is_stale_incoming` and `resolve_incoming`, both from `TransactionManager.commit`); remove the "Same guard contract as update()" sentence from `resolve_incoming`'s docstring.
  - `tests/rag/ingestion/test_ingester_etag_guard.py`: retarget the guard matrix to `is_stale_incoming` (all three tri-state outcomes) and `resolve_incoming`, and own it as the single guard test class; delete only the assertions that exist because `update()` wrote or logged.
  - `tests/rag/ingestion/test_ingestion_freshness.py`: delete the mirrored `TestResolveIncomingGuard` class (its cases move into the single class) and add one commit-level test for a both-`None` HTTP payload against a stored row.
  - `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md`: describe `ETagManager` through the API the ingestion path calls, remove the Freshness Mode bullet and the `update()` paragraph, and record the decision (retired, not an intentional public API).
- **Out-of-Scope**: `_incoming_decision`, `resolve_incoming` and `is_stale_incoming` behavior; the exception design (`InvalidIncomingTimestampError`, `InvalidStoredTimestampError`) settled by the earlier etagexc01 issue; `TransactionManager.commit`'s transaction boundary and code (`transaction_commit.py` needs no edit: it calls only the two surviving methods); `DocumentManager.handle_existing_document`'s own freshness query (ingestrev003); `scripts/db/` freshness columns and triggers; the crawler side of freshness.
- **Dependencies**: none; this Plan lands before the freshness-query consolidation Plan (ingestrev003) so that Plan does not have to cover a method this one deletes. Related: ingestrev007 (the commit contract) reads the guard this Plan keeps.

## Background
`ETagManager` (`scripts/rag/ingestion/etag_manager.py`) holds four kinds of members at the evidence revision: the public `update()` (write path), the public `resolve_incoming()` and `is_stale_incoming()` (decision API), and private helpers `_incoming_decision`, `_is_stale_update`, `_stored_freshness`, `_update_with_freshness`, `_log_updated`.

Verified caller set (`rg` over `scripts/`, `tests/`, `tools/`, `docs/`):
- Production: `scripts/rag/ingestion/transaction_commit.py` calls `is_stale_incoming` and `resolve_incoming` only. Nothing under `scripts/db/`, `scripts/mcp_servers/`, `scripts/agent/` or `tools/` references `ETagManager`.
- `update()` is called only by `tests/rag/ingestion/test_ingester_etag_guard.py` (nine tests: eight in `TestUpdateEtagGuard`, one in `TestStaleSkipLogLine`); `_update_with_freshness` and `_log_updated` are reachable only from `update()`.
- `is_stale_incoming` has no direct test; it is reached only through `TransactionManager.commit` tests.
- `tests/rag/ingestion/test_ingestion_freshness.py` `TestResolveIncomingGuard` (seven tests) mirrors the guard cases of `test_ingester_etag_guard.py`.

Step 2 corrections to the Issue's wording:
- Line numbers have drifted: `update()` is at `etag_manager.py:31-57` as stated, but `is_stale_incoming` is at `:83-98` and `_update_with_freshness` at `:165-175` only by the Issue's numbers; the transaction-commit call sites are `transaction_commit.py:69` and `:82` as stated.
- The Issue's testing expectation "add at least one test that asserts the commit-level skip decision" is already met: `test_stale_http_commit_skips_replacement` (`test_ingestion_freshness.py:553`) asserts the skip tuple, unchanged freshness row, chunks and vectors; `test_fresh_payload_insert_carries_payload_freshness` (`:493`) and `test_stale_payload_cannot_regress_stored_freshness` (`:517`) cover the fresh and stale-regress cases. The one expectation without a commit-level test is a both-`None` HTTP payload against a stored row, which this Plan adds.
- The Issue asks that `is_stale_incoming` end with direct coverage of all three tri-state outcomes; `is_stale_incoming` collapses the tri-state to `bool` (both-`None` and incoming-wins both return `False`), so the direct test pins the bool for stale, incoming-wins and both-`None`, and `_incoming_decision`'s tri-state is pinned through `resolve_incoming`.
- `docs/21_rag/rag_05_04-error-handling-reference.md` line 133 names `ETagManager._is_stale_update()`; that helper survives, so the row stays true and is a reference row, not a target.
- `uv run mypy scripts` reports 503 source files and `tests/rag/ingestion` collects 530 tests at HEAD `632771286`; `radon cc` reports no C-or-worse block in `etag_manager.py`.

## Problem
- The write path carries the module's only `UPDATE documents` statement and a log line no run executes, so it can drift from the persisted freshness contract unnoticed (the values the pipeline persists come from `resolve_incoming` plus `DocumentStore.insert`).
- Coverage is inverted: nine tests exercise the unreachable `update()`; the live `is_stale_incoming` has none of its own, and a regression in its tri-state collapse would be caught only indirectly.
- The guard matrix is maintained twice (`test_ingester_etag_guard.py` and `TestResolveIncomingGuard`).
- `rag_02_06` documents `update()`'s both-absent behavior for a method no run reaches, and `resolve_incoming`'s docstring defines its contract by reference to `update()`.

## Reason for Change
- Git history shows the freshness decision moved into `TransactionManager.commit`'s replace branch (raging002) and `update()` was left behind; the caller question the etagexc01 issue left open is answered here by search.
- The dead cluster keeps a second freshness write path alive and keeps documentation attached to the wrong API.
- The mirrored guard test classes double the maintenance cost of one rule.

## Implementation Intent
Take Option A of the Issue (retire the write path), recorded and taken in UNK-01 and UNK-02: first move the guard matrix onto the live API and add the missing direct and commit-level tests while `update()` still exists (so each retargeted assertion can be shown to pass against the live methods), then delete `update()` and its two helpers with the tests that exist only for them, then fix the documentation. Keep the file `test_ingester_etag_guard.py` and its name (it already names the guard, nothing references it by name) and make it the single owner of the guard matrix; delete the mirrored class instead of renaming files.

## Requirements
- `REQ-001`: Delete `ETagManager.update`, `_update_with_freshness` and `_log_updated` from `scripts/rag/ingestion/etag_manager.py`; delete the module `logger` and its `Logger` import if no remaining member uses them. `_incoming_decision`, `resolve_incoming`, `is_stale_incoming`, `_is_stale_update`, `_stored_freshness` and the two exception classes keep their behavior and exports.
- `REQ-002`: The `ETagManager` class docstring records the verified caller set (production: `is_stale_incoming` and `resolve_incoming` from `TransactionManager.commit`) and states that the class decides freshness and never writes; `resolve_incoming`'s docstring states its own validation contract (empty `new_fetched_at` raises `ValueError`; unparseable timestamps raise the two exception subclasses before any write) instead of referring to `update()`.
- `REQ-003`: `tests/rag/ingestion/test_ingester_etag_guard.py` owns the whole guard matrix in one test class: `is_stale_incoming` returns `True` for a stale incoming payload and `False` for incoming-wins, equal timestamps, both-`None`, a `Z`-suffixed timestamp, a naive timestamp and a missing stored row; it raises `ValueError` for an empty value and the two subclasses for malformed incoming or stored timestamps; `resolve_incoming` returns the (etag, last_modified, fetched_at) for stale-keeps-stored, fresh-wins, both-`None` with and without a stored row, and no stored row. No assertion about stale, equal, naive or malformed timestamps is dropped; only the assertions that check `update()`'s `execute` call and its log line go.
- `REQ-004`: `TestResolveIncomingGuard` is deleted from `tests/rag/ingestion/test_ingestion_freshness.py` once its cases live in the single class; the file's other freshness assertions are untouched.
- `REQ-005`: Add one commit-level test in `tests/rag/ingestion/test_ingestion_freshness.py`: a non-forced HTTP payload with both `etag` and `last_modified` `None` against a stored row commits (replace path) and the stored freshness values are preserved.
- `REQ-006`: `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md` section 4.9 describes the guard through `is_stale_incoming` and `resolve_incoming`, drops the Freshness Mode bullet and the `update()` paragraph, keeps the edge-case list true to the live API (equal timestamps are not stale; both-absent means no staleness check and the stored values are kept), and records that the write entry point was retired.
- `REQ-007`: Mutation check, recorded as evidence: flipping `_incoming_decision`'s `new_dt < stored_dt` comparison (the strict comparison in `_is_stale_update`) must fail at least one test after the reorganization.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/rag/ingestion/test_ingester_etag_guard.py` | Modify | Retarget the guard matrix to `is_stale_incoming` and `resolve_incoming`, absorb the mirrored cases, delete the `update()`-only assertions (execute call, log line) | REQ-003, REQ-007; AC-2, AC-3 | Verified: 9 tests call `update()` at lines 32-136; `TestStaleSkipLogLine` asserts the `update()` log line, which is deleted with `update()`; the file is not referenced by name outside issues (checked in Step 3) | itself | Verified |
| `tests/rag/ingestion/test_ingestion_freshness.py` | Modify | Delete the mirrored `TestResolveIncomingGuard`; add the both-`None` commit-level test; drop imports that become unused | REQ-004, REQ-005; AC-3, AC-4 | Verified: `TestResolveIncomingGuard` at `:709` (7 tests, ends before `TestHandleExistingDocumentHttpValidators` at `:798`); commit-level stale, fresh and regress cases exist at `:493`, `:517`, `:553`; no both-`None` commit-level test exists (checked in Step 3) | itself | Verified |
| `scripts/rag/ingestion/etag_manager.py` | Modify | Delete the write path and the logger; record the caller set; restate `resolve_incoming`'s contract | REQ-001, REQ-002; AC-1 | Verified: `update` `:31-57`, `_update_with_freshness` `:165-175` (the only `UPDATE documents`), `_log_updated` `:177-183`; `logger` is used only by `update` and `_log_updated`; no module outside `transaction_commit.py` and the tests imports the class; file is 6756 B under the gate (checked in Step 3) | `tests/rag/ingestion/test_ingester_etag_guard.py`, `tests/rag/ingestion/test_ingestion_freshness.py` | Verified |
| `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md` | Modify | Section 4.9: describe the live guard API, remove Freshness Mode and the `update()` paragraph, record the retirement | REQ-006; AC-5 | Verified: section 4.9 names `update()` in the intro two-mode list and in the both-absent bullet; the exception rows stay true (checked in Step 3) | N/A (doc confirmation) | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/rag/ingestion/transaction_commit.py` | The only production caller of `is_stale_incoming` and `resolve_incoming`; it needs no edit, and its transaction boundary must not change | REQ-001, REQ-002 |
| `docs/21_rag/rag_05_04-error-handling-reference.md` | Line 133 names `ETagManager._is_stale_update()` for the invalid-timestamp rows; the helper survives, so the row stays unedited | REQ-006 |
| `docs/21_rag/rag_02_05_ingestion_pipeline-document-manager.md` | Describes the document-manager freshness skip; read to confirm no sentence names `update()` | REQ-006 |
| `pyproject.toml` | Coverage `omit` list: `etag_manager.py` is measured by `diff-cover` | Validation plan |

## Acceptance Criteria
- `AC-1` (REQ-001, REQ-002): `rg -n "def update|_update_with_freshness|_log_updated|\.update\(" scripts/rag/ingestion/etag_manager.py` returns no hit; `rg -n "ETagManager" scripts` shows only `transaction_commit.py` calls to `is_stale_incoming` and `resolve_incoming`; the class docstring names those two callers.
- `AC-2` (REQ-003): `is_stale_incoming` has direct tests for stale (`True`), incoming-wins (`False`), equal (`False`), both-`None` (`False`), `Z`-suffix and naive timestamps, missing stored row, empty value (`ValueError`), malformed incoming and malformed stored (the two subclasses).
- `AC-3` (REQ-003, REQ-004): exactly one test class owns the freshness-guard matrix; `TestResolveIncomingGuard` no longer exists; the number of stale/equal/naive/malformed assertions is not lower than before (counted in the implementation commit message).
- `AC-4` (REQ-005): the commit-level both-`None` test passes and fails when `resolve_incoming` is bypassed.
- `AC-5` (REQ-006): the doc section reads back with no `update()` and no Freshness Mode; `uv run python tools/run_validation_gates.py` passes for the changed doc.
- `AC-6` (REQ-007): the mutation check (strict comparison flipped) fails at least one test; recorded.
- `AC-7` (all): `uv run pytest tests/rag/ingestion -q` is green with the recorded count delta (530 at the evidence revision; 563 today, before the deleted `update()`-only tests and the added tests); `uv run mypy scripts` green at 500 files; `uv run ruff check`; `uv run python tools/check_module_size.py`; `diff-cover --fail-under=90`.

## Tests
- `REQ-003`: in `tests/rag/ingestion/test_ingester_etag_guard.py` retarget the existing cases through `is_stale_incoming` and `resolve_incoming` (same fixtures, same timestamps): newer incoming, stale incoming, empty value, newer value direct, both-`None` (no DB query), `Z` suffix, malformed incoming and malformed stored subclass, plus the seven cases of the mirrored class (stale keeps stored, fresh wins, both-`None` keeps stored row, both-`None` without a stored row keeps incoming, no stored row keeps incoming, empty raises, malformed raises).
- Deleted with `update()`: the assertions on `db.execute` and on the `update()` INFO log line (`TestStaleSkipLogLine`); recorded in the commit message with the count delta.
- `REQ-005`: new commit-level test in `test_ingestion_freshness.py` modelled on `test_stale_http_commit_skips_replacement` (same seeding helpers).
- `REQ-007`: mutation check recorded as evidence, not left in the suite: change `new_dt < stored_dt` to `new_dt > stored_dt` — a test must fail.
- Coverage: `etag_manager.py` is measured; after the deletion the remaining lines are all executed by the retargeted tests.

## Documentation Impact
- `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md` section 4.9 (REQ-006): describe the guard through the API the ingestion path calls, delete the `update()`-specific paragraph and the Freshness Mode bullet, and record the decision that the write entry point was retired because the commit boundary persists freshness.
- `docs/21_rag/rag_05_04-error-handling-reference.md`: no edit (the `_is_stale_update()` rows stay true); `docs/21_rag/rag_02_05_ingestion_pipeline-document-manager.md`: read-back only.
- Intent-level wording, no line numbers (docs content policy).

## Assumptions
- The write path was intentionally left behind by the raging002 move, not kept as a future repair or backfill API: no document, tool or config names a consumer (UNK-01, recommendation taken).
- Removing the module's only `UPDATE documents` statement needs no `scripts/db/` owner approval: `scripts/db/` and `scripts/mcp_servers/` do not reference `ETagManager`, and freshness lands through the replace-and-insert path (UNK-02, recommendation taken; resolved by search).
- The test file keeps its name: nothing outside issues references it, and the name already describes the guard.
- Step 8b overlap judgments are recorded after the freeze: compatible (Assumptions).
- Step 2/3 re-verification (20261218, per `rules/ai-execution.md` Adversarial Verification): `etag_manager.py`, `transaction_commit.py`, both test targets and `rag_02_06` are unchanged since the evidence revision `632771286` (`check_evidence_freshness.py`); all cited anchors re-checked live (`update` `:31`, `_update_with_freshness` `:165`, `_log_updated` `:177`, `is_stale_incoming` `:83`, `resolve_incoming` `:59`, logger uses at `:48`/`:179`; `transaction_commit.py:69`/`:82`; `TestResolveIncomingGuard` `test_ingestion_freshness.py:709` ending before `:798`; commit-level cases `:493`, `:517`, `:553`; docs `4.9` two-mode intro and the `update()` both-absent bullet) and hold. Baseline drift: `tests/rag/ingestion` is 563 today and `uv run mypy scripts` reports 500 files; `AC-7` is corrected to those values.
- Overlap judgments for this re-verification: `test_ingestion_freshness.py` is also targeted by ingestrev003 (DocumentManager query consolidation) and ingestrev007 (commit parameters); their edits sit in other classes (`TestHandleExistingDocumentHttpValidators` and below), compatible with deleting `TestResolveIncomingGuard` (`:709-797`) and appending one test. `rag_02_06` is also a target of the ingestrev001 Plan (seq 09 adds one sentence at the end of `4.9.2`, citing `:80`/`:82`); this Plan rewrites the `4.9` intro list, the Freshness Mode bullet and the `4.9.1` bullets — different subsections, compatible in any order; if this Plan lands first, ingestrev001 seq 09 re-anchors "end of 4.9.2" by heading rather than line number.
- `scripts/`, `tests/` and `docs/` are rsynced whole by `deploy/deploy.sh`.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Was `update()` intentionally kept as a public freshness-write API (repair or backfill tool), or is it residue of the raging002 move? | No document or tool names a consumer | Recommendation recorded and taken: residue. The history shows the decision moved into the commit transaction, a repair tool would write through the same `documents` row the commit path owns, and no caller exists. If an owner later needs a repair entry point it should be designed against `resolve_incoming` | False |
| UNK-02 | Is removing the module's only `UPDATE documents` statement acceptable to the `scripts/db/` owner? | No `scripts/db/` reference to `ETagManager` was expected but unproven | Resolved by search: `rg -n "ETagManager|etag_manager" scripts tools` finds only `transaction_commit.py` and the module itself; the freshness columns are written by `DocumentStore.insert` inside the commit transaction. Recommendation taken: proceed | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/rag/ingestion/test_ingester_etag_guard.py` | Modify | Medium: guard matrix retargeted | 0 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_ingestion_freshness.py` | Modify | Low: mirrored class deleted, one test added | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/etag_manager.py` | Modify | Medium: deletes a public method and the module logger | 0 | High (92% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md` | Modify | Low: prose | 0 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B: four target rows (two test modules, one source module, one doc); the four Path B analyses ran per `skills/issue-to-plan/workflow-path-b.md`.
- Import graph (`tools/scan_import_graph.py`): `rag.ingestion.etag_manager` has one importer (`transaction_commit.py`) and imports `db.helper` and `shared.logger`; removing the logger drops the `shared.logger` edge; no cycle; `lint-imports` unaffected.
- Consumer scan (`tools/scan_change_consumers.py --seed update`/`ETagManager`): production consumers of the class are the two calls in `transaction_commit.py`; `update`, `_update_with_freshness` and `_log_updated` have only test and self references; the exceptions are exported and caught nowhere else outside the guard tests and `rag_05_04`'s table.
- Data ownership: `ETagManager` owns the freshness decision only; the commit transaction owns persistence.
- Predictable fallout checks: `vulture` reports no new finding (names removed, none added); `etag_manager.py` shrinks; the `Logger` removal removes a module-level handler creation at import time; no pinned test count is asserted by a test; no covered instruction file gains text; test deletions are recorded with the count delta.
- Release units: none; Phase 1 only adds tests, Phase 2 removes code whose only callers were retargeted in Phase 1.
- Overlap judgment (Step 8b): compatible, recorded in Assumptions.

## Implementation steps
1. **Phase 1: Move the guard matrix onto the live API**
   - [ ] In `tests/rag/ingestion/test_ingester_etag_guard.py` add the single guard test class over `is_stale_incoming` and `resolve_incoming` (the seven mirrored cases plus the retargeted `update()` cases); in `tests/rag/ingestion/test_ingestion_freshness.py` add the both-`None` commit-level test; run `uv run pytest tests/rag/ingestion/test_ingester_etag_guard.py tests/rag/ingestion/test_ingestion_freshness.py -q` green against the code as it is (REQ-003, REQ-005).
2. **Phase 2: Delete the mirrored class and the write path**
   - [ ] Delete `TestResolveIncomingGuard` from `tests/rag/ingestion/test_ingestion_freshness.py` and the `update()`-only tests from `tests/rag/ingestion/test_ingester_etag_guard.py`; delete `update`, `_update_with_freshness`, `_log_updated` and the unused logger from `scripts/rag/ingestion/etag_manager.py`; rewrite the class and `resolve_incoming` docstrings; run the targeted tests and record the count delta (REQ-001, REQ-002, REQ-004).
3. **Phase 3: Mutation check**
   - [ ] Flip the strict comparison in `_is_stale_update` (`scripts/rag/ingestion/etag_manager.py`), confirm a test fails, restore it, and record the result (REQ-007).
4. **Phase 4: Documentation**
   - [ ] Update `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md` section 4.9; run the docs gates (REQ-006).
5. **Phase 5: Verification and deployment hand-off**
   - [ ] Run the impact set plus `uv run pytest tests/rag -q`, `uv run mypy scripts`, `uv run ruff check`, `PYTHONPATH=scripts uv run lint-imports`, `uv run python tools/check_module_size.py`, and the coverage run with `uv run diff-cover --fail-under=90` (`rules/toolchain.md` section 7) (AC-7).
   - [ ] Hand-off to `skills/deploy/SKILL.md` for the `scripts/` and `docs/` changes: the change is committed and pushed first, and deploying is the user's decision (approval gate); `deploy.sh` rsyncs `scripts/` and `docs/` whole (REQ-001).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/rag/ingestion/test_ingester_etag_guard.py` | Unit, live guard API | `uv run pytest tests/rag/ingestion/test_ingester_etag_guard.py -q` | Green; the single guard class |
| `tests/rag/ingestion/test_ingestion_freshness.py` | Commit-level integration with SQLite | `uv run pytest tests/rag/ingestion/test_ingestion_freshness.py -q` | Green; both-`None` commit test passes |
| `scripts/rag/ingestion/etag_manager.py` | Readback and mutation | `rg -n "def update|_update_with_freshness|_log_updated" scripts/rag/ingestion/etag_manager.py`; flip `new_dt < stored_dt` once | No hit; a test fails under the mutation |
| Whole change | Type, lint, size, coverage | `uv run mypy scripts`; `uv run ruff check`; `uv run python tools/check_module_size.py`; `uv run pytest tests/rag -q --cov` then `uv run diff-cover --fail-under=90` | Green |
| `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md` | Docs gates | `uv run python tools/run_validation_gates.py` | Pass |

## Risks
- **Risk**: deleting `update()` removes a repair entry point someone intended to use → **Mitigation**: caller search shows none; the decision and its reason are recorded in the doc and in UNK-01, and `resolve_incoming` is the API a future writer would build on.
- **Risk**: retargeting loses an assertion about stale, equal, naive or malformed timestamps → **Mitigation**: the matrix is moved case by case, the assertion count is compared in the commit message, and the mutation check proves the strict comparison is still pinned.
- **Risk**: removing the module logger changes what logs at import → **Mitigation**: nothing else in the module logs; the deleted tests were the only ones patching `rag.ingestion.etag_manager.logger`.
- **Risk**: ingestrev003 and ingestrev007 touch the same freshness reads and the commit contract → **Mitigation**: ordering recorded in Scope; this Plan changes no read and no `transaction_commit.py` code.

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Move the guard matrix onto the live API | Completed | — | 20261218-143615 |  |
| 2 | Delete the mirrored class and the write path | Completed | — | 20261218-143615 |  |
| 3 | Mutation check | Completed | — | 20261218-143615 |  |
| 4 | Documentation | Completed | — | 20261218-143615 |  |
| 5 | Verification and deployment hand-off | Completed | 20261218-143645 | 20261218-143645 | Validation green: full suite 20050 passed / 1 skipped (ingestion directory 573: -8 mirrored +2 new +11 guard-matrix net), junit known failures 0, CI mypy 719 files, lint-imports 10 kept, check_module_size ALL OK, run_validation_gates all Pass. Mutation witnesses: strict-comparison flip -> 13 failed; keep-stored branch removal -> 3 failed; both restored byte-identically. Deploy hand-off: deploy.sh scripts/docs sync is an owner approval decision, not executed (same handling as ingestrev001) |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261218-103626_01_tests_rag_ingestion_test_ingester_etag_guard.py.md | 1,2 | Procedure | Completed | — | — |
| implementations/20261218-103626_02_tests_rag_ingestion_test_ingestion_freshness.py.md | 1,2 | Procedure | Completed | — | — |
| implementations/20261218-103626_03_scripts_rag_ingestion_etag_manager.py.md | 2,3 | Procedure | Completed | — | — |
| implementations/20261218-103626_04_docs_21_rag_rag_02_06_ingestion_pipeline-supporting-components.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-215046_ingestrev002_etagmanager-update-unreachable.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261217-175608
- **Evidence revision**: 6327712866db1bcc96324e36068b12f334607a5d
- **Related target files**: `scripts/rag/ingestion/etag_manager.py`, `tests/rag/ingestion/test_ingester_etag_guard.py`, `tests/rag/ingestion/test_ingestion_freshness.py`, `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-003 | Acceptance Criteria (direct is_stale_incoming tests, one class); confirmed: none exists | `tests/rag/ingestion/test_ingester_etag_guard.py` | 1, 2 | AC-2, AC-3 | `tests/rag/ingestion/test_ingester_etag_guard.py` | Confirmed by repository evidence |
| REQ-007 | Testing Expectations (mutation check) | `tests/rag/ingestion/test_ingester_etag_guard.py` | 1, 2 | AC-2, AC-3 | `tests/rag/ingestion/test_ingester_etag_guard.py` | Explicit in issue |
| REQ-004 | Required Changes (remove duplicated matrix); confirmed: TestResolveIncomingGuard mirrors it | `tests/rag/ingestion/test_ingestion_freshness.py` | 1, 2 | AC-3, AC-4 | `tests/rag/ingestion/test_ingestion_freshness.py` | Confirmed by repository evidence |
| REQ-005 | Testing Expectations (both-None keeps stored values); commit-level skip test already exists, this case does not | `tests/rag/ingestion/test_ingestion_freshness.py` | 1, 2 | AC-3, AC-4 | `tests/rag/ingestion/test_ingestion_freshness.py` | Derived from confirmed evidence |
| REQ-001 | Required Changes (Option A); confirmed: no production caller of update() | `scripts/rag/ingestion/etag_manager.py` | 2, 3 | AC-1 | `tests/rag/ingestion/test_ingester_etag_guard.py`, `tests/rag/ingestion/test_ingestion_freshness.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes (record caller set); confirmed at transaction_commit.py | `scripts/rag/ingestion/etag_manager.py` | 2, 3 | AC-1 | `tests/rag/ingestion/test_ingester_etag_guard.py`, `tests/rag/ingestion/test_ingestion_freshness.py` | Confirmed by repository evidence |
| REQ-006 | Documentation Impact; confirmed: section 4.9 names update() | `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md` | 4 | AC-5 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261218-103626 -->
