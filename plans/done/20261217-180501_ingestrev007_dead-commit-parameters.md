## Goal
- Give each document decision one owner and one honest return shape: `DocumentStore` decides registered/skip/replace, `TransactionManager.commit` executes it and owns only the in-transaction stale abort; remove the parameters and the return position that no caller observes, and log the real row id of a created document.

## Priority
Medium

## Scope
- **In-Scope** (recommendations taken in UNK-01 to UNK-04):
  - `scripts/rag/ingestion/transaction_commit.py`: a small frozen `CommitResult` (`doc_id`, `aborted_stale`) replaces the 3-tuple; delete the unused `prepared_paths` parameter of `commit`; restate the docstring so it no longer claims "same contract as `get_or_create`".
  - `scripts/rag/ingestion/document_persistence.py`: rename `DocumentStore.get_or_create` to `decide_existing_document` (it never creates), delete its unread `title` and `chunking_strategy` parameters (and with them the test-only `"text"` default), and state in its docstring that it owns the registered/skip/replace decision.
  - `scripts/rag/ingestion/ingester.py`: `commit_url_group` and `ingest_url_group` consume `CommitResult`; the success log carries the real row id of a created document instead of `-1`; the renamed method is called.
  - Characterization and new tests; the three docs.
- **Out-of-Scope**: when ingestion skips, replaces or aborts (no decision logic changes); the freshness-read consolidation and the `fetched_at`/`db` removals (ingestrev003); the `file://` predicate (ingestrev004); the `prepared_paths` parameter of `commit_url_group` (it is live: it drives post-commit routing and the IntegrityError routing); `commit_url_group` staying a public method (UNK-03); the `-1` placeholder passed to `ChunkFactory.prepare` (it is rewritten to the real id inside the transaction and is a data path, not a log); the `IntegrityError` handling; `scripts/db/`; file routing beyond its call sites.
- **Dependencies**: after the ingestrev003 Plan, which removes `fetched_at` and the per-call `db` from the same `get_or_create` signature and rewrites the same call sites in `ingester.py` and the freshness tests. Related: ingestrev002 (the live `ETagManager` API the stale guard calls).
  - **Depends on**: plans/20261217-175723_ingestrev003_freshness-query-duplication.md | phase 3 | that phase narrows the `get_or_create` and `insert` signatures and updates their call sites; this Plan renames and narrows the same method and must start from the result

## Background
The ingestion path asks two collaborators about one document. `DocumentStore.get_or_create` (`scripts/rag/ingestion/document_persistence.py`) looks up the URL, delegates to `DocumentManager.handle_existing_document` and returns one of four shapes. `TransactionManager.commit` (`scripts/rag/ingestion/transaction_commit.py`) opens `BEGIN IMMEDIATE`, re-tests `doc_id is None or replace`, applies the stale guard (`is_stale_incoming`) for a non-forced HTTP replace, deletes the old row, inserts the new one and rewrites each `PreparedChunk.doc_id`. `RagIngester.ingest_url_group` drives both through `commit_url_group`, a wrapper that also routes the files.

