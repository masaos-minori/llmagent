## Goal

Give `scripts/rag/ingestion/document_persistence.py` one database handle and drop the dead `fetched_at` forwarding and the injected lambda (REQ-004, REQ-005).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-verified 20261218 after the ingestrev002 batch landed: the file is unchanged since the evidence revision `632771286`; anchors hold with two corrections: `self._db` stored at `:29` and read by neither method, `get_or_create(self, db: SQLiteHelper, ...)` at `:36-48` (`db` at `:38`; `fetched_at: str` is the required keyword-only parameter at `:47`, not `:46`), the forwarding call to `handle_existing_document` at `:67-75` (not `:70-76`) with the `fetched_at` value and `lambda u: u.startswith("file://")` at `:74` (the module's only production is_file_url argument), `insert(self, db: SQLiteHelper, ...)` at `:83-93` (`db` at `:85`); `self.validate_lang` and the `SELECT doc_id` lookup use the per-call `db`; file is 3347 B.
- Construction counts re-measured after the 002 batch: `rg -c "DocumentStore\(" tests/rag/ingestion` = 26 (`test_ingester.py`) + 11 (`test_rag_ingester.py`) + 12 (`test_ingestion_freshness.py`, up from 11 — the 002 batch's two commit-level tests added one); the store and the transaction manager share one handle everywhere (checked at `test_ingester.py:1530`/`:1646` and the seven `TransactionManager(db, doc_mgr, store)` sites in `test_ingestion_freshness.py`) — UNK-02's implementation check already satisfied.
- Landing order: same commit group as seq 02's parameter deletion, seq 04 (`transaction_commit.py`) and seq 05 (`ingester.py`) — plan Phase 3 changes the producer and all callers in one boundary.

## Design decisions
- The store owns its connection: `get_or_create` and `insert` drop the `db` parameter and use `self._db` (UNK-02 recommendation, taken): production binds `DocumentStore` and `TransactionManager` to the same handle (`ingester.py:265` builds `DocumentStore(db, doc_manager)`, `TransactionManager(db, ...)` from one `db`), so every statement stays in the same transaction; dropping the per-call handle is the smaller change (13 test call sites versus 48 constructions).
- `db.store_protocols.DocumentStore` (an unrelated Protocol at `:84`) is untouched — verified no structural coupling to this class.

## Alternatives considered
- Keep the per-call `db` as a transaction-scoped handle and delete `self._db` instead: rejected — 48 constructions would change instead of 13 call sites, and no production caller ever passes a handle different from the constructor's (re-verified: `rg -n "DocumentStore\(" tests` counts 26 + 11 + 11, every store and transaction manager in `tests/rag/ingestion` shares one handle; no test builds them from different handles).

## Implementation
### Target file
`scripts/rag/ingestion/document_persistence.py`

### Procedure
- Remove the `db: SQLiteHelper` parameter from `get_or_create` (`:38`) and `insert` (`:85`); use `self._db` for the `SELECT doc_id` lookup and for `insert`'s statements.
- Remove `fetched_at` from `get_or_create`'s keyword-only parameters (`:47`) and from the forwarded `handle_existing_document` call; replace `lambda u: u.startswith("file://")` (`:74`) with nothing — the rule now lives in `handle_existing_document` (seq 02).
- Keep the `(doc_id, skip, replace)` docstring block and `validate_lang` unchanged (its four return shapes are pinned by seq 07's shape tests).

### Method
- `SQLiteHelper` import stays only if still used by annotations after the deletions; otherwise ruff F401 forces its removal (`SQLiteHelper` was imported for the dropped `db` annotations — check the `__init__` annotation first: `document_persistence.py:25` keeps it, so the import stays).

### Details
- After the change `rg -n "self._db" scripts/rag/ingestion/document_persistence.py` shows the handle used, not just stored (AC-5 readback).

## Compatibility considerations
- Callers updated in the same batch: `transaction_commit.py:85` (seq 04), `ingester.py:386` (seq 05), 5 `get_or_create` test call sites (seq 07). `insert` has no test call sites outside `TransactionManager` (re-verified: no `.insert(` in `tests/rag/ingestion/test_ingestion_freshness.py`).
- `tests/rag/ingestion/test_ingester.py`'s 26 `DocumentStore(db, doc_mgr)` constructions stay valid unchanged (constructor untouched).

## Security considerations
N/A: signature narrowing; no SQL text change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/document_persistence.py` | integration over in-memory SQLite | `uv run pytest tests/rag/ingestion/test_ingestion_freshness.py tests/rag/ingestion/test_ingester.py -q` | Green; shapes unchanged |
| Readback | rg | `rg -n "self._db" scripts/rag/ingestion/document_persistence.py`; `rg "fetched_at" scripts/rag/ingestion/document_persistence.py` | Handle used; no `fetched_at` in `get_or_create` (`insert` keeps it legitimately) (AC-4, AC-5) |
| Types | Static | `uv run mypy scripts`; `uv run ruff check` | Green (498 files today) |

## Completion criteria
- `get_or_create` takes no `db` and no `fetched_at`; `insert` takes no `db` (it keeps `fetched_at` — it writes the row; corrected at adversarial verification against plan AC-4, which only demands `get_or_create` lose `fetched_at`); `self._db` is read by both; the lambda is gone from `scripts` (AC-4, AC-5).

## Out of Scope
- The unused `title` and `chunking_strategy` parameters of `get_or_create` (ingestrev007); the commit contract (ingestrev007).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261218-151212 | 20261218-151212 | 20261218: landed in Phase 2/3 boundary; freshness + directory suites green |
| 2 | N/A: tests owned by seq 07 | N/A | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261218-152215 | 20261218-152215 | 20261218 batch-end validation: directory 580 green; full suite 20057 passed 1 skipped; diff-cover 100% (40 lines); mypy 719 files; lint-imports 10 kept; validation gates pass |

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
- **Requirement ID**: `REQ-004` (drop `fetched_at` and the lambda); `REQ-005` (one database handle)
- **Source issue**: issues/20261214-215047_ingestrev003_freshness-query-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-175723_ingestrev003_freshness-query-duplication.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-104852
- **Related target files**: `scripts/rag/ingestion/document_persistence.py`
