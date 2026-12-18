## Goal

Widen the guard fixture to three-column rows and add direct `read_stored_freshness` tests in `tests/rag/ingestion/test_ingester_etag_guard.py` (REQ-001, REQ-007).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-verified 20261218: the file is unchanged since the evidence revision `632771286`; the fixture `_make_etag_mgr` (`:18-26`) seeds `db.fetchall.return_value = [(stored_fetched_at,)]` — a one-column row the shared three-column read cannot index, exactly why the plan widens it here.
- Landing order: first row of this batch (plan Phase 1: "widen the fixture and add the reader tests ... first; run the ETag guard tests green"), and after the ingestrev002 batch `20261218-103626` has retargeted the file's tests to the live API (`is_stale_incoming`, `resolve_incoming`) — the widening applies to the retargeted fixture.
- The widened fixture returns `[(etag, last_modified, fetched_at)]` when a stored row exists and `[]` when it does not; the stored-timestamp tests keep their meaning (the reader exposes the stored value the decision parses).

## Design decisions
- The reader tests live in this file because the fixture lives here (plan Tests section: "direct `read_stored_freshness` tests in `test_ingester_etag_guard.py` using the widened three-column fixture"); the statement-count tests live in `test_ingestion_freshness.py` (seq 07) because their counting wrapper wraps the real SQLite fake there.

## Alternatives considered
- Keeping the one-column fixture and giving `read_stored_freshness` a second one-column read path: rejected — one statement, one row shape (REQ-001); the plan's Risk 3 mitigation is to widen the fixture in Phase 1.

## Implementation
### Target file
`tests/rag/ingestion/test_ingester_etag_guard.py`

### Procedure
- Widen `_make_etag_mgr` to seed three-column rows (new signature carrying the stored `etag`, `last_modified` and `fetched_at` values, e.g. `_make_etag_mgr(stored_fetched_at, stored_etag=None, stored_last_modified=None, doc_id=42)`), returning `[]` when no stored row is requested.
- Add direct reader tests (`test_read_stored_freshness_returns_row` (new), `test_read_stored_freshness_missing_row_returns_none` (new), `test_read_stored_freshness_null_fetched_at_normalizes_to_empty` (new)) calling `read_stored_freshness` (new) against the MagicMock db (`AC-1`: existing row, missing row `None`, `NULL` `fetched_at` becomes `""`).
- Keep the retargeted guard tests (002 batch) green with the widened fixture; their timestamp fixtures stay unchanged.

### Method
- Land before seq 01 within this batch (plan Phase 1 ordering): the widened fixture is green against the current one-column code path only for the guard tests that do not read stored values; the reader tests land with seq 01 in the same phase boundary.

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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | |
| 2 | Add/update tests per Validation plan (this file is a test owner) | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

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
