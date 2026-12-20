## Goal
- Read a document's stored freshness through one typed reader used by both the skip/replace decision and the freshness resolution, make one freshness decision cost at most one read, and delete the plumbing that carries no behavior: the unused `fetched_at` parameter, the injected `is_file_url` lambda and the stored-versus-per-call database handle duplication in `DocumentStore`.

## Priority
Medium

## Scope
- **In-Scope**:
  - `scripts/rag/ingestion/etag_manager.py`: add a frozen `StoredFreshness` (`etag`, `last_modified`, `fetched_at`) and one reader function `read_stored_freshness(db, doc_id)` returning `StoredFreshness | None`; make `_stored_freshness` and `_is_stale_update` consume a value read once per decision instead of issuing their own statements.
  - `scripts/rag/ingestion/document_manager.py`: `handle_existing_document` reads through the shared reader once (the two identical statements collapse), drops the `fetched_at` and `is_file_url` parameters, and the class docstring stops claiming "ETag updates".
  - `scripts/rag/ingestion/document_persistence.py`: `DocumentStore.get_or_create` drops the now-dead `fetched_at` and the per-call `db` parameter, `insert` drops the per-call `db` parameter, and the stored handle `self._db` is the single database handle.
  - Call-site updates in `scripts/rag/ingestion/transaction_commit.py` (`insert` call) and `scripts/rag/ingestion/ingester.py` (`get_or_create` call).
  - Tests and docs for the above.
- **Out-of-Scope**: skip/replace outcomes and guard rules; the exception types; the `file://` scheme rule itself (the ingestrev004 Plan names and centralizes it; this Plan leaves exactly one inline `startswith("file://")` literal in `document_manager.py` where the lambda was, so the count of literals does not grow); the unused `title` and `chunking_strategy` parameters of `get_or_create` and the commit contract (ingestrev007); the unused `existing_last_modified`/`new_last_modified` parameters of `DocumentManager._is_file_unchanged` (reported by `vulture`, not named by the Issue; proposed as a separate item); `scripts/db/` (no schema, view or `SQLiteHelper` change; `db.store_protocols.DocumentStore` is an unrelated Protocol with the same name).
- **Dependencies**: sequenced after the ingestrev002 Plan (it deletes `ETagManager.update` and retargets `test_ingester_etag_guard.py`, whose fixtures this Plan then widens); before the ingestrev004 Plan (which replaces the literal left in `document_manager.py`). Related: ingestrev007 (the commit contract and `get_or_create` parameters).
  - **Depends on**: plans/20261217-175608_ingestrev002_etagmanager-update-unreachable.md | phase all | the ETagManager write path and the mirrored guard test class are deleted there, so this consolidation does not cover code that is being removed and the guard test fixture is widened once

## Background
The stored freshness row (`documents.etag`, `last_modified`, `fetched_at`) is read at the evidence revision by four statements in two modules:
- `scripts/rag/ingestion/document_manager.py` `handle_existing_document`: the same `SELECT etag, last_modified FROM documents WHERE doc_id = ?` in the `file://` branch (`:68-71`) and again in the HTTP branch (`:90-93`).
- `scripts/rag/ingestion/etag_manager.py` `_is_stale_update` (`SELECT fetched_at`) and `_stored_freshness` (`SELECT etag, last_modified, fetched_at`).
- One `resolve_incoming` call reads the row twice when incoming is stale (`_incoming_decision` -> `_is_stale_update`, then `_stored_freshness`); it reads once when both validators are `None` or incoming wins.

Dead plumbing verified at the same revision:
- `handle_existing_document` declares `fetched_at: str` and never reads it; `DocumentStore.get_or_create` receives `fetched_at` only to forward it, so after the first deletion it is dead in `get_or_create` too (the Issue lists only the first).
- The only production `is_file_url` argument is the inline `lambda u: u.startswith("file://")` (`document_persistence.py:74`); tests pass `lambda u: False` for HTTP URLs (7 sites) and one `startswith` lambda for a `file://` URL (`test_ingestion_freshness.py:664`). No `is_file_url` function exists.
- `DocumentStore.__init__` stores `self._db` (`document_persistence.py:29`) and neither method reads it; `get_or_create` and `insert` take an explicit `db`. In production both handles are the same object (`ingester.py:265` builds `DocumentStore(db, doc_manager)` and `TransactionManager(db, ...)` from one `db`).
- `DocumentManager`'s docstring says "ETag updates" (`document_manager.py:40`) though the class writes no freshness.

