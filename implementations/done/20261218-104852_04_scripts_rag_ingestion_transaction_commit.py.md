## Goal

Call `DocumentStore.insert` without a per-call database handle in `scripts/rag/ingestion/transaction_commit.py` (REQ-005).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-verified 20261218: the file is unchanged since the evidence revision `632771286`; the call `self._doc_store.insert(self._db, url, ...)` sits at `:85-86`; the freshness guard (`is_stale_incoming`, `:69`) and `resolve_incoming` (`:82`-area) calls stay unchanged (plan row evidence re-checked).
- Landing order: same commit group as seq 03 (`insert` loses its `db` parameter in `document_persistence.py`) — producer and caller change together (plan Phase 3).

## Design decisions
- Only the `insert` call loses the `self._db` argument; the transaction itself (`BEGIN IMMEDIATE` through the same helper) and the `ETagManager` guard calls are untouched (REQ-002 of the plan's Design: `TransactionManager` owns the transaction).

## Alternatives considered
- Keeping the handle to make the transaction scope explicit at the call site: rejected in UNK-02 — the store and the manager are bound to the same handle in production (`ingester.py:265`/`:266`-area), so the per-call argument conveyed no extra truth.

## Implementation
### Target file
`scripts/rag/ingestion/transaction_commit.py`

### Procedure
- Delete the `self._db,` argument from the `self._doc_store.insert(...)` call (`:86`); every other statement in the file stays byte-identical.

### Method
- Plan Phase 3; run the freshness suite after the change (`uv run pytest tests/rag/ingestion/test_ingestion_freshness.py -q`).

### Details
- `self._db` remains used by the guard calls and the transaction control, so no import or attribute becomes unused.

## Compatibility considerations
- `insert` has no test call sites outside this method (re-verified), so no test edits are needed for this row; the commit-level tests in `tests/rag/ingestion/test_ingestion_freshness.py` exercise it through `commit`.
- After the ingestrev002 batch, `ETagManager` already has only the two live methods this file calls (dependency recorded in the plan).

## Security considerations
N/A: argument removal; transaction boundaries unchanged.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/transaction_commit.py` | commit-level integration | `uv run pytest tests/rag/ingestion/test_ingestion_freshness.py -q` | Green (AC-5) |
| Types | Static | `uv run mypy scripts` | Green: the narrowed `insert` signature type-checks at the call site |

## Completion criteria
- `commit` calls `self._doc_store.insert(...)` without a handle and the commit-level freshness tests pass unchanged (AC-5).

## Out of Scope
- The dead commit parameters (ingestrev007); the guard logic.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261218-151212 | 20261218-151212 | 20261218: landed in Phase 2/3 boundary; freshness + directory suites green |
| 2 | N/A: covered by existing commit-level tests (seq 07 file) | N/A | — | — | |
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
- **Requirement ID**: `REQ-005` (one database handle; caller side)
- **Source issue**: issues/20261214-215047_ingestrev003_freshness-query-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-175723_ingestrev003_freshness-query-duplication.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-104852
- **Related target files**: `scripts/rag/ingestion/transaction_commit.py`
