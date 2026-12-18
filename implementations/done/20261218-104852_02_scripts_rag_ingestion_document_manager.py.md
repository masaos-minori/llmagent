## Goal

Collapse `scripts/rag/ingestion/document_manager.py` to one stored-freshness read through the shared reader, drop the dead parameters, and fix the class docstring (REQ-003, REQ-004, REQ-006).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-verified 20261218: the file is unchanged since the evidence revision `632771286`; anchors hold: the two identical `SELECT etag, last_modified FROM documents WHERE doc_id = ?` statements at `:68-71` (file:// branch) and `:90-93` (HTTP branch), `fetched_at: str` (`:54`) unread in the body, `is_file_url: Callable[[str], bool]` (`:55`) called at `:67`, class docstring `:40-42` claiming "ETag updates", `Callable` still used by `check_consistency` (`:131`/`:154`), `_is_file_unchanged` (`:115-121`; its `vulture` findings `:117`/`:119` are out of scope), `delete_document`'s `DELETE FROM documents` at `:34`; file is 6251 B.
- Landing order: after seq 01 of this batch adds `StoredFreshness` and `read_stored_freshness` (new) to `etag_manager.py`; the `fetched_at`/is_file_url parameter deletion (this row's last step) must land together with seq 03/04/05/07 (call-site updates), per plan Phase 3 — plan Phase 2 keeps the signature and only collapses the reads.
- Measured at adversarial verification 20261218: `radon cc` baseline for `handle_existing_document` is B (10) — after collapsing the branches the grade must not exceed 10. The two reads today go through `self._db.execute(...).fetchone()` with `stored["etag"]`-style `sqlite3.Row` access; the shared reader returns `StoredFreshness` attributes instead, so the row-factory (`Row` or plain tuples) no longer matters at this call site.

## Design decisions
- Split the change in two steps inside this file (plan Phases 2 and 3): first read once through `read_stored_freshness` while the signature stays, then delete `fetched_at` and is_file_url in the Phase 3 commit with the call-site updates. `radon cc`: collapsing the branch duplication must not grow `handle_existing_document`'s complexity.
- The `file://` test becomes the inline `url.startswith("file://")` inside `handle_existing_document` (REQ-004): the smallest step that removes the lambda; the ingestrev004 Plan replaces every literal, including this one, with the named rule.

## Alternatives considered
- Keeping is_file_url as a test seam: rejected in the plan UNK-03 — a real `file://` URL string gives the same result; the seam is not needed.

## Implementation
### Target file
`scripts/rag/ingestion/document_manager.py`

### Procedure
- Import `StoredFreshness` and `read_stored_freshness` (new) from `rag.ingestion.etag_manager` (sibling import, already the pattern in `transaction_commit.py`; no cycle).
- Phase-2 shape: after the `force` early return, call `read_stored_freshness(self._db, existing_doc_id)` once; `None` returns `(existing_doc_id, False, False)` for both source kinds (today's two `stored is None` returns are identical); the file:// and HTTP branches then decide from the `StoredFreshness` attributes (`stored.etag`, `stored.last_modified`) with the same rules, logs and comments.
- Phase-3 shape: delete the `fetched_at` and is_file_url parameters (`:54-55`); replace `is_file_url(url)` with `url.startswith("file://")`; no `SELECT` of `etag`/`last_modified` remains in the file (AC-3: `rg -n "FROM documents"` shows `delete_document`'s `DELETE FROM documents` only).
- Rewrite the class docstring (`:40-42`): existing-document skip/replace decision, deletion, consistency report; no freshness write (REQ-006).

### Method
- Phase 2 runs `uv run pytest tests/rag/ingestion/test_ingestion_freshness.py -q` with the unchanged signature (matrix assertions unmodified); the Phase 3 deletion is witnessed by seq 07's call-site updates in the same commit boundary (plan Phase 3).

### Details
- Row access changes from `stored["etag"]` (sqlite3.Row) to attribute access on the dataclass; values and `NULL` handling are identical.
- The inline literal replaces the lambda's literal one-for-one, so the count of `startswith("file://")` literals in `scripts` does not grow (plan Out-of-Scope note; the ingestrev004 Plan names the rule).

## Compatibility considerations
- The only production caller is `DocumentStore.get_or_create` (`document_persistence.py:74`, seq 03); 8 test call sites (seq 07); mocks in `test_rag_ingester.py` accept the narrower signature automatically (reference file).
- `Callable` stays imported: `check_consistency` still uses it (re-verified).

## Security considerations
N/A: read consolidation; SQL text is the moved statement in `read_stored_freshness`.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/document_manager.py` | integration over in-memory SQLite | `uv run pytest tests/rag/ingestion/test_ingestion_freshness.py -q` | Green; matrix assertions unmodified (AC-3) |
| Readback | rg | `rg -n "FROM documents" scripts/rag/ingestion/document_manager.py`; `rg "lambda u: u.startswith" scripts`; `rg -n "is_file_url" scripts` | Only the DELETE; no lambda or parameter (AC-3, AC-4) |
| Module gates | Static | `uv run ruff check`; `uv run mypy scripts`; `uv run python tools/check_module_size.py`; `uv run radon cc` | Green; complexity not grown |

## Completion criteria
- One read per `handle_existing_document` call through `read_stored_freshness`; no freshness `SELECT` and no is_file_url/`fetched_at` parameter remain; docstring names the real responsibilities (AC-3, AC-4, REQ-006).

## Out of Scope
- `_is_file_unchanged`'s two unused parameters (`vulture`, separate item per plan Out-of-Scope); the named `file://` rule (ingestrev004); `get_or_create`'s other dead parameters (ingestrev007).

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
- **Requirement ID**: `REQ-003` (one read through the shared reader); `REQ-004` (drop `fetched_at`/is_file_url, inline literal); `REQ-006` (docstring)
- **Source issue**: issues/20261214-215047_ingestrev003_freshness-query-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-175723_ingestrev003_freshness-query-duplication.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-104852
- **Related target files**: `scripts/rag/ingestion/document_manager.py`
