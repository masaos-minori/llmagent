## Goal

Make `tests/rag/ingestion/test_ingester_etag_guard.py` the single owner of the freshness-guard matrix over the live API (`is_stale_incoming`, `resolve_incoming`) (REQ-003, REQ-007).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-verified 20261218: the file is unchanged since the evidence revision `632771286`; `TestUpdateEtagGuard` (`:28`) holds 8 tests calling `etag_mgr.update(...)` and `TestStaleSkipLogLine` (`:125`) one log-line test, exactly the nine `update()` tests the plan's row cites (`:32-136`).
- The fixture `_make_etag_mgr` (`:18`, MagicMock db with `fetchall` seeded from a stored `fetched_at`) already fits the read-side methods; the mirrored `TestResolveIncomingGuard` cases in `test_ingestion_freshness.py:709-797` use a real SQLite helper (`_make_freshness_db`, `_seed_document`) — their assertions move here in MagicMock form, and the commit-level both-`None` case (real DB semantics) is owned by seq 02.
- Overlap judgment: `test_ingestion_freshness.py` deletions/additions (seq 02) land in the same phase pair; ingestrev003/007 target other classes of that file (recorded in the plan's re-verification notes).

## Design decisions
- One new test class owns the matrix (plan Intent: keep the file and its name; the two existing classes' guard cases retarget in place rather than being duplicated).
- `is_stale_incoming` collapses the tri-state to `bool`; direct tests pin `True` for stale and `False` for incoming-wins, equal, both-`None`, `Z`-suffix, naive, and missing stored row (plan Step 2 correction: tri-state itself is pinned through `resolve_incoming`).

## Alternatives considered
- Renaming the file to `test_etag_guard.py`: rejected in the plan Intent — nothing outside issues references the name and it already names the guard.

## Implementation
### Target file
`tests/rag/ingestion/test_ingester_etag_guard.py`

### Procedure
- Retarget each `TestUpdateEtagGuard` case from `etag_mgr.update(...)` to `is_stale_incoming(...)` (bool assertions) and/or `resolve_incoming(...)` (tuple assertions) with the same fixtures and timestamps: newer incoming, stale incoming, empty value (`ValueError`), `Z` suffix, malformed incoming (incoming subclass), malformed stored (stored subclass); drop only the assertions on `db.execute` and the INFO log line.
- Absorb the seven mirrored cases (`resolve_incoming` stale-keeps-stored, fresh-wins, both-`None` with a stored row, both-`None` without a stored row, no stored row, empty raises, malformed raises) into the single class.
- Delete `TestStaleSkipLogLine` and the module-logger patch (the log line dies with `update()` in seq 03).
- Update the module docstring line "Unit tests for ETagManager.update() stale-guard logic." to name the live guard API.
- `TestStaleSkipLogLine`'s caplog import goes when its only user is gone (ruff F401 gate).

### Method
- Phase order (plan Phase 1): this retarget lands and runs green while `update()` still exists, proving the live-API assertions hold before the deletion in seq 03.

### Details
- Mutation witness for REQ-007 (plan Phase 3): flipping `_is_stale_update`'s strict comparison `new_dt < stored_dt` (`etag_manager.py:150`) must fail at least one class test; record the run, restore, do not commit the flipped code.
- Assertion-count rule (AC-3): the number of stale/equal/naive/malformed assertions is not lower than before; record the delta in the implementation commit message.

## Compatibility considerations
- The file is not referenced by name outside issues (plan row Verified cell).
- `_make_etag_mgr` stays the shared fixture; new cases reuse it.

## Security considerations
N/A: test-only change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `tests/rag/ingestion/test_ingester_etag_guard.py` | live guard API, MagicMock db | `uv run pytest tests/rag/ingestion/test_ingester_etag_guard.py -q` | Green; single guard class (AC-2, AC-3) |
| Mutation check | REQ-007 | flip strict comparison in `etag_manager.py`, run the file, restore | At least one test fails; recorded |

## Completion criteria
- `is_stale_incoming` has direct tests for all listed outcomes and the two exception subclasses; `resolve_incoming` pins the tri-state outcomes; no `etag_mgr.update(` call remains in the file (AC-2, AC-3).

## Out of Scope
- Deleting `update()` and the module logger (seq 03); the mirrored class deletion and the commit-level test (seq 02); doc prose (seq 04).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | |
| 2 | Add/update tests per Validation plan (this file is the test owner) | Pending | — | — | |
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
- **Requirement ID**: `REQ-003` (single guard-matrix class); `REQ-007` (mutation witness)
- **Source issue**: issues/20261214-215046_ingestrev002_etagmanager-update-unreachable.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-175608_ingestrev002_etagmanager-update-unreachable.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-103626
- **Related target files**: `tests/rag/ingestion/test_ingester_etag_guard.py`
