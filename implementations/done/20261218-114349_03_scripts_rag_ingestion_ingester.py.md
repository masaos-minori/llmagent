## Goal

Make `scripts/rag/ingestion/ingester.py` consume the new commit contract: `commit_url_group` returns `CommitResult` or `None`, `ingest_url_group` reads `aborted_stale` instead of unpacking a tuple, and the ingestion result log carries the real row id of a created or replaced document (REQ-002, REQ-004).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Adversarial verification 20261218 at HEAD `0ae160159`: the "unchanged" claim is stale (ingestrev001/003/004/005/006 batches edited the file), and the size is 28033 B (headroom 4735 B under the 32768 B gate, not 6077 B), but all anchors hold with drift: decision call `doc_store.get_or_create(` at `:414-422`; `effective_doc_id` at `:428`; commit call `self.commit_url_group(` at `:436-452` (`prepared_paths` arg at `:443`); `commit_result is None` handling at `:453-460`; `_, skipped, _ = commit_result` at `:461`; abort warning and skip return at `:462-470`; the embedding-failure else branch at `:471-474`; the only `log_ingestion_result` call at `:476-483` with the ternary at `:477`; `commit_url_group` at `:494-546` (return annotation `tuple[int | None, bool, bool] | None` at `:511`, docstring naming the 3-tuple at `:513`, `result: tuple[...] = tx_mgr.commit(` at `:524`, the `prepared_paths` positional argument at `:530`, `IntegrityError` handling with `self._rolled_back_chunks += len(prepared_chunks)` at `:536-542`, `self._file_router.route(prepared_paths, [])` at `:545`).
- Superseded evidence anchors: `ingest_url_group` decision call `doc_store.get_or_create(` at `:386-397`; `effective_doc_id` at `:402`; commit call `self.commit_url_group(` at `:409-425`; `commit_result is None` handling at `:426-433`; `_, skipped, _ = commit_result` at `:434`; the abort warning and skip return at `:435-441`; the embedding-failure else branch at `:442-446`; the only `log_ingestion_result` call at `:449-456` with the ternary `doc_id if doc_id is not None else -1` at `:451`; `commit_url_group` at `:472-528` (return annotation `tuple[int | None, bool, bool] | None` at `:489`, `result: tuple[int | None, bool, bool] = tx_mgr.commit(` at `:500`, the `prepared_paths` positional argument at `:505`, `IntegrityError` handling with `self._rolled_back_chunks += len(prepared_chunks)` at `:513-519`, `self._file_router.route(prepared_paths, [])` at `:520`); file is 26691 B (headroom 6077 B under the 32768 B gate).
- The skip path (`:398-401`), the `STORAGE_FAILED` path (`:426-433`) and the aborted-stale path (`:435-441`) return before the log call, so only the commit-success path and the embedding-failure path reach it — the design below needs no new control flow.
- Cross-batch on this file: the ingestrev001 batch `20261218-101924` edits `ingest_all` for the cache lifetime, the ingestrev003 batch `20261218-104852` the decision and `insert` call sites, the ingestrev004 batch `20261218-110544` the `:100` predicate expression, the ingestrev005 batch `20261218-111732` the `:181-183` construction, and the ingestrev006 batch `20261218-113112` three capacity docstrings; this row touches the commit result handling and the result log — different statements, any landing order (plan Assumptions). Re-anchor by method name; the 003 batch must land before this row for the call shape (plan Dependencies).

## Design decisions
- `commit_url_group` keeps its `prepared_paths` parameter (live: `:520` routing and the `IntegrityError` routing at `:517-519`) but stops passing it to `commit` (REQ-002); its return annotation becomes `CommitResult` | `None` with `None` still the `IntegrityError` signal (plan Implementation Intent).
- `ingest_url_group` tracks the id to log: initialize a `logged_doc_id` (new) from `doc_id` where `effective_doc_id` is computed (`:402` area); after a successful, non-aborted commit set it to `commit_result.doc_id`; the log call at `:451` then falls back to `-1` only when no id was ever assigned. A created document logs its new row id, a replaced one the replacement row id, an embedding-failed group keeps `doc_id` or `-1` (REQ-004).
- `_, skipped, _ = commit_result` becomes a direct `commit_result.aborted_stale` test (`:434`); the warning text and the skip return stay identical.
- The decision call switches to `decide_existing_document` and drops the `title` and `chunking_strategy` arguments (after the 003 batch has already dropped `db` and `fetched_at` from that call).

