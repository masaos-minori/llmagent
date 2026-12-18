## Goal

Widen the guard fixture to three-column rows and add direct `read_stored_freshness` tests in `tests/rag/ingestion/test_ingester_etag_guard.py` (REQ-001, REQ-007).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-verified 20261218 after the ingestrev002 batch `20261218-103626` landed: the file is the rewritten guard-matrix file (`TestFreshnessGuardMatrix`, 21 tests), not the evidence-revision file. The fixture `_make_etag_mgr` (`:18-40`, signature `_make_etag_mgr(stored_fetched_at, doc_id=42, stored_etag="stored-etag", stored_last_modified="stored-lm")`) already dispatches on the SQL text: a one-column `[(stored_fetched_at,)]` for the `SELECT fetched_at FROM documents` read, a three-column `[(stored_etag, stored_last_modified, stored_fetched_at)]` otherwise, and `[]` when `stored_fetched_at` is `None` (missing row). The plan's fixture widening is therefore already half satisfied.
- Landing order (corrected at adversarial verification): the widening landed with the 002 batch; this row's remaining work — collapsing the fixture to the single three-column shape (the one-column `_is_stale_update` branch is dead once seq 01 lands) and adding the three direct reader tests — lands in the same Phase 1 boundary as seq 01, with the fixture simplification after seq 01's rewrite.
- The widened fixture returns `[(etag, last_modified, fetched_at)]` when a stored row exists and `[]` when it does not; the stored-timestamp tests keep their meaning (the reader exposes the stored value the decision parses).

## Design decisions
- The reader tests live in this file because the fixture lives here (plan Tests section: "direct `read_stored_freshness` tests in `test_ingester_etag_guard.py` using the widened three-column fixture"); the statement-count tests live in `test_ingestion_freshness.py` (seq 07) because their counting wrapper wraps the real SQLite fake there.

## Alternatives considered
- Keeping the one-column fixture and giving `read_stored_freshness` a second one-column read path: rejected — one statement, one row shape (REQ-001); the plan's Risk 3 mitigation is to widen the fixture in Phase 1.

## Implementation
### Target file
`tests/rag/ingestion/test_ingester_etag_guard.py`

### Procedure
- After seq 01, simplify `_make_etag_mgr` to seed three-column rows only: `[(stored_etag, stored_last_modified, stored_fetched_at)]` for the reader's `SELECT etag, last_modified, fetched_at FROM documents WHERE doc_id = ?` and `[]` when no stored row is requested; the one-column `_is_stale_update` dispatch branch is deleted with the method's own read. Keep the existing signature.
- Add direct reader tests (`test_read_stored_freshness_returns_row` (new), `test_read_stored_freshness_missing_row_returns_none` (new), `test_read_stored_freshness_null_fetched_at_normalizes_to_empty` (new)) calling `read_stored_freshness` (new) against a MagicMock db (`AC-1`: existing row, missing row `None`, `NULL` `fetched_at` becomes `""`). Note (adversarial verification): the fixture's `stored_fetched_at=None` models a missing row, not a stored row with a `NULL` `fetched_at`; the `NULL` test seeds its own `db.fetchall` return `[(etag, last_modified, None)]` (or an equivalent fixture override) rather than reusing that sentinel.
- Keep the retargeted guard tests (002 batch) green with the widened fixture; their timestamp fixtures stay unchanged.

### Method
- Same Phase 1 boundary as seq 01 (plan Phase 1 ordering): the widened fixture already exists from the 002 batch, so seq 01's rewrite runs against it first; this row's edits — deleting the now-dead one-column fixture branch and adding the reader tests — follow seq 01 within the boundary, keeping the guard matrix green throughout.

### Details
- The MagicMock `fetchall` receives the reader's SQL text; assertions may pin the three-column `SELECT` by parameter, not by full SQL string (docs-free test style per `rules/coding.md`).

## Compatibility considerations
- The plan's Dependency: after the 002 batch the file owns the live guard matrix; this row extends that ownership with the reader tests rather than a new class.
- `InvalidIncomingTimestampError` / `InvalidStoredTimestampError` imports (`:13-16`) stay: malformed-stored tests exercise the parse-after-read order (AC-2).

## Security considerations
N/A: test-only change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `tests/rag/ingestion/test_ingester_etag_guard.py` | unit with MagicMock db | `uv run pytest tests/rag/ingestion/test_ingester_etag_guard.py -q` | Green; three reader tests pass (AC-1, AC-6) |
| Suite delta | directory run | `uv run pytest tests/rag/ingestion -q` | Green with the recorded count delta (3 added) |

## Completion criteria
- The fixture returns three-column rows; the three direct reader tests exist and pass; the guard matrix tests stay green (AC-1, AC-2, AC-6).

## Out of Scope
- The counting wrapper and statement-count tests (seq 07); `etag_manager.py` restructure (seq 01).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261218-145814 | 20261218-145814 | 20261218: fixture collapsed to three-column single read; 3 direct reader tests added; file 24 tests green |
| 2 | Add/update tests per Validation plan (this file is a test owner) | Completed | 20261218-151525 | 20261218-151525 | 20261218: 3 direct read_stored_freshness tests added (row, missing row, NULL fetched_at); file 24 tests green |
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
- **Requirement ID**: `REQ-001` (direct reader tests); `REQ-007` (fixture widening)
- **Source issue**: issues/20261214-215047_ingestrev003_freshness-query-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-175723_ingestrev003_freshness-query-duplication.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-104852
- **Related target files**: `tests/rag/ingestion/test_ingester_etag_guard.py`
