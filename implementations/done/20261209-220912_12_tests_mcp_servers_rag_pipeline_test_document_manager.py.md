## Goal

Add regression pins for the document-manager boundary: an invalid `limit` raises a named-key `ValueError`,
and a null `documents.title` round-trips as `None` (REQ-005 reject invalid count parameters, REQ-004
nullable `DocumentItem.title`).

## Scope
**Release unit**: N/A: not part of a release unit

- `tests/mcp_servers/rag_pipeline/test_document_manager.py`: new pins in the `list_documents` test class —
  `limit=0`, `limit=-1`, `limit=True`, and a non-int `limit` each raise `ValueError` naming `limit`.
- New null-title pin: insert a row with `title=None` and assert the returned item's `title` is `None`.
- Existing pins (`:146` empty store, `:232` `limit=2`, `:245` default limit 20) stay unchanged.

## Assumptions
- Row 8 (`scripts/mcp_servers/rag_pipeline/document_manager.py`) lands first.
- The module already runs against a real file-based SQLite database built from `_SCHEMA_SQL`
  (`tests/mcp_servers/rag_pipeline/test_document_manager.py:21-40`), whose `documents` table declares
  `title TEXT` without `NOT NULL`, matching `scripts/db/schema_sql.py:24`.
- `_insert_document()` (`:53-70`) takes `title: str = "T"`, so `title=None` is expressible without a new
  helper; the `rag_db: str` fixture supplies the database path.
- Frozen row 12 cites `test_document_manager.py:58`, `:224-232`; at HEAD `70d4833ce` the fixture helper is
  `:53-70` and the `limit` fixture pattern is `:224-245`. Frozen rows are not rewritten (Plan Freeze).

## Design decisions
- Assert `pytest.raises(ValueError, match="limit")`: the message must name the caller-facing key, which is
  the acceptance half of AC-005, while the exact sentence stays free.
- Check nullability through the returned `DocumentItem` dict key (`result[0]["title"] is None`) rather than
  through type introspection: row 5 owns the type-shape guard, and this module owns the DB round-trip.
- Parametrize the four invalid `limit` values in one test: they are one contract, and a parametrized id per
  value keeps the failure message precise.

## Alternatives considered
- Add the null-title assertion to the existing `test_respects_explicit_limit` — rejected: it would couple
  two contracts and hide a null-title failure behind a limit failure.
- Add a `limit=200` upper-bound pin here — rejected: the upper bound is the tool formatter's contract
  (`scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py:255`) and is pinned by rows 9 and 14.

## Implementation
### Target file
`tests/mcp_servers/rag_pipeline/test_document_manager.py`
### Procedure
- Add `@pytest.mark.parametrize("bad_limit", [0, -1, True, "5"])` test asserting
  `pytest.raises(ValueError, match="limit")` from `mgr.list_documents(limit=bad_limit)`.
- Add `test_null_title_round_trips` (new) inserting one document with `title=None` and asserting
  `mgr.list_documents()[0]["title"] is None`.
- Leave the existing `list_documents` and `delete_document` pins untouched.
### Method
Two new test functions in the existing class layout; no new fixture, no schema change.
### Details
- `DocumentItem` is a `TypedDict`, so `result[0]["title"]` is the access path; no dataclass field access
  exists.
- The invalid-`limit` pins must not need any inserted rows: the guard is checked before the SQL is built
  (row 8), so an empty store is a valid fixture and also proves no query runs.

## Compatibility considerations
- Test-only file; it only tightens coverage.
- Characterization note: this module was written to lock current behavior before refactors (its module
  docstring), so flipping nothing here and only adding pins keeps its guarantee set monotonic.

## Security considerations
N/A: test-only change; the pins assert that no SQL runs for an invalid count.

## Rollback considerations
N/A: revert the commit together with row 8's guard.

## Validation plan
| Check | Command | Expected outcome |
|---|---|---|
| New pins | `uv run pytest tests/mcp_servers/rag_pipeline/test_document_manager.py -k "limit or title"` | four invalid-limit pins and the null-title pin pass |
| Existing pins | `uv run pytest tests/mcp_servers/rag_pipeline/test_document_manager.py` | unchanged, green |
| Mutation check | remove the `limit` guard in `document_manager.py` locally, run the same command, then revert | the pins fail |
| Patch-target check | `uv run python tools/check_mock_patch_targets.py` | clean (no new `patch()` call is added) |

## Completion criteria
- The module fails if `list_documents()` accepts `0`, `-1`, `True`, or a non-int limit (AC-005).
- The module fails if a null `documents.title` is coerced or dropped (AC-004).
- All pre-existing pins stay green.

## Out of Scope
- `scripts/mcp_servers/rag_pipeline/document_manager.py` (row 8).
- `tests/mcp_servers/rag_pipeline/test_mcp_rag_pipeline.py` type-shape guards (row 5).
- The `fmt_list_documents()` `is_error` contract (Plan Blocker Log follow-up).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the parametrized invalid-`limit` pins | Completed | 20261210-011817 | 20261210-011817 | Closed 2026-12-10 in memo3 batch: Phase 2 landed; rows 9 and 10 verified with no edit (schema bounds and dispatch mapping already present); 1785 db+rag tests and 430 targeted tests passed; ruff/mypy(80 src)/importlinter/taxonomy clean |
| 2 | Add the null-title round-trip pin | Completed | 20261210-011817 | 20261210-011817 | Closed 2026-12-10 in memo3 batch: Phase 2 landed; rows 9 and 10 verified with no edit (schema bounds and dispatch mapping already present); 1785 db+rag tests and 430 targeted tests passed; ruff/mypy(80 src)/importlinter/taxonomy clean |
| 3 | Run the mutation check and the validation sequence (`rules/toolchain.md`) | Completed | 20261210-011817 | 20261210-011817 | Closed 2026-12-10 in memo3 batch: Phase 2 landed; rows 9 and 10 verified with no edit (schema bounds and dispatch mapping already present); 1785 db+rag tests and 430 targeted tests passed; ruff/mypy(80 src)/importlinter/taxonomy clean |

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
- **Requirement ID**: REQ-004 (nullable `DocumentItem.title`), REQ-005 (reject invalid count parameters)
- **Source issue**: `issues/20261125-093155_ragrem010_rag-contract-drift-ci.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-085855_ragrem010_rag-contract-drift-ci.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-220912
- **Related target files**: `tests/mcp_servers/rag_pipeline/test_document_manager.py`