## Alternatives considered
- Re-reading `doc_id` after the commit via a DB query: rejected — the id is already returned by `commit` at no cost (plan Background).
- Logging `effective_doc_id` (`-1`) unchanged and only documenting it: rejected in the Issue review — the log cannot be joined to `documents` while created rows log `-1`.

## Implementation
### Target file
`scripts/rag/ingestion/ingester.py`

### Procedure
- `commit_url_group`: change the return annotation (`:489`) and the docstring sentence naming the 3-tuple (`:490`); change the `result` annotation (`:500`) and delete the `prepared_paths` argument from the `tx_mgr.commit` call (`:505`).
- `ingest_url_group`: rename the decision call and drop its `title`/`chunking_strategy` arguments; add the `logged_doc_id` (new) handling per Design decisions; replace the unpack at `:434` with the `aborted_stale` test; update the log call's first argument (`:451`).
- Re-anchor by method name; do not change the skip, replace, abort, `IntegrityError` or routing conditions.

### Method
- Plan Phase 2 (commit consumption) and Phase 3 (decision call), together with seq 01 and seq 02 respectively; run the ingestion tests after each phase.

### Details
- `log_ingestion_result` itself (`:91-108`, a `@staticmethod` of `IngestUrlResult`) is not edited: only the value passed at `:451` changes (REQ-004).
- `ChunkFactory.prepare` keeps receiving `effective_doc_id` with the `-1` placeholder (`:402`, `:405-406`): the rewrite to the real id happens inside the transaction and is a data path, not the log (plan Out-of-Scope).

## Compatibility considerations
- The existing tests that assert skip/replace/`STORAGE_FAILED` outcomes through `ingest_url_group` keep passing: only the value in the `doc_id` log field changes for created documents (`test_ingester.py`'s new assertion is seq 05).
- `_, skipped, _` is the only tuple unpack of a commit result in production code (`:434`); after this row no code in the repository unpacks the old shape (the test unpacks are adapted in seq 04).

## Security considerations
N/A: contract consumption; transaction behavior unchanged.

## Rollback considerations
N/A: revert the commit (seq 01 must revert with it — producer and consumer).

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/ingester.py` | ingestion suites incl. IntegrityError routing and the result log | `uv run pytest tests/rag/ingestion -q` | Green; log `doc_id` equals the row id (AC-4) |
| Readback | rg | `rg -n "commit_result|_, skipped" scripts/rag/ingestion/ingester.py` | `aborted_stale` read directly; no tuple unpack remains |
| Size | gate | `uv run python tools/check_module_size.py` | Under 32768 B (file shrinks or stays) |
| Gates | Static | `uv run mypy scripts`; `uv run ruff check` | Green |

## Completion criteria
- `commit_url_group` returns `CommitResult` or `None` and no longer passes `prepared_paths` into `commit`; `ingest_url_group` reads `aborted_stale` and logs the committed row id for a created or replaced document; failure and skip paths keep their current ids (AC-2, AC-4).

## Out of Scope
- `log_ingestion_result`'s body; `effective_doc_id`'s placeholder use in `ChunkFactory.prepare`; `commit_url_group` becoming private (`UNK-03`: it stays public); `scripts/db/`; file routing beyond its call arguments.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Implemented 20261218: mutation witnesses recorded; gates and mypy pass; directory suite 591 passed |
| 2 | N/A: test owners are seq 04/05 | N/A | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | Implemented 20261218: mutation witnesses recorded; gates and mypy pass; directory suite 591 passed |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation owned by seq 06/07/08 |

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
- **Requirement ID**: `REQ-002` (consumer of the commit contract); `REQ-004` (real row id in the result log)
- **Source issue**: issues/20261214-215051_ingestrev007_dead-commit-parameters.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-180501_ingestrev007_dead-commit-parameters.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-114349
- **Related target files**: `scripts/rag/ingestion/ingester.py`
