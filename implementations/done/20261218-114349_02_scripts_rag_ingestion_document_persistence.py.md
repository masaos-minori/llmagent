## Goal

Rename DocumentStore.get_or_create to `decide_existing_document` (new), delete its unread `title` and `chunking_strategy` parameters, and state in its docstring that this method owns the registered/skip/replace decision (REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Adversarial verification 20261218 at HEAD `0ae160159`: the ingestrev003 batch has landed as assumed — the live signature is already `url`, `title`, `lang`, `force`, `*, etag=None`, `last_modified=None`, `chunking_strategy="text"` (no `db`, no `fetched_at`); live anchors: the decision method at `:36-77` (`title` at `:39`, the `chunking_strategy` default at `:45`), `insert` at `:79-96`; `title`/`chunking_strategy` confirmed unread in the body by full-file read. Live decision-test call sites are 7, not 5 (`tests/rag/ingestion/test_ingestion_freshness.py:172, :192, :213, :232, :250, :269, :294`); the plan's Implementation steps already state 7 for Phase 3.
- Superseded evidence anchors: the decision method at `:36-84` (`title` at `:40`, the test-only `chunking_strategy: str = "text"` default at `:46`); the body reads only `url`, `lang`, `force`, `etag`, `last_modified` and forwards `fetched_at` into `DocumentManager.handle_existing_document` (the `file://` predicate `lambda` is ingestrev004's target, not this row's); `title` and `chunking_strategy` are never read in the body; the `insert` method (`:86-99`) keeps its own `title`/`chunking_strategy` parameters (used by `TransactionManager.commit`); file is 3347 B.
- Landing order (plan Dependencies): this row lands in plan Phase 3, after the ingestrev003 batch `20261218-104852` has removed the `db` parameter and the `fetched_at` parameter from this same signature and rewritten its call sites; re-anchor by method name at implementation time and expect the post-003 signature (`url`, `lang`, `force`, `etag`, `last_modified` area).
- Five freshness-test call sites and one production call site reference the method name; the rename is bounded to them plus the docs (plan Assumptions, corrected count 20261218: 5 test calls).

## Design decisions
- Rename to `decide_existing_document` (new): the current name promises a row creation the method never performs; the new name names what it does — a decision (`UNK-04` taken). The new name is cited with the (new) marker at every backticked occurrence in this document, the earliest of the batch's documents that cites it.
- Parameter removal: delete `title` and the `chunking_strategy` parameter together with its `"text"` default — both are unread in the body; the production caller passes the artifact's `chunking_strategy` straight on to `commit`, which passes it to `insert`, so no behavior moves through this method.
- Docstring: keep the four return shapes and add the ownership statement — this method owns the registered/skip/replace decision; `TransactionManager.commit` executes the decision and owns only its in-transaction stale abort.

## Alternatives considered
- Keeping the name and only fixing the docstring: rejected (`UNK-04` taken) — a name that promises creation is the defect the Issue names; the rename is bounded and ingestrev012's later module merge inherits it at no extra cost.

## Implementation
### Target file
`scripts/rag/ingestion/document_persistence.py`

### Procedure
- Rename the method and re-anchor by name; delete the `title` and `chunking_strategy` parameters (and the `"text"` default) from the signature; restate the docstring per Design decisions.
- Do not touch `insert`, `validate_lang` or the `handle_existing_document` delegation.

### Method
- Plan Phase 3; land after the ingestrev003 batch's `document_persistence.py` row; run the ingestion tests together with seq 03 (the production call) and seq 04 (the test calls).

### Details
- The four-shape docstring wording must match `REQ-005(a)`'s shapes: `(None, False, False)` unregistered, `(None, True, False)` registered-unchanged, `(doc_id, False, True)` replace, `(doc_id, False, False)` reused.

## Compatibility considerations
- `transaction_commit.py`'s docstring stops naming the old method in seq 01; `docs/21_rag` pages stop naming it in seq 06/07 (AC-3 readback: `rg -n "get_or_create" scripts tests docs/21_rag` reports nothing after the whole batch lands).
- The method's return shape (a 3-tuple) is unchanged in this row; only `commit`'s return type changes (seq 01).

## Security considerations
N/A: rename and parameter removal; decision logic untouched.

## Rollback considerations
N/A: revert the commit (seq 03/04 call sites must revert with it).

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/document_persistence.py` | freshness-test characterization shapes | `uv run pytest tests/rag/ingestion/test_ingestion_freshness.py -q` | Green; same outcomes as the Phase 1 baseline (AC-5) |
| Readback | rg | `rg -n "get_or_create" scripts tests docs/21_rag` | No hits after the full batch (AC-3) |
| Gates | Static | `uv run mypy scripts`; `uv run ruff check`; `uv run python tools/check_module_size.py` | Green |

## Completion criteria
- The method is named `decide_existing_document` (new), has no `title` or `chunking_strategy` parameter and no `"text"` default, its docstring names the four shapes and the ownership statement, and no get_or_create reference remains in `scripts`, `tests` or `docs/21_rag` (AC-3).

## Out of Scope
- `insert` and its parameters; `validate_lang`; the `file://` predicate lambda (ingestrev004 batch `20261218-110544`); the `db`/`fetched_at` removal (ingestrev003 batch `20261218-104852`); `commit`'s return type (seq 01); call-site updates (seq 03/04).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Implemented 20261218: mutation witnesses recorded; gates and mypy pass; directory suite 591 passed |
| 2 | N/A: test owner is seq 04 | N/A | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | Implemented 20261218: mutation witnesses recorded; gates and mypy pass; directory suite 591 passed |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation owned by seq 06/07 |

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
- **Requirement ID**: `REQ-003` (honest name, narrow signature, ownership statement)
- **Source issue**: issues/20261214-215051_ingestrev007_dead-commit-parameters.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-180501_ingestrev007_dead-commit-parameters.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-114349
- **Related target files**: `scripts/rag/ingestion/document_persistence.py`