Verified at the evidence revision:
- `commit` returns `(doc_id, True, False)` for the stale abort and `(doc_id, False, False)` for every successful commit, so the third position is never `True`; the caller discards both outer positions (`_, skipped, _ = commit_result`).
- The docstring says "same contract as `DocumentStore.get_or_create()`" while the middle position means "already registered" in one and "the replace was aborted as stale" in the other.
- `prepared_paths` is unread in `TransactionManager.commit`. In `RagIngester.commit_url_group` it is live: it feeds `self._file_router.route(prepared_paths, [])` after a successful commit and the `STORAGE_FAILED` routing after an `IntegrityError`. The Issue asks to delete it from both; only the `commit` parameter is dead (correction).
- `commit` returns the real row id (`doc_id = new_doc_id` before the final return) and `ingest_url_group` discards it, then logs `doc_id if doc_id is not None else -1` through `IngestUrlResult.log_ingestion_result`, so every created document is logged with `doc_id=-1`; the id is already available at no cost.
- `get_or_create` reads only `url`, `lang`, `force`, `etag`, `last_modified` (and forwards `fetched_at`, removed by the ingestrev003 Plan); `title` and `chunking_strategy` are never read. The Issue names only the `chunking_strategy="text"` default; `title` is dead in the same way. The one production call passes the artifact's value for `chunking_strategy`, and the five freshness-test call sites omit it (corrected 20261218: recorded as seven; the live count in `tests/rag/ingestion/test_ingestion_freshness.py` is five — the two further matches at the evidence time were comment lines).
- Call-site counts: `tx_mgr.commit(` has 6 test call sites in `tests/rag/ingestion/test_ingestion_freshness.py` and the `TransactionManager(` constructor appears in `tests/rag/ingestion/test_ingester.py` (2 sites, around the IntegrityError tests); `get_or_create` has 5 test call sites, all in that file (corrected 20261218: `tests/rag/ingestion/test_rag_ingester.py` contains no `get_or_create` call); no test calls `commit_url_group` directly (the name appears in a docstring); `tests/rag/ingestion/test_rag_ingestion_pipeline.py` does not call `commit` (the Issue lists it for adaptation; it needs none).
- No test asserts that a created document's `chunks.doc_id` equals its `documents` row id, and none asserts the `doc_id` field of the ingestion result log.
- `docs/21_rag/rag_05_03-logging.md` carries no description of the `doc_id` field; the Issue's "documented `-1`" alternative has no existing sentence to correct. The Issue names `docs/21_rag/rag_05_06_local-file-re-ingestion.md` (underscore spelling), which does not exist; the real page is `docs/21_rag/rag_05_06-local-file-re-ingestion.md` (corrected 20261218: it exists and is a read-back reference for the freshness behavior, not a target).
- `uv run mypy scripts` reports 503 source files; the ingestion tests collect 530 tests at HEAD `632771286`; `radon cc` reports `TransactionManager.commit` at C (12), the highest in the file.
- Re-verification 20261218: `check_evidence_freshness.py` reports 21 unchanged / 0 changed — every evidence file is current. Anchors re-checked live: `commit` `:39-107` (`prepared_paths` at `:44`, unread in the body; `begin_immediate` `:59`; re-test `:61`; stale guard `:66-72`; abort return `:73`; `insert` call `:85-94`; success return `:107`); `get_or_create` `:36-84` (`title` `:40`, `chunking_strategy="text"` default `:46`); `log_ingestion_result` is a `@staticmethod` of `IngestUrlResult` at `:91-108` (its only call site `:449-456`, ternary `doc_id if doc_id is not None else -1` at `:451`; the `-1` placeholder for `ChunkFactory.prepare` is `effective_doc_id` at `:402`); decision call `:386-397`; commit call `:409`; `_, skipped, _ = commit_result` at `:434`; `commit_url_group` `:472-528` (`tx_mgr.commit` at `:499-512`, the rolled-back count is `RagIngester._rolled_back_chunks` at `:516`, the `route(prepared_paths, [])` call at `:520`). Test anchors: 6 `tx_mgr.commit(` sites at `:470`, `:500`, `:528`, `:574`, `:626`, `:682`; 5 `get_or_create` sites at `:173`, `:195`, `:218`, `:239`, `:259`; `TransactionManager(` in `test_ingester.py` at `:1464`, `:1580`. Current baselines: 563 tests collected in `tests/rag/ingestion`; `uv run mypy scripts` 500 source files; `radon cc` confirms `commit` at C (12) live; sizes re-confirmed: 5342 B, 3347 B (`document_persistence.py`), 26691 B.

## Problem
- One decision has two owners with no statement of which owns what, and the docstring claims interchangeable contracts for methods whose middle positions differ in meaning.
- A caller that reads the third position of `commit` to learn that a replace happened always gets `False`.
- Dead parameters (`prepared_paths` in `commit`, `title` and `chunking_strategy` in `get_or_create`) and a test-only default widen signatures beyond behavior.
- The ingestion log records `doc_id=-1` for every created document although the row id is returned by `commit` and dropped, so the log cannot be joined to `documents`.
- `get_or_create` never creates a row.

## Reason for Change
- The commit path is the transactional core and calls itself the single source of truth for commit integrity; its contract should not be the least clear part of the pipeline.
- Each position having one documented meaning makes the later changes to skip/replace outcomes easier to keep identical.
- The log fix needs no new API: the value is already returned.