Step 2 corrections to the Issue's wording:
- Line numbers drifted by a few lines in `etag_manager.py` and `document_persistence.py`; the cited statements and parameters exist.
- `tests/rag/ingestion/test_ingester_etag_guard.py` is a target the Issue does not list: its fixture returns one-column rows (`[(stored_fetched_at,)]`), which a three-column shared read cannot index; the fixture is widened here.
- `DocumentStore(db, doc_mgr)` is constructed at 48 test sites (26 in `test_ingester.py`, 11 each in `test_rag_ingester.py` and `test_ingestion_freshness.py`), while `get_or_create` has 5 test call sites and `insert` none outside `TransactionManager`; dropping the per-call `db` is the smaller change and is chosen (UNK-02).
- The Issue's testing expectation "characterization test that pins the three skip/replace outcomes for each of the four `get_or_create` return shapes" is partly present: the matrix is exercised in `TestGetOrCreateDocumentFreshness` and the `handle_existing_document` tests; the missing shapes are listed in Tests.
- `DocumentManager.handle_existing_document` reads outside the commit transaction (it runs in `get_or_create`, before `commit`); only the `ETagManager` reads run inside `BEGIN IMMEDIATE`. The consolidation keeps each read where it is.
- `uv run vulture --min-confidence 80 scripts/rag/ingestion` reports `document_manager.py:117` and `:119` (`existing_last_modified`, `new_last_modified` of `_is_file_unchanged`); `uv run mypy scripts` reports 503 source files; the ingestion tests collect 530 tests at HEAD `632771286`.
- Step 2/3 re-verification (20261218, per `rules/ai-execution.md` Adversarial Verification): all 19 evidence files are unchanged since the evidence revision `632771286` (`check_evidence_freshness.py`: unchanged 19, changed 0); all cited anchors re-checked live and hold (`document_manager.py` statements `:68-71`/`:90-93`, params `:54`/`:55`, docstring `:40`, `Callable` still used at `:131`/`:154`, `_is_file_unchanged` `:115-121`, `vulture` `:117`/`:119` reproduced; `document_persistence.py` `self._db` `:29`, `db` params `:38`/`:85`, lambda `:74`; `transaction_commit.py` `insert(self._db` `:85-86`; `ingester.py` `:265`/`:386-395`, 26691 B; `etag_manager.py` 6756 B, the module's only `UPDATE documents` at `:173` inside `_update_with_freshness`; `store_protocols.py:84` Protocol; 26/11/11 `DocumentStore(` constructions). Findings corrected in this Plan: (a) `get_or_create` has 5 test call sites, all in `test_ingestion_freshness.py` (`:173`, `:195`, `:218`, `:239`, `:259`; all pass `db` and the required `fetched_at` keyword), not 7 — the "7 sites" at Background `is_file_url` name the 7 `lambda u: False` `handle_existing_document` sites and are correct; Phase 3 and Affected areas said 15 call sites: the number is 13. (b) AC-3 contradicted itself: with the shared reader in `etag_manager.py`, no `SELECT` of `etag`/`last_modified` remains in `document_manager.py`; the read-back (only `delete_document`'s `DELETE FROM documents` `:34` matches `FROM documents`) is authoritative and AC-3 and REQ-003 are corrected. (c) Baseline drift: `tests/rag/ingestion` collects 563 today and `uv run mypy scripts` reports 500 files; `AC-8` corrected.

## Problem
- Four statements project one row three different ways, so "what is stored" has no single representation and a change to a freshness column or to `NULL` handling must be applied in four places.
- One `resolve_incoming` call on a stale payload makes two round trips to the same row inside the commit transaction.
- Two identical statements sit in two branches of one method.
- `handle_existing_document` and `get_or_create` accept `fetched_at` that nothing reads; `DocumentStore` holds a handle nothing reads and also takes a handle per call, so a reader cannot tell which one is the transaction's.
- A `Callable` argument whose only production value is an inline lambda hides the scheme rule the decision depends on.

## Reason for Change
- Divergence risk of four projections of one row; avoidable work on the write path.
- Inert parameters and fields make the contract wider than the behavior, which readers mistake for a requirement.
- The rule that `file://` payloads are judged differently must be visible in the decision code and named once by the ingestrev004 Plan.

## Implementation Intent
Consolidate first, delete second, as the Issue instructs. Add `StoredFreshness` and `read_stored_freshness` next to `ETagManager` (the freshness owner; `document_manager.py` imports it, and `etag_manager.py` imports nothing from the ingestion package, so no cycle). The reader goes through `db.fetchall` because both the production `SQLiteHelper` and the test fakes provide it and a row indexes by position under either row factory. Then rewrite the `ETagManager` decision to read once and compare a value, collapse the branches of `handle_existing_document` around one read, and delete the dead parameters and the duplicate handle. The injected predicate is replaced by one direct `startswith("file://")` test inside `handle_existing_document`: it is the smallest step that removes the lambda, and the ingestrev004 Plan replaces every literal, including this one, with the named rule. Add the statement-count test after the consolidation.

