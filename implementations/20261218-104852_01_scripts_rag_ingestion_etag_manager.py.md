## Goal

Add the single stored-freshness reader to `scripts/rag/ingestion/etag_manager.py` and make every decision read the row at most once (REQ-001, REQ-002).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-verified 20261218: the file is unchanged since the evidence revision `632771286` (`check_evidence_freshness.py`: 19 unchanged, 0 changed); anchors re-checked live and hold: `resolve_incoming` `:59-81` (reads `_stored_freshness` on the stale/both-`None` route), `is_stale_incoming` `:83-98`, `_incoming_decision` `:100-115` (raises `ValueError` at `:112` before any read), `_is_stale_update` `:117-152` (own `fetchall` at `:135`, strict comparison `new_dt < stored_dt` at `:150`), `_stored_freshness` `:154-163` (`SELECT etag, last_modified, fetched_at`, `str(fetched_at or "")` normalization); the module's only `UPDATE documents` sits at `:173` inside `_update_with_freshness` (deleted by the ingestrev002 Plan before this row lands); file is 6756 B (gate 32768 B).
- Landing order: this row lands after the ingestrev002 batch `20261218-103626` (its seq 03 deletes `update`, `_update_with_freshness`, `_log_updated` and the module logger, so line anchors shift; re-anchor by method name) and after seq 06 of this batch widens the guard fixture (plan Phase 1: tests first).
- `StoredFreshness` (new) is a frozen dataclass (`etag: str | None`, `last_modified: str | None`, `fetched_at: str`, `""` when stored `NULL` — the same normalization `_stored_freshness` does today); `read_stored_freshness` (new) issues the module's one `SELECT etag, last_modified, fetched_at FROM documents WHERE doc_id = ?` through `db.fetchall` and returns `None` when no row exists.

## Design decisions
- The reader is a module-level function, not a method: `document_manager.py` imports it without constructing an `ETagManager` (plan UNK-01 recommendation); the freshness decision stays in the class.
- Decision restructure: `resolve_incoming` and `is_stale_incoming` call `read_stored_freshness` (new) once (after the empty-`new_fetched_at` `ValueError` and the incoming-timestamp parse, so the malformed-incoming-raises-before-any-read order is preserved) and decide from the value; `_is_stale_update` and `_stored_freshness` become value-based helpers (`_stored_freshness` is replaced by the reader) so no method issues its own `SELECT` (plan Phase 1 wording "around one read").
- The stored-timestamp parse (raising `InvalidStoredTimestampError`) stays after the read. The returned tuples, the tri-state and the strict comparison are unchanged.

## Alternatives considered
- Memoizing the row on the `ETagManager` instance: rejected in the plan (instances are created per call inside the commit transaction; a cached row would outlive a delete-then-insert).

## Implementation
### Target file
`scripts/rag/ingestion/etag_manager.py`

### Procedure
- Add the frozen `StoredFreshness` (new) dataclass and `read_stored_freshness` (new) with the contract in Assumptions.
- Rewrite `resolve_incoming`: empty `new_fetched_at` raises first; parse the incoming timestamp (raising `InvalidIncomingTimestampError`) before reading; then one `read_stored_freshness` (new) call decides: incoming-wins returns the incoming tuple, stale returns the stored tuple (`None` row falls back to incoming), both-`None` returns stored when a row exists else incoming.
- Rewrite `is_stale_incoming` through the same value-based decision (both-`None` needs no read and returns `False`).
- Convert `_incoming_decision` and `_is_stale_update` to take the read value instead of issuing reads; delete `_stored_freshness` (the reader owns the statement and the `NULL` normalization).
- Keep `StoredFreshness` (new) importable without importing anything from `rag.*`: the module's imports stay `datetime`/`db.helper` only (the `shared.logger` import is gone by then via the 002 batch); `lint-imports` contracts unaffected.

### Method
- Plan Phase 1, second row: seq 06's fixture widening lands first in this batch; run the guard tests green after this row.

### Details
- `StoredFreshness` (new) `fetched_at` is typed `str` with the `""` normalization inside `read_stored_freshness` (new), not at call sites.
- Statement count: the stale `resolve_incoming` path issues 1 read where it issues 2 today (AC-2 test in seq 07); both-`None` and fresh paths issue at most 1.

## Compatibility considerations
- `transaction_commit.py` calls `is_stale_incoming`/`resolve_incoming` with unchanged signatures; the returned tuples are byte-identical in shape.
- After the 002 batch, `update()` and its helpers are already gone; this row does not delete anything else.

## Security considerations
N/A: read consolidation; no new SQL text beyond moving the existing statement into the reader.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/etag_manager.py` | guard + reader tests | `uv run pytest tests/rag/ingestion/test_ingester_etag_guard.py -q` | Green; reader and single-read behavior |
| Statement count | counting fake (seq 07) | `uv run pytest tests/rag/ingestion/test_ingestion_freshness.py -q` | AC-2 outcomes (stale = 1 read) |
| Module gates | Static | `uv run ruff check`; `uv run mypy scripts`; `uv run python tools/check_module_size.py`; `PYTHONPATH=scripts uv run lint-imports` | Green; file well under 32768 B |

## Completion criteria
- `read_stored_freshness` (new) is the module's only freshness `SELECT`; one `resolve_incoming` on a stale payload issues exactly one read; validation-order tests pass (AC-1, AC-2).

## Out of Scope
- Guard fixture widening and direct reader tests (seq 06); statement-count and shape tests (seq 07); `document_manager.py` consolidation (seq 02); docs prose (seq 08/09).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | |
| 2 | N/A: tests owned by seq 06/07 | N/A | — | — | |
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
- **Requirement ID**: `REQ-001` (reader and dataclass); `REQ-002` (at most one read per decision, validation order)
- **Source issue**: issues/20261214-215047_ingestrev003_freshness-query-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-175723_ingestrev003_freshness-query-duplication.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-104852
- **Related target files**: `scripts/rag/ingestion/etag_manager.py`