## Implementation Intent
Pin the behavior first, then restate. Add characterization tests for the four decision shapes and both commit outcomes (and the missing `chunks.doc_id` and log assertions), run them green against the current code, then change the signatures in one pass per module. `commit` returns `CommitResult(doc_id, aborted_stale)`: the middle position of the old tuple becomes the explicit `aborted_stale`, the never-set third position disappears, and `commit_url_group` returns `CommitResult | None` (`None` stays the `IntegrityError` signal). `DocumentStore` gets the honest name `decide_existing_document`, loses its unread parameters, and its docstring states it owns the decision while `commit` only executes it and owns the abort. The success log takes `CommitResult.doc_id`; failure and skip paths keep their current ids. No skip, replace or abort condition is edited.

## Requirements
- `REQ-001`: Add a frozen `CommitResult` dataclass (`doc_id: int`, `aborted_stale: bool`) in `scripts/rag/ingestion/transaction_commit.py`; `TransactionManager.commit` returns it (`aborted_stale=True` exactly where it returned `(doc_id, True, False)`, `False` with the real row id where it returned `(doc_id, False, False)`); its docstring states each field and no longer claims a shared contract with `get_or_create`.
- `REQ-002`: Delete the `prepared_paths` parameter from `TransactionManager.commit`; `RagIngester.commit_url_group` keeps its `prepared_paths` (routing) and stops passing it into `commit`; no other behavior of `commit_url_group` changes (`None` on `sqlite3.IntegrityError`, the rolled-back count, the routing).
- `REQ-003`: Rename `DocumentStore.get_or_create` to `decide_existing_document`, delete its `title` and `chunking_strategy` parameters, and give its docstring the four return meanings plus the statement that this method owns the registered/skip/replace decision and `TransactionManager.commit` executes it; update the production call and the 5 freshness-test calls (corrected 20261218: recorded as 7); `transaction_commit.py` and `rag_02_*` docs stop naming the old method.
- `REQ-004`: `RagIngester.ingest_url_group` reads `CommitResult` (`aborted_stale` replaces the skipped flag) and logs the ingestion result with `CommitResult.doc_id` for a created or replaced document; a group that fails before commit keeps the current id (`doc_id` or `-1`); `chunks.doc_id` is unchanged.
- `REQ-005`: Tests: (a) characterization before the change, kept after: `decide_existing_document` (former `get_or_create`) returns `(None, False, False)` for an unregistered URL, `(None, True, False)` for an unchanged registered URL, `(doc_id, False, True)` for a changed one and `(doc_id, False, False)` for a reused one; `commit` for the stale abort and for the success; (b) a created document's `chunks.doc_id` equals its `documents.doc_id`; (c) the ingestion result log's `doc_id` field equals the created row id; (d) the new `CommitResult` fields are asserted at the 6 `commit` call sites.
- `REQ-006`: Mutation checks recorded as evidence: removing the `or replace` term of the insert condition and flipping the stale guard must each fail a test; if either survives, a direct test is added in this Plan.
- `REQ-007`: Docs: `rag_02_06` states the commit contract (the single owner of each decision, `CommitResult`, the abort case); `rag_02_05` states which method decides skip/replace and which executes it; `rag_05_03` states the `doc_id` field of the ingestion result log (the id of the created or replaced row; `-1` only when no row was written).

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/ingestion/transaction_commit.py` | Modify | `CommitResult`, drop the dead parameter, restate the contract | REQ-001, REQ-002; AC-1, AC-2 | Verified: returns at the abort and at the end; `prepared_paths` unread in `commit`; docstring claim of a shared contract; file is 5342 B; `commit` is C (12) by `radon` and gains no branch (checked in Step 3) | `tests/rag/ingestion/test_ingestion_freshness.py`, `tests/rag/ingestion/test_ingester.py` | Verified |
| `scripts/rag/ingestion/document_persistence.py` | Modify | Rename and narrow `get_or_create`; state the owner | REQ-003; AC-3 | Verified: `title` and `chunking_strategy` are never read in the body; `chunking_strategy="text"` default exercised only by tests; the ingestrev003 Plan changes the same signature first (checked in Step 3) | `tests/rag/ingestion/test_ingestion_freshness.py` | Verified |
| `scripts/rag/ingestion/ingester.py` | Modify | Consume `CommitResult`; log the real row id; call the renamed method | REQ-002, REQ-004; AC-2, AC-4 | Verified: `commit_url_group` routes `prepared_paths` after success and on `IntegrityError`; `_, skipped, _ = commit_result` discards the row id; log call with `doc_id if doc_id is not None else -1`; file is 26691 B (checked in Step 3) | `tests/rag/ingestion/test_ingester.py`, `tests/rag/ingestion/test_rag_ingester.py` | Verified |
| `tests/rag/ingestion/test_ingestion_freshness.py` | Modify | Characterization first; update 6 `commit` and 5 decision call sites; add the `chunks.doc_id` test and mutation-survivor tests if needed | REQ-001, REQ-003, REQ-005, REQ-006; AC-5, AC-6 | Verified: `tx_mgr.commit(` at 6 sites pass `[]` positionally as the fourth argument; `get_or_create` at 5 sites (corrected 20261218: recorded as 7) | itself | Verified |
| `tests/rag/ingestion/test_ingester.py` | Modify | Assert the result log's `doc_id` equals the created row id; adapt the IntegrityError tests if they unpack the commit tuple | REQ-004, REQ-005; AC-4 | Verified: `TransactionManager(` at two sites around the IntegrityError tests; `log_ingestion_result` has no test (checked in Step 3) | itself | Verified |
| `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md` | Modify | Commit contract, one owner per decision, the abort case | REQ-007; AC-7 | Verified: section 4.9.2 describes the stale skip and no section states the commit result (checked in Step 3) | N/A (doc confirmation) | Verified |
| `docs/21_rag/rag_02_05_ingestion_pipeline-document-manager.md` | Modify | Which method decides skip/replace and which executes it | REQ-007; AC-7 | Verified: the page describes `handle_existing_document` and does not name the store's decision method (checked in Step 3) | N/A (doc confirmation) | Verified |
| `docs/21_rag/rag_05_03-logging.md` | Modify | State the `doc_id` field of the ingestion result log | REQ-007; AC-7 | Verified: the ingester row lists log levels and contents, with no `doc_id` description (checked in Step 3) | N/A (doc confirmation) | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/rag/ingestion/chunk_preparation.py` | `ChunkFactory.prepare` receives the `-1` placeholder and the real id is substituted in the transaction; a data path left unchanged | REQ-004 |
| `scripts/rag/ingestion/file_routing.py` | `FileRouter.route` call sites keep working | REQ-002 |
| `scripts/rag/ingestion/document_manager.py` | `handle_existing_document`, the delegate of the decision method | REQ-003 |
| `tests/rag/ingestion/test_rag_ingestion_pipeline.py` | Mock-based pipeline tests; confirmed to need no adaptation because none calls `commit` | REQ-005 |
| `tests/rag/ingestion/test_rag_ingester.py` | Mocks the collaborators; must stay valid with the renamed method | REQ-003 |
| `docs/21_rag/rag_05_02-execution-guide.md` | Describes the ingestion run; read to confirm no sentence names the old method | REQ-007 |
| `pyproject.toml` | Coverage `omit` list | Validation plan |

## Acceptance Criteria
- `AC-1` (REQ-001): `TransactionManager.commit` returns `CommitResult`; its docstring states the fields and makes no cross-method contract claim; `rg -n "same contract" scripts/rag/ingestion` reports nothing.
- `AC-2` (REQ-002): `rg -n "prepared_paths" scripts/rag/ingestion/transaction_commit.py` reports nothing; `commit_url_group` still routes `prepared_paths`; the IntegrityError tests pass unmodified in their assertions.
- `AC-3` (REQ-003): `rg -n "get_or_create" scripts tests docs/21_rag` reports no hit; the decision method has no `title` or `chunking_strategy` parameter; its docstring names the four shapes and the owner statement.
- `AC-4` (REQ-004, REQ-005): the ingestion result log for a created document carries the real row id (test), a failed-before-commit group keeps its previous id, and `chunks.doc_id` equals `documents.doc_id` (test).
- `AC-5` (REQ-005): the characterization tests pass against both the old and the new code (same inputs, same outcomes) and the six `commit` call sites assert `doc_id` and `aborted_stale`.
- `AC-6` (REQ-006): both mutations fail at least one test, recorded.
- `AC-7` (REQ-007): the three docs read back intent-level; `uv run python tools/run_validation_gates.py` passes.
- `AC-8` (all): `uv run pytest tests/rag/ingestion -q` green with the recorded count delta; `uv run mypy scripts`; `uv run ruff check`; `PYTHONPATH=scripts uv run lint-imports`; `uv run python tools/check_module_size.py`; `radon cc` of `commit` not higher than C (12); `diff-cover --fail-under=90`.

## Tests
- Characterization first (Phase 1), in `tests/rag/ingestion/test_ingestion_freshness.py`: the four decision shapes through the existing `get_or_create` (the unregistered and reused shapes are added; skip and replace exist), the stale abort and the successful commit through `commit`, plus `chunks.doc_id == documents.doc_id` after a create and after a replace.
- `REQ-004`: in `tests/rag/ingestion/test_ingester.py` a created document's `log_ingestion_result` is asserted through a captured logger call (`doc_id` equals the row id read from the database); a failed-before-commit group logs its previous id.
- `REQ-001`/`REQ-005`: the six `commit` call sites assert `result.doc_id` and `result.aborted_stale` instead of unpacking a tuple.
- Mutation checks recorded as evidence: remove `or replace` from the insert condition; flip the stale guard (`not force and not local and is_stale_incoming`); if either survives, add a direct test in this Plan (a replace on an existing `doc_id` with `replace=True` must yield one row and the new content; a stale HTTP payload must abort).
- Coverage: the changed modules are measured by `diff-cover`.

## Documentation Impact
- `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md` (REQ-007): the commit contract (`CommitResult`), the single owner of each decision (the store decides; the transaction executes and aborts on a stale payload) and the abort case.
- `docs/21_rag/rag_02_05_ingestion_pipeline-document-manager.md`: the store's decision method delegates to `handle_existing_document` for an existing document; the commit executes the outcome.
- `docs/21_rag/rag_05_03-logging.md`: the `doc_id` field of the ingestion result log is the row id of the created or replaced document; `-1` only when no row was written.
- Intent-level wording; no line numbers; no new files.

## Assumptions
- No skip, replace or abort decision changes: the abort condition, the insert condition, the delete order and the `PreparedChunk.doc_id` rewrite stay as they are.
- `CommitResult` lives in `transaction_commit.py` because it has one producer and one consumer; a shared models module was rejected as a new dependency edge for two classes (UNK-02).
- `decide_existing_document` is clearer than keeping a name that promises a row creation; the rename is bounded to one production call, 5 test calls and the docs (corrected 20261218: recorded as 7; UNK-04); the plan for merging small modules (ingestrev012) may still move the method, and a rename done first costs it nothing.
- Step 8b overlap judgments: ingestrev001, 003, 004, 005 and 006 Plans edit `ingester.py` and ingestrev003 edits `document_persistence.py` and the freshness tests; this Plan is sequenced after ingestrev003 and edits other statements of `ingester.py` (the commit result handling and the result log): compatible. `tests/rag/ingestion/test_ingester.py` is also a target of the ingestrev004 (a `source_type` assertion) and ingestrev005 (a whitespace-only chunk test) Plans: different tests, compatible. ingestrev002's Plan and this one both touch `tests/rag/ingestion/test_ingestion_freshness.py` (different tests): compatible. `docs/21_rag/rag_02_05` and `rag_02_06` are also targets of ingestrev003/004 and ingestrev002/003/001 respectively, in different paragraphs: compatible.
- `scripts/`, `tests/` and `docs/` are rsynced whole by `deploy/deploy.sh`.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Is `commit`'s third return position meant for a future caller, or a copy of `get_or_create`'s shape? | Not determinable from the source; no caller reads it | Recommendation recorded and taken: remove it; `CommitResult` carries only what a caller can observe (`doc_id`, `aborted_stale`). A future caller that needs to know a replace happened already knows it: it passed `replace` | False |
| UNK-02 | Where does the commit result type live? | No document decides | Recommendation recorded and taken: in `transaction_commit.py`, next to its only producer | False |
| UNK-03 | Is `doc_id=-1` in the ingestion log an accepted convention or an oversight, and should `commit_url_group` stay public? | No document states either; the only caller of `commit_url_group` is `ingest_url_group` | Recommendation recorded and taken: oversight for a created document (fixed with the returned id); `-1` stays only where no row was written and is documented; `commit_url_group` stays public (unrelated to the contract, and a tests docstring references it) | False |
| UNK-04 | Should `get_or_create` be renamed? | The name promises a creation that never happens | Recommendation recorded and taken: rename to `decide_existing_document` after the ingestrev003 Plan, in the same pass as the contract restatement | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/ingestion/transaction_commit.py` | Modify | Medium: return type and signature of the commit | 0 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/document_persistence.py` | Modify | Medium: rename and narrowed signature | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/ingester.py` | Modify | Medium: commit result handling and log id | 4 | High (98% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_ingestion_freshness.py` | Modify | Medium: 13 call sites and new tests | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_ingester.py` | Modify | Low: log assertion | 4 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md` | Modify | Low: prose | 0 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_02_05_ingestion_pipeline-document-manager.md` | Modify | Low: prose | 0 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_05_03-logging.md` | Modify | Low: one sentence | 1 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B: eight target rows across three source modules, two test modules and three docs; the four Path B analyses ran per `skills/issue-to-plan/workflow-path-b.md`.
- Import graph: no new import edge (`CommitResult` is defined where `commit` is and imported by `ingester.py` from the module it already imports `TransactionManager` from); no cycle; `lint-imports` unaffected.
- Consumer scan: `TransactionManager.commit` has one production caller (`commit_url_group`); `commit_url_group` one (`ingest_url_group`); the decision method one (`ingest_url_group`); test consumers counted in Background.
- Data ownership: the store owns the decision; the transaction owns the write and the abort; `ingest_url_group` owns the log and the routing.
- Error handling: `sqlite3.IntegrityError` handling, the rollback count and the `None` return are unchanged; the stale abort remains inside `BEGIN IMMEDIATE`.
- Predictable fallout checks: `commit` stays at C (12) or lower (no branch added); `vulture` — no unused name remains (the removed parameters leave none; `CommitResult` fields are read); module sizes under the gate (`ingester.py` has 6077 B headroom and shrinks or stays); no pinned count asserted by tests; no covered instruction file gains text.
- Release units: none; Phase 1 only adds tests that pass on the old code, each later phase keeps the suite green.

## Implementation steps
1. **Phase 1: Characterization tests on the current code**
   - [ ] Add the shape, `chunks.doc_id` and result-log tests to `tests/rag/ingestion/test_ingestion_freshness.py` and `tests/rag/ingestion/test_ingester.py` against the current signatures (the log test records that it fails against `-1`); run them and record the baseline (REQ-005).
2. **Phase 2: Commit contract**
   - [ ] In `scripts/rag/ingestion/transaction_commit.py` add `CommitResult`, delete `prepared_paths` from `commit`, restate the docstring; update the six `commit` call sites in `tests/rag/ingestion/test_ingestion_freshness.py`; update `scripts/rag/ingestion/ingester.py` `commit_url_group` and `ingest_url_group` and log the real row id; run the ingestion tests (REQ-001, REQ-002, REQ-004).
3. **Phase 3: Decision owner**
   - [ ] In `scripts/rag/ingestion/document_persistence.py` rename and narrow the decision method and restate its docstring; update the call in `scripts/rag/ingestion/ingester.py` and the 7 call sites in `tests/rag/ingestion/test_ingestion_freshness.py`; run the ingestion tests (REQ-003).
4. **Phase 4: Mutation checks**
   - [ ] Run both mutation checks, add the direct tests if a mutation survives, record the results (REQ-006).
5. **Phase 5: Documentation**
   - [ ] Update `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md`, `docs/21_rag/rag_02_05_ingestion_pipeline-document-manager.md` and `docs/21_rag/rag_05_03-logging.md`; run the docs gates (REQ-007).
6. **Phase 6: Verification and deployment hand-off**
   - [ ] Run the impact set plus `uv run pytest tests/rag -q`, `uv run mypy scripts`, `uv run ruff check`, `PYTHONPATH=scripts uv run lint-imports`, `uv run python tools/check_module_size.py`, `uv run radon cc scripts/rag/ingestion/transaction_commit.py -s -n C`, and the coverage run with `uv run diff-cover --fail-under=90` (`rules/toolchain.md` section 7) (AC-8).
   - [ ] Hand-off to `skills/deploy/SKILL.md` for the `scripts/` and `docs/` changes: commit and push first, deploying is the user's decision (approval gate); `deploy.sh` rsyncs `scripts/` and `docs/` whole (REQ-004).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/transaction_commit.py` | Integration over in-memory SQLite | `uv run pytest tests/rag/ingestion/test_ingestion_freshness.py -q` | Green; characterization unchanged in outcomes |
| `scripts/rag/ingestion/ingester.py`, `document_persistence.py` | Ingestion tests including IntegrityError routing and the result log | `uv run pytest tests/rag/ingestion -q` | Green; log `doc_id` equals the row id |
| Readback | Removed names | `rg -n "get_or_create|same contract" scripts tests docs/21_rag`; `rg -n "prepared_paths" scripts/rag/ingestion/transaction_commit.py` | No hit |
| Complexity | `radon` | `uv run radon cc scripts/rag/ingestion/transaction_commit.py -s -n C` | `commit` not above C (12) |
| Whole change | Type, lint, import contracts, size, coverage | `uv run mypy scripts`; `uv run ruff check`; `PYTHONPATH=scripts uv run lint-imports`; `uv run python tools/check_module_size.py`; `uv run pytest tests/rag -q --cov` then `uv run diff-cover --fail-under=90` | Green |
| Docs | Docs gates | `uv run python tools/run_validation_gates.py` | Pass |

## Risks
- **Risk**: a behavior change hides inside the signature restatement → **Mitigation**: the characterization tests run on the old code first and must pass unchanged in outcome after each phase; both mutation checks are recorded.
- **Risk**: logging the real row id changes a log consumer's expectation of `-1` → **Mitigation**: no test or document pins `-1`; the field becomes joinable; the docs state the meaning.
- **Risk**: the rename touches code another Plan also edits (ingestrev003, ingestrev012) → **Mitigation**: sequenced after ingestrev003 by a structured dependency; ingestrev012's module merge is not yet scheduled and inherits the new name.
- **Risk**: `commit_url_group` unpacking changes break an IntegrityError test that builds results by hand → **Mitigation**: those tests run in Phase 2 and are adapted only in their unpacking, never in their assertions about routing and counts.

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Characterization tests on the current code | Completed | — | — | Completed 20261218: procedures 20261218-114349_01..08 landed; mutation witnesses 9 and 6 failures reverted; AC-1..AC-7 verified; AC-8 diff-cover pending batch-end measurement |
| 2 | Commit contract | Completed | — | — | Completed 20261218: procedures 20261218-114349_01..08 landed; mutation witnesses 9 and 6 failures reverted; AC-1..AC-7 verified; AC-8 diff-cover pending batch-end measurement |
| 3 | Decision owner | Completed | — | — | Completed 20261218: procedures 20261218-114349_01..08 landed; mutation witnesses 9 and 6 failures reverted; AC-1..AC-7 verified; AC-8 diff-cover pending batch-end measurement |
| 4 | Mutation checks | Completed | — | — | Completed 20261218: procedures 20261218-114349_01..08 landed; mutation witnesses 9 and 6 failures reverted; AC-1..AC-7 verified; AC-8 diff-cover pending batch-end measurement |
| 5 | Documentation | Completed | — | — | Completed 20261218: procedures 20261218-114349_01..08 landed; mutation witnesses 9 and 6 failures reverted; AC-1..AC-7 verified; AC-8 diff-cover pending batch-end measurement |
| 6 | Verification and deployment hand-off | Completed | — | — | deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261218-114349_01_scripts_rag_ingestion_transaction_commit.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261218-114349_02_scripts_rag_ingestion_document_persistence.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261218-114349_03_scripts_rag_ingestion_ingester.py.md | 2,3 | Procedure | Completed | — | — |
| implementations/20261218-114349_04_tests_rag_ingestion_test_ingestion_freshness.py.md | 1,2,3 | Procedure | Completed | — | — |
| implementations/20261218-114349_05_tests_rag_ingestion_test_ingester.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261218-114349_06_docs_21_rag_rag_02_06_ingestion_pipeline-supporting-components.md.md | 5 | Procedure | Completed | — | — |
| implementations/20261218-114349_07_docs_21_rag_rag_02_05_ingestion_pipeline-document-manager.md.md | 5 | Procedure | Completed | — | — |
| implementations/20261218-114349_08_docs_21_rag_rag_05_03-logging.md.md | 5 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-215051_ingestrev007_dead-commit-parameters.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261217-180501
- **Evidence revision**: 6327712866db1bcc96324e36068b12f334607a5d
- **Related target files**: `scripts/rag/ingestion/transaction_commit.py`, `scripts/rag/ingestion/document_persistence.py`, `scripts/rag/ingestion/ingester.py`, `tests/rag/ingestion/test_ingestion_freshness.py`, `tests/rag/ingestion/test_ingester.py`, `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md`, `docs/21_rag/rag_02_05_ingestion_pipeline-document-manager.md`, `docs/21_rag/rag_05_03-logging.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Implementation Intent (small result type, remove the meaningless third position); confirmed: third position never True | `scripts/rag/ingestion/transaction_commit.py` | 2 | AC-1, AC-2 | `tests/rag/ingestion/test_ingestion_freshness.py`, `tests/rag/ingestion/test_ingester.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes (remove prepared_paths); only the commit parameter is dead, commit_url_group's is live | `scripts/rag/ingestion/transaction_commit.py` | 2 | AC-1, AC-2 | `tests/rag/ingestion/test_ingestion_freshness.py`, `tests/rag/ingestion/test_ingester.py` | Derived from confirmed evidence |
| REQ-003 | Required Changes (restate contracts; resolve chunking_strategy default); title is dead in the same way | `scripts/rag/ingestion/document_persistence.py` | 3 | AC-3 | `tests/rag/ingestion/test_ingestion_freshness.py` | Derived from confirmed evidence |
| REQ-002 | Required Changes (remove prepared_paths); only the commit parameter is dead, commit_url_group's is live | `scripts/rag/ingestion/ingester.py` | 2, 3 | AC-2, AC-4 | `tests/rag/ingestion/test_ingester.py`, `tests/rag/ingestion/test_rag_ingester.py` | Derived from confirmed evidence |
| REQ-004 | Required Changes (record the created doc_id); confirmed: commit returns it and the caller discards it | `scripts/rag/ingestion/ingester.py` | 2, 3 | AC-2, AC-4 | `tests/rag/ingestion/test_ingester.py`, `tests/rag/ingestion/test_rag_ingester.py` | Confirmed by repository evidence |
| REQ-001 | Implementation Intent (small result type, remove the meaningless third position); confirmed: third position never True | `tests/rag/ingestion/test_ingestion_freshness.py` | 1, 2, 3 | AC-5, AC-6 | `tests/rag/ingestion/test_ingestion_freshness.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes (restate contracts; resolve chunking_strategy default); title is dead in the same way | `tests/rag/ingestion/test_ingestion_freshness.py` | 1, 2, 3 | AC-5, AC-6 | `tests/rag/ingestion/test_ingestion_freshness.py` | Derived from confirmed evidence |
| REQ-005 | Testing Expectations (characterization before and after; doc_id tests) | `tests/rag/ingestion/test_ingestion_freshness.py` | 1, 2, 3 | AC-5, AC-6 | `tests/rag/ingestion/test_ingestion_freshness.py` | Explicit in issue |
| REQ-006 | Testing Expectations (mutation check) | `tests/rag/ingestion/test_ingestion_freshness.py` | 1, 2, 3 | AC-5, AC-6 | `tests/rag/ingestion/test_ingestion_freshness.py` | Explicit in issue |
| REQ-004 | Required Changes (record the created doc_id); confirmed: commit returns it and the caller discards it | `tests/rag/ingestion/test_ingester.py` | 1 | AC-4 | `tests/rag/ingestion/test_ingester.py` | Confirmed by repository evidence |
| REQ-005 | Testing Expectations (characterization before and after; doc_id tests) | `tests/rag/ingestion/test_ingester.py` | 1 | AC-4 | `tests/rag/ingestion/test_ingester.py` | Explicit in issue |
| REQ-007 | Documentation Impact; rag_05_03 has no doc_id sentence to correct | `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md` | 5 | AC-7 | N/A | Confirmed by repository evidence |
| REQ-007 | Documentation Impact; rag_05_03 has no doc_id sentence to correct | `docs/21_rag/rag_02_05_ingestion_pipeline-document-manager.md` | 5 | AC-7 | N/A | Confirmed by repository evidence |
| REQ-007 | Documentation Impact; rag_05_03 has no doc_id sentence to correct | `docs/21_rag/rag_05_03-logging.md` | 5 | AC-7 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261218-114349 -->