## Requirements
- `REQ-001`: Add `StoredFreshness` (frozen dataclass: `etag`, `last_modified`, `fetched_at`, with `fetched_at` normalized to `""` when stored `NULL`, as `_stored_freshness` does today) and `read_stored_freshness(db, doc_id) -> StoredFreshness | None` to `scripts/rag/ingestion/etag_manager.py`: one `SELECT etag, last_modified, fetched_at FROM documents WHERE doc_id = ?` through `db.fetchall`, `None` when no row exists.
- `REQ-002`: `ETagManager` issues at most one statement per decision call: `resolve_incoming` and `is_stale_incoming` read the row once through `read_stored_freshness` and decide from that value; the order of validation is preserved (empty `new_fetched_at` raises `ValueError` before any read; a malformed incoming timestamp raises `InvalidIncomingTimestampError` before any read; a malformed stored timestamp raises `InvalidStoredTimestampError` after the read); both-`None` payloads read at most once and never parse; the strict `new_dt < stored_dt` comparison, the tri-state and the returned tuples are unchanged.
- `REQ-003`: `DocumentManager.handle_existing_document` reads the row once through `read_stored_freshness`; no `SELECT` of `etag`/`last_modified` remains in `document_manager.py` — the single such statement is owned by `read_stored_freshness` in `etag_manager.py` (Data ownership); the `file://` and HTTP rules (`_is_file_unchanged`, validator equality) and the returned `(doc_id, skip, replace)` tuples, logs and comments stay identical.
- `REQ-004`: Remove the `fetched_at` and `is_file_url` parameters from `handle_existing_document`; the `file://` test is one inline `url.startswith("file://")` (to be replaced by the ingestrev004 Plan); `rg "lambda u: u.startswith" scripts` returns nothing; remove `fetched_at` from `DocumentStore.get_or_create` because it becomes dead there; update `ingester.py` to match.
- `REQ-005`: `DocumentStore` has one database handle: `self._db`; `get_or_create` and `insert` drop their per-call `db` parameter; `TransactionManager.commit` calls `self._doc_store.insert(...)` without a handle. Resolved against the transaction boundary: production binds the store and the transaction manager to the same `db`, so every statement stays in the same transaction (UNK-02); tests that construct the two with different handles are listed and fixed at implementation.
- `REQ-006`: The `DocumentManager` class docstring describes its actual responsibilities (existing-document skip/replace decision, deletion, consistency report; no freshness write).
- `REQ-007`: Tests: the existing freshness matrix stays green without weakening; widen the `test_ingester_etag_guard.py` fixture to three-column rows; add a statement-count test (one `resolve_incoming` on a stale payload issues exactly one freshness read; both-`None` and fresh also one at most); add direct tests for `read_stored_freshness` (row, missing row, `NULL` `fetched_at`); add the missing characterization cases for the four `get_or_create` shapes, including "not registered" and "reused as-is".
- `REQ-008`: Docs: `rag_02_05` states where stored freshness is read and that the class writes none; `rag_02_06` states the single shared read; wording intent-level.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/ingestion/etag_manager.py` | Modify | Add `StoredFreshness` and `read_stored_freshness`; decide from one read | REQ-001, REQ-002; AC-1, AC-2 | Verified: reads in `_is_stale_update` and `_stored_freshness`; `_incoming_decision` calls `_is_stale_update`; the module imports only `db.helper` and `shared.logger`, so adding the reader creates no cycle; 6756 B (checked in Step 3) | `tests/rag/ingestion/test_ingester_etag_guard.py`, `tests/rag/ingestion/test_ingestion_freshness.py` | Verified |
| `scripts/rag/ingestion/document_manager.py` | Modify | One read, collapsed branches, drop `fetched_at` and `is_file_url`, fix the docstring | REQ-003, REQ-004, REQ-006; AC-3, AC-4 | Verified: two identical statements at `:68-71` and `:90-93`; `fetched_at` unused in the body; `Callable` is still imported for `check_consistency` (checked in Step 3) | `tests/rag/ingestion/test_ingestion_freshness.py` | Verified |
| `scripts/rag/ingestion/document_persistence.py` | Modify | Drop the lambda, `fetched_at` and the per-call `db`; keep `self._db` | REQ-004, REQ-005; AC-4, AC-5 | Verified: lambda at `:74`; `self._db` stored at `:29` and unread; `get_or_create` forwards `fetched_at` only (checked in Step 3) | `tests/rag/ingestion/test_ingestion_freshness.py` | Verified |
| `scripts/rag/ingestion/transaction_commit.py` | Modify | `insert` is called without a per-call handle | REQ-005; AC-5 | Verified: `self._doc_store.insert(self._db, ...)` at `:85`; the stale-guard and resolve calls stay unchanged (checked in Step 3) | `tests/rag/ingestion/test_ingestion_freshness.py` | Verified |
| `scripts/rag/ingestion/ingester.py` | Modify | `get_or_create` call without `db` and `fetched_at` | REQ-004, REQ-005; AC-4, AC-5 | Verified: call at `:386` passes `db` and `fetched_at=first_data.fetched_at`; `DocumentStore(db, doc_manager)` at `:265`; file is 26691 B (the ingestrev001 Plan also edits this file; see Design) (checked in Step 3) | `tests/rag/ingestion/test_rag_ingester.py`, `tests/rag/ingestion/test_ingester.py` | Verified |
| `tests/rag/ingestion/test_ingester_etag_guard.py` | Modify | Widen the fixture to three-column rows and add reader and statement-count tests | REQ-007; AC-2, AC-6 | Verified: `_make_etag_mgr` sets `db.fetchall.return_value = [(stored_fetched_at,)]`; the file is also a target of the ingestrev002 Plan (checked in Step 3) | itself | Verified |
| `tests/rag/ingestion/test_ingestion_freshness.py` | Modify | Update 8 `handle_existing_document` and 5 `get_or_create` call sites; add the missing shape and statement-count tests | REQ-003, REQ-004, REQ-005, REQ-007; AC-3, AC-4, AC-6 | Verified: real calls at `:402`, `:420`, `:430`, `:448`, `:657`, `:827`, `:847`, `:862` pass `fetched_at` and a lambda; `get_or_create` calls at `:173`, `:195`, `:218`, `:239`, `:259` pass `db` and the required `fetched_at` keyword (checked in Step 3) | itself | Verified |
| `docs/21_rag/rag_02_05_ingestion_pipeline-document-manager.md` | Modify | Where stored freshness is read; the class writes no freshness | REQ-008; AC-7 | Verified: section on `handle_existing_document` describes the skip and replace rules; no sentence names the read or the dead parameters (checked in Step 3) | N/A (doc confirmation) | Verified |
| `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md` | Modify | Section 4.9: one shared freshness read by the decision and the resolution | REQ-008; AC-7 | Verified: section 4.9 describes the guard; the ingestrev002 Plan also edits this section (checked in Step 3) | N/A (doc confirmation) | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/db/helper.py` | `SQLiteHelper.fetchall` is the read API the shared reader uses; must not change | REQ-001 |
| `scripts/db/store_protocols.py` | Defines an unrelated `DocumentStore` Protocol with the same name; read to confirm no structural coupling | REQ-005 |
| `tests/rag/ingestion/test_ingester.py` | 26 `DocumentStore(db, doc_mgr)` constructions that must stay valid unchanged | REQ-005 |
| `tests/rag/ingestion/test_rag_ingester.py` | Mocks `DocumentManager`/`DocumentStore`; confirms the mocked calls accept the narrower signatures | REQ-004, REQ-005 |
| `docs/21_rag/rag_05_06_local-file-re-ingestion.md` | Documents the `file://` hash comparison that the unchanged outcome must keep | REQ-003 |
| `pyproject.toml` | Coverage `omit` list | Validation plan |

## Acceptance Criteria
- `AC-1` (REQ-001): `read_stored_freshness` has direct tests for an existing row, a missing row (`None`) and a `NULL` `fetched_at` (`""`).
- `AC-2` (REQ-002): a statement-count test through a counting fake database shows one `resolve_incoming` on a stale payload issues exactly one freshness read (two before); fresh, both-`None` and no-stored-row calls issue at most one; the validation-order tests (empty value and malformed incoming raise before any read) pass.
- `AC-3` (REQ-003): no `SELECT` of `etag`/`last_modified` remains in `document_manager.py` (`rg -n "FROM documents" scripts/rag/ingestion/document_manager.py` shows `delete_document`'s `DELETE FROM documents` statement only); the existing `file://` unchanged/changed, HTTP validator match/absence matrix passes unmodified in its assertions.
- `AC-4` (REQ-004): `handle_existing_document` has no `fetched_at` and no `is_file_url` parameter; `rg "lambda u: u.startswith" scripts` returns nothing; `get_or_create` has no `fetched_at`.
- `AC-5` (REQ-005): `DocumentStore.get_or_create` and `insert` take no `db`; `rg -n "self._db" scripts/rag/ingestion/document_persistence.py` shows it used; `TransactionManager.commit` and `RagIngester` call sites compile under `uv run mypy scripts`.
- `AC-6` (REQ-007): the four `get_or_create` return shapes each have a test; the guard fixture is three-column.
- `AC-7` (REQ-008): both docs read back intent-level; `uv run python tools/run_validation_gates.py` passes.
- `AC-8` (all): `uv run pytest tests/rag/ingestion -q` green with the recorded count delta (563 today, before the added tests); `uv run mypy scripts` (500 files); `uv run ruff check`; `PYTHONPATH=scripts uv run lint-imports`; `uv run python tools/check_module_size.py`; `diff-cover --fail-under=90`.

## Tests
- `REQ-002`: a counting wrapper over the freshness fake (`_FreshnessSQLiteHelper` subclass counting `fetchall` calls that select from `documents`) in `test_ingestion_freshness.py`: stale payload -> 1; fresh payload -> 1; both-`None` with a stored row -> 1; both-`None` with no row -> 1; plus a test that a malformed incoming timestamp performs 0 reads.
- `REQ-001`: direct `read_stored_freshness` tests in `test_ingester_etag_guard.py` using the widened three-column fixture.
- `REQ-003`: the existing matrix in `TestGetOrCreateDocumentFreshness` and the `handle_existing_document` tests stays green; only call signatures change.
- `REQ-007`: add the `get_or_create` shape tests that do not exist yet: not registered -> `(None, False, False)`; registered and reused as-is -> `(doc_id, False, False)` (stored row missing between lookup and decision is the only route; construct with a stub manager) and keep the existing skip and replace cases.
- Mutation checks recorded as evidence: make `read_stored_freshness` always return `None` — the stale tests must fail; re-introduce a second read in `resolve_incoming` — the statement-count test must fail.
- Coverage: the changed source modules are measured by `diff-cover`.

## Documentation Impact
- `docs/21_rag/rag_02_05_ingestion_pipeline-document-manager.md`: state that `handle_existing_document` reads the stored `etag`/`last_modified` through the single shared freshness reader and that the class performs no freshness write (REQ-008).
- `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md` section 4.9: one stored-freshness read shared by the skip/replace decision and the resolution; at most one read per decision.
- Intent-level wording; no line numbers; no new documents; no config change.

## Assumptions
- Semantics stay identical: every skip/replace outcome, log line, exception and returned tuple is unchanged; only who reads the row and what signatures say changes.
- The shared reader lives in `etag_manager.py` because freshness is its concern and `document_manager.py` already needs nothing else from it; a separate module was rejected (UNK-01) as one more module for a 20-line function in a package under review for fewer modules (ingestrev012).
- `ETagManager` decides from a value read once; it does not memoize on the instance, because instances are created per call inside the commit transaction and a cached row would outlive a delete-then-insert.
- Production binds `DocumentStore` and `TransactionManager` to the same handle, so removing the per-call `db` does not move any statement out of its transaction (UNK-02).
- Step 8b overlap judgments: ingestrev001 Plan edits `ingester.py` (cache wiring in `__init__`, `ingest_url_group` reads, `ingest_all`) while this Plan edits the `get_or_create` call inside `ingest_url_group`: compatible, different statements, any order. ingestrev002 Plan edits `etag_manager.py`, `test_ingester_etag_guard.py`, `test_ingestion_freshness.py` and `rag_02_06`: sequenced, this Plan implements after it; the mirrored class and the `update()` tests are gone by then. The shared docs are compatible: different paragraphs of section 4.9.
- Re-verification overlap status (20261218): the ingestrev002 Plan's procedures are generated (batch `20261218-103626`) — this Plan's implementation must land after batch `20261218-103626` lands, as this Dependency states; its `etag_manager.py` row lands after 002's seq 03 (deletions and docstrings), its `test_ingester_etag_guard.py` row widens the fixture of the re-targeted file 002's seq 01 creates, and its `test_ingestion_freshness.py` row edits call sites 002's seq 02 leaves in place (002 deletes `TestResolveIncomingGuard` `:709-797` and adds one commit-level test near `:493-590` — different regions). The ingestrev001 Plan's procedures (batch `20261218-101924`) edit `ingester.py` `__init__`/`ingest_all`/alias sites and re-point `test_rag_ingester.py:649` — compatible with this Plan's `:265`/`:386` statements, any order. `rag_02_06` section 4.9: 002 seq 04 rewrites the intro and `4.9.1` end, this Plan adds the single-shared-read sentence in the intro area, 001 seq 09 adds its sentence at the end of `4.9.2` — different paragraphs, re-anchor by heading in any landing order.
- `scripts/`, `tests/` and `docs/` are rsynced whole by `deploy/deploy.sh`.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Where does the shared freshness read live: `DocumentManager`, `ETagManager` or a new module? | No document decides ownership | Recommendation recorded and taken: `etag_manager.py`, next to the freshness decision; `document_manager.py` imports it. No new module, no cycle (the module imports only `db.helper` and `shared.logger`) | False |
| UNK-02 | Is `DocumentStore` meant to own its connection, or is the per-call `db` a deliberate transaction-scoped handle? | No document states the intent; both handles are the same object in production | Recommendation recorded and taken: own the connection (drop the per-call `db`), because it shrinks the change (7 test calls versus 48 constructions) and the commit transaction already holds the same handle. At implementation run `rg -n "DocumentStore\(" tests` and confirm no test builds the store and the transaction manager from different handles; if one does, that test is fixed to share one handle | False |
| UNK-03 | Is the `is_file_url` parameter an intentional test seam? | Tests pass lambdas, one of them for a `file://` URL | Resolved: the tests only reproduce the URL classification; a real `file://` URL string gives the same result, so the seam is not needed. Recommendation taken: remove it | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/ingestion/etag_manager.py` | Modify | Medium: new reader and single-read decision | 0 | High (92% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/document_manager.py` | Modify | Medium: branches collapsed, signature narrowed | 0 | High (94% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/document_persistence.py` | Modify | Medium: signatures narrowed | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/transaction_commit.py` | Modify | Low: one call argument | 0 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/ingester.py` | Modify | Low: one call | 4 | High (98% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_ingester_etag_guard.py` | Modify | Medium: fixture widened | 0 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_ingestion_freshness.py` | Modify | Medium: 13 call sites | 1 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_02_05_ingestion_pipeline-document-manager.md` | Modify | Low: prose | 0 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md` | Modify | Low: prose | 0 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B: nine target rows across five source modules, two test modules and two docs; the four Path B analyses ran per `skills/issue-to-plan/workflow-path-b.md`.
- Import graph: `document_manager.py` gains an import of `rag.ingestion.etag_manager` (a sibling already imported by `transaction_commit.py`); `etag_manager.py` imports no ingestion module; no cycle; no `lint-imports` contract names these modules.
- Consumer scan: `handle_existing_document` is called by `DocumentStore.get_or_create` only (production) plus 8 real test calls and mocks; `get_or_create` by `RagIngester.ingest_url_group` plus 7 test calls; `DocumentStore.insert` by `TransactionManager.commit` only; `ETagManager` by `TransactionManager.commit` only (after the ingestrev002 Plan).
- Data ownership: `read_stored_freshness` owns the one statement and the `NULL` normalization; `ETagManager` owns the decision; `DocumentManager` owns the skip/replace rule over the value; `TransactionManager` owns the transaction.
- Error handling: validation order is pinned by tests (REQ-002); a `sqlite3` error from the read propagates exactly as from the previous reads.
- Predictable fallout checks: `radon` — `handle_existing_document` loses branch duplication so its complexity must not grow (measured at the implementation); `vulture` — the removed parameters leave no new unused name; the two `vulture` findings in `_is_file_unchanged` are not addressed here; module sizes all under the gate; no pinned count asserted by tests; no covered instruction file gains text.
- Release units: none; Phase 1 adds code with no callers changed, each later phase keeps the suite green.

## Implementation steps
1. **Phase 1: Shared reader and single-read decision**
   - [ ] In `scripts/rag/ingestion/etag_manager.py` add `StoredFreshness` and `read_stored_freshness`, rewrite `resolve_incoming`, `is_stale_incoming`, `_incoming_decision`, `_is_stale_update` and `_stored_freshness` around one read; widen the fixture and add the reader tests in `tests/rag/ingestion/test_ingester_etag_guard.py` first; run the ETag guard tests green (REQ-001, REQ-002).
2. **Phase 2: Collapse the document-manager reads**
   - [ ] In `scripts/rag/ingestion/document_manager.py` read once through the shared reader, share the branch prefix, fix the class docstring; keep the signature for now; run `uv run pytest tests/rag/ingestion/test_ingestion_freshness.py -q` (REQ-003, REQ-006).
3. **Phase 3: Delete the dead plumbing**
   - [ ] Remove `fetched_at` and `is_file_url` from `handle_existing_document`, `fetched_at` and the per-call `db` from `DocumentStore.get_or_create`, the per-call `db` from `DocumentStore.insert` (`scripts/rag/ingestion/document_manager.py`, `scripts/rag/ingestion/document_persistence.py`), update `scripts/rag/ingestion/transaction_commit.py` and `scripts/rag/ingestion/ingester.py` and the 13 call sites in `tests/rag/ingestion/test_ingestion_freshness.py`; run `uv run mypy scripts` and the ingestion tests (REQ-004, REQ-005).
4. **Phase 4: Statement-count and shape tests, mutation checks**
   - [ ] Add the statement-count and missing `get_or_create` shape tests in `tests/rag/ingestion/test_ingestion_freshness.py` (after the consolidation, per the Issue), run both mutation checks and record them (REQ-007).
5. **Phase 5: Documentation**
   - [ ] Update `docs/21_rag/rag_02_05_ingestion_pipeline-document-manager.md` and `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md`; run the docs gates (REQ-008).
6. **Phase 6: Verification and deployment hand-off**
   - [ ] Run the impact set plus `uv run pytest tests/rag -q`, `uv run mypy scripts`, `uv run ruff check`, `PYTHONPATH=scripts uv run lint-imports`, `uv run python tools/check_module_size.py`, and the coverage run with `uv run diff-cover --fail-under=90` (`rules/toolchain.md` section 7) (AC-8).
   - [ ] Hand-off to `skills/deploy/SKILL.md` for the `scripts/` and `docs/` changes: commit and push first, deploying is the user's decision (approval gate); `deploy.sh` rsyncs `scripts/` and `docs/` whole (REQ-004).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/etag_manager.py` | Unit with widened fixtures | `uv run pytest tests/rag/ingestion/test_ingester_etag_guard.py -q` | Green; reader and single-read tests |
| `scripts/rag/ingestion/document_manager.py`, `document_persistence.py` | Integration over in-memory SQLite | `uv run pytest tests/rag/ingestion/test_ingestion_freshness.py -q` | Green; matrix unmodified; statement-count test |
| Dead plumbing removal | Readback | `rg -n "lambda u: u.startswith|is_file_url" scripts`; `rg -n "FROM documents" scripts/rag/ingestion/document_manager.py` | No lambda or parameter; no freshness `SELECT` in the manager |
| `scripts/rag/ingestion/ingester.py`, `transaction_commit.py` | Pipeline tests | `uv run pytest tests/rag/ingestion -q` | Green |
| Whole change | Type, lint, import contracts, size, coverage | `uv run mypy scripts`; `uv run ruff check`; `PYTHONPATH=scripts uv run lint-imports`; `uv run python tools/check_module_size.py`; `uv run pytest tests/rag -q --cov` then `uv run diff-cover --fail-under=90` | Green; threshold met |
| Docs | Docs gates | `uv run python tools/run_validation_gates.py` | Pass |

## Risks
- **Risk**: a changed read order alters which error surfaces first → **Mitigation**: validation order is pinned by explicit tests (empty value and malformed incoming before any read, malformed stored after it).
- **Risk**: a test builds `DocumentStore` and `TransactionManager` with different handles and the per-call `db` removal moves a statement → **Mitigation**: UNK-02's implementation check; such a test is changed to share one handle, with the reason recorded.
- **Risk**: a three-column read breaks mocks that return one-column rows → **Mitigation**: the fixture is widened in Phase 1 and the ETag guard tests run before anything else changes.
- **Risk**: overlapping plans edit the same files (ingestrev001, 002, 004, 007) → **Mitigation**: ordering and compatibility recorded in Assumptions; this Plan leaves one literal for ingestrev004 and leaves `get_or_create`'s other dead parameters for ingestrev007.

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Shared reader and single-read decision | Completed | — | 20261218-152223 |  |
| 2 | Collapse the document-manager reads | Completed | — | 20261218-152223 |  |
| 3 | Delete the dead plumbing | Completed | — | 20261218-152223 |  |
| 4 | Statement-count and shape tests, mutation checks | Completed | — | 20261218-152223 |  |
| 5 | Documentation | Completed | — | 20261218-152223 |  |
| 6 | Verification and deployment hand-off | Completed | — | — | 20261218: verification complete (full suite 20057 passed / 1 skipped; diff-cover 100%; mypy 719 files; validation gates pass; mutation witnesses recorded). Deployment hand-off (deploy.sh sync to /opt/llm/) awaits owner approval: step stays Pending.; deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261218-104852_01_scripts_rag_ingestion_etag_manager.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261218-104852_02_scripts_rag_ingestion_document_manager.py.md | 2,3 | Procedure | Completed | — | — |
| implementations/20261218-104852_03_scripts_rag_ingestion_document_persistence.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261218-104852_04_scripts_rag_ingestion_transaction_commit.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261218-104852_05_scripts_rag_ingestion_ingester.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261218-104852_06_tests_rag_ingestion_test_ingester_etag_guard.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261218-104852_07_tests_rag_ingestion_test_ingestion_freshness.py.md | 3,4 | Procedure | Completed | — | — |
| implementations/20261218-104852_08_docs_21_rag_rag_02_05_ingestion_pipeline-document-manager.md.md | 5 | Procedure | Completed | — | — |
| implementations/20261218-104852_09_docs_21_rag_rag_02_06_ingestion_pipeline-supporting-components.md.md | 5 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-215047_ingestrev003_freshness-query-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261217-175723
- **Evidence revision**: 6327712866db1bcc96324e36068b12f334607a5d
- **Related target files**: `scripts/rag/ingestion/etag_manager.py`, `scripts/rag/ingestion/document_manager.py`, `scripts/rag/ingestion/document_persistence.py`, `scripts/rag/ingestion/transaction_commit.py`, `scripts/rag/ingestion/ingester.py`, `tests/rag/ingestion/test_ingester_etag_guard.py`, `tests/rag/ingestion/test_ingestion_freshness.py`, `docs/21_rag/rag_02_05_ingestion_pipeline-document-manager.md`, `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Implementation Intent (one stored-freshness read); confirmed: four statements | `scripts/rag/ingestion/etag_manager.py` | 1 | AC-1, AC-2 | `tests/rag/ingestion/test_ingester_etag_guard.py`, `tests/rag/ingestion/test_ingestion_freshness.py` | Confirmed by repository evidence |
| REQ-002 | Problem (two round trips per decision) and Acceptance Criteria (at most one read); confirmed at etag_manager.py | `scripts/rag/ingestion/etag_manager.py` | 1 | AC-1, AC-2 | `tests/rag/ingestion/test_ingester_etag_guard.py`, `tests/rag/ingestion/test_ingestion_freshness.py` | Confirmed by repository evidence |
| REQ-003 | Problem (two identical statements in one method); confirmed at document_manager.py | `scripts/rag/ingestion/document_manager.py` | 2, 3 | AC-3, AC-4 | `tests/rag/ingestion/test_ingestion_freshness.py` | Confirmed by repository evidence |
| REQ-004 | Problem (dead fetched_at, injected lambda); get_or_create.fetched_at is a derived consequence | `scripts/rag/ingestion/document_manager.py` | 2, 3 | AC-3, AC-4 | `tests/rag/ingestion/test_ingestion_freshness.py` | Derived from confirmed evidence |
| REQ-006 | Required Changes (docstring); confirmed: claims ETag updates | `scripts/rag/ingestion/document_manager.py` | 2, 3 | AC-3, AC-4 | `tests/rag/ingestion/test_ingestion_freshness.py` | Confirmed by repository evidence |
| REQ-004 | Problem (dead fetched_at, injected lambda); get_or_create.fetched_at is a derived consequence | `scripts/rag/ingestion/document_persistence.py` | 3 | AC-4, AC-5 | `tests/rag/ingestion/test_ingestion_freshness.py` | Derived from confirmed evidence |
| REQ-005 | Required Changes (store handle or per-call db, not both); confirmed: self._db unread | `scripts/rag/ingestion/document_persistence.py` | 3 | AC-4, AC-5 | `tests/rag/ingestion/test_ingestion_freshness.py` | Confirmed by repository evidence |
| REQ-005 | Required Changes (store handle or per-call db, not both); confirmed: self._db unread | `scripts/rag/ingestion/transaction_commit.py` | 3 | AC-5 | `tests/rag/ingestion/test_ingestion_freshness.py` | Confirmed by repository evidence |
| REQ-004 | Problem (dead fetched_at, injected lambda); get_or_create.fetched_at is a derived consequence | `scripts/rag/ingestion/ingester.py` | 3 | AC-4, AC-5 | `tests/rag/ingestion/test_rag_ingester.py`, `tests/rag/ingestion/test_ingester.py` | Derived from confirmed evidence |
| REQ-005 | Required Changes (store handle or per-call db, not both); confirmed: self._db unread | `scripts/rag/ingestion/ingester.py` | 3 | AC-4, AC-5 | `tests/rag/ingestion/test_rag_ingester.py`, `tests/rag/ingestion/test_ingester.py` | Confirmed by repository evidence |
| REQ-007 | Testing Expectations; guard fixture widening is a derived consequence | `tests/rag/ingestion/test_ingester_etag_guard.py` | 1 | AC-2, AC-6 | `tests/rag/ingestion/test_ingester_etag_guard.py` | Derived from confirmed evidence |
| REQ-003 | Problem (two identical statements in one method); confirmed at document_manager.py | `tests/rag/ingestion/test_ingestion_freshness.py` | 3, 4 | AC-3, AC-4, AC-6 | `tests/rag/ingestion/test_ingestion_freshness.py` | Confirmed by repository evidence |
| REQ-004 | Problem (dead fetched_at, injected lambda); get_or_create.fetched_at is a derived consequence | `tests/rag/ingestion/test_ingestion_freshness.py` | 3, 4 | AC-3, AC-4, AC-6 | `tests/rag/ingestion/test_ingestion_freshness.py` | Derived from confirmed evidence |
| REQ-005 | Required Changes (store handle or per-call db, not both); confirmed: self._db unread | `tests/rag/ingestion/test_ingestion_freshness.py` | 3, 4 | AC-3, AC-4, AC-6 | `tests/rag/ingestion/test_ingestion_freshness.py` | Confirmed by repository evidence |
| REQ-007 | Testing Expectations; guard fixture widening is a derived consequence | `tests/rag/ingestion/test_ingestion_freshness.py` | 3, 4 | AC-3, AC-4, AC-6 | `tests/rag/ingestion/test_ingestion_freshness.py` | Derived from confirmed evidence |
| REQ-008 | Documentation Impact | `docs/21_rag/rag_02_05_ingestion_pipeline-document-manager.md` | 5 | AC-7 | N/A | Explicit in issue |
| REQ-008 | Documentation Impact | `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md` | 5 | AC-7 | N/A | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261218-104852 -->
