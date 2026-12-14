# One freshness row, four queries: consolidate the stored-freshness read and its dead plumbing

## Priority
Medium

## Summary
The stored freshness of a document (`documents.etag`, `documents.last_modified`,
`documents.fetched_at`) is read through four separate SQL statements in two modules, and the
decision API around those reads carries parameters and fields no caller uses. Consolidate the
read into one owner and delete the dead plumbing.

## Background
The freshness decision is split across three collaborators created per ingestion
(`scripts/rag/ingestion/ingester.py:263-264`): `DocumentManager` decides skip/replace,
`DocumentStore` looks up and inserts the row, and `ETagManager` decides which freshness values
to persist inside `TransactionManager.commit`. The split was introduced step by step: the
freshness write moved out of `DocumentManager` into the commit transaction
(`issues/done/20261106-073538_raging002_etag-updated-before-reingestion.md`, recorded in the
code comment at `scripts/rag/ingestion/document_manager.py:105-106`), and `ETagManager` grew its
own reads at the same time.

Verified 2026-12-14, the stored freshness row is read by:

1. `scripts/rag/ingestion/document_manager.py:68-71` — `SELECT etag, last_modified FROM
   documents WHERE doc_id = ?` (the `file://` branch of `handle_existing_document`).
2. `scripts/rag/ingestion/document_manager.py:90-93` — the same statement again (the HTTP
   branch of the same method).
3. `scripts/rag/ingestion/etag_manager.py:133-135` — `SELECT fetched_at FROM documents WHERE
   doc_id = ?` inside `_is_stale_update`.
4. `scripts/rag/ingestion/etag_manager.py:156-163` — `SELECT etag, last_modified, fetched_at
   FROM documents WHERE doc_id = ?` in `_stored_freshness`.

(3) and (4) both run for one `resolve_incoming` call: `_incoming_decision` calls
`_is_stale_update` (`:115`), and when incoming does not win `resolve_incoming` reads the row
again through `_stored_freshness` (`:78`).

## Problem
- Two identical statements sit in the two branches of one method
  (`document_manager.py:67-107`), so the branch shape duplicated a query that has no reason to
  differ.
- One freshness decision performs two round trips to the same row inside one transaction
  (`etag_manager.py:115` then `:78`), and the two reads project different column sets, so the
  "what is stored" fact has no single representation.
- Dead plumbing travels with the decision:
  - `DocumentManager.handle_existing_document` declares `fetched_at: str`
    (`document_manager.py:54`) and never uses it; the body reads only `url`,
    `existing_doc_id`, `force`, `etag`, and `last_modified`.
  - `handle_existing_document` takes `is_file_url: Callable[[str], bool]`
    (`document_manager.py:55`) as an injected predicate, and its only production caller passes
    an inline lambda `lambda u: u.startswith("file://")`
    (`scripts/rag/ingestion/document_persistence.py:74`).
  - `DocumentStore` stores `self._db` (`document_persistence.py:29`) and never reads it: both
    of its methods take an explicit `db: SQLiteHelper` argument
    (`document_persistence.py:38`, `:85`).
- `DocumentManager`'s class docstring still claims it handles "ETag updates"
  (`document_manager.py:40`) although the class performs no freshness write, as its own
  comment at `:105-106` states.

## Reason for Change
- Four projections of one row invite divergence: a change to the freshness columns, or to how a
  `NULL` is interpreted, must be applied in four statements.
- The extra read inside the commit transaction is avoidable work on the write path.
- A `Callable` parameter whose only production argument is an inline lambda is not a
  dependency boundary: it hides which rule ("is this a local file URL") the decision depends on
  and where that rule is defined. See
  `issues/20261214-215048_ingestrev004_file-url-predicate-sites.md` for that rule's other
  copies.
- Inert parameters and fields (`fetched_at`, `self._db`) make the contracts wider than the
  behavior, which is what later readers mistake for a real requirement.

## Implementation Intent
- Introduce one stored-freshness read used by both the skip/replace decision and the freshness
  resolution, returning a typed value (for example a small frozen dataclass with `etag`,
  `last_modified`, `fetched_at`, or `None` when the row does not exist), and reuse it in the two
  branches of `handle_existing_document` and in `ETagManager`.
- Collapse the branch duplication in `document_manager.py:65-107` so the query is written once
  and only the comparison rules (`_is_file_unchanged` vs `_has_validator` equality) differ.
- Decide inside `ETagManager` whether `_is_stale_update` can consume the same read as
  `_stored_freshness` instead of issuing its own.
- Delete the unused `fetched_at` parameter, delete `DocumentStore._db` (or stop passing `db`
  per method and use the stored handle — choose one direction), and replace the injected
  `is_file_url` predicate with a single named rule shared with the other call sites.
- Correct `DocumentManager`'s class docstring so it describes what the class does now.

Keep the decision semantics unchanged: this issue is about who reads the row and what the
signatures say, not about when a document is skipped.

## Target Files or Areas
- `scripts/rag/ingestion/document_manager.py`
- `scripts/rag/ingestion/document_persistence.py`
- `scripts/rag/ingestion/etag_manager.py`
- `scripts/rag/ingestion/transaction_commit.py`
- `tests/rag/ingestion/test_ingestion_freshness.py`

## Required Changes
- One SQL statement (or one shared helper) for reading stored freshness in the ingestion path.
- `handle_existing_document` without the `fetched_at` parameter and without an injected
  `Callable` predicate.
- `DocumentStore` with either the stored handle or the per-call `db` argument, not both.
- `DocumentManager` class docstring that matches the class's actual responsibilities.
- Call-site updates in `document_persistence.py` and `transaction_commit.py`.

## Constraints
- Skip/replace outcomes must stay identical, including the `file://` unchanged-hash skip
  (`document_manager.py:74-88`) and the HTTP validator-equality skip (`:97-103`);
  `docs/21_rag/rag_02_05_ingestion_pipeline-document-manager.md:35` and
  `docs/21_rag/rag_05_06_local-file-re-ingestion.md` describe them.
- `handle_existing_document` must keep returning `(doc_id, skip, replace)` in the same
  meaning order; the 3-tuple semantics themselves are re-examined in
  `issues/20261214-215051_ingestrev007_dead-commit-parameters.md`.
- Do not change the freshness guard rules or exception types (settled by
  `issues/done/20260930-135010_etagexc01_etagmanager-_is_stale_update-exception-type-distinction-unresolved.md`).
- The consolidated read must stay inside `TransactionManager.commit`'s transaction boundary
  where the current reads already are (`transaction_commit.py:59-107`): freshness is judged
  race-consistently there on purpose.
- `scripts/db/` must not be touched: no schema, no new view, no `SQLiteHelper` API change.

## Acceptance Criteria
- Exactly one `SELECT` reading `etag`/`last_modified` exists in `document_manager.py`.
- `ETagManager` reads the stored row at most once per decision call, asserted by a test that
  counts executed statements through the fake DB.
- No ingestion signature declares a parameter or attribute that no caller or body uses
  (`fetched_at` in `handle_existing_document`, `DocumentStore._db`).
- `rg "lambda u: u.startswith" scripts` returns nothing.
- `uv run pytest tests/rag/ingestion -q`, `uv run ruff check`, and `uv run mypy` are clean.

## Testing Expectations
- Keep the freshness matrix in `tests/rag/ingestion/test_ingestion_freshness.py` (file://
  unchanged, file:// changed, HTTP validator match, validator absence, stale incoming) green
  without weakening any assertion.
- Add a statement-count assertion: one `resolve_incoming` call on a stale payload issues one
  freshness read, not two.
- Add or keep a characterization test that pins the three skip/replace outcomes for each of the
  four documented `get_or_create` return shapes (`document_persistence.py:51-55`).

## Documentation Impact
- `docs/21_rag/rag_02_05_ingestion_pipeline-document-manager.md`: state where stored freshness
  is read and that the class performs no freshness write.
- `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md`: the single freshness read
  shared by the decision and the resolution.
- No new documentation files; no config changes.

## Out of Scope
- `ETagManager.update()`'s dead write path — tracked in
  `issues/20261214-215046_ingestrev002_etagmanager-update-unreachable.md`.
- The `file://` predicate copies outside `document_manager.py`/`document_persistence.py` —
  tracked in `issues/20261214-215048_ingestrev004_file-url-predicate-sites.md`.
- `_VALID_LANGS` and the `documents.lang` CHECK relationship — crawler review batch.
- Schema or trigger changes under `scripts/db/`.

## Dependencies
- Sequence after `issues/20261214-215046_ingestrev002_etagmanager-update-unreachable.md` when
  that issue retires `_update_with_freshness`, so this consolidation does not have to cover a
  method that is being deleted.
- Related: `issues/20261214-215048_ingestrev004_file-url-predicate-sites.md` (the shared rule
  this issue stops injecting) and
  `issues/20261214-215051_ingestrev007_dead-commit-parameters.md` (the 3-tuple contract).

## Unresolved Questions
- 不明: should the shared freshness read live in `DocumentManager`, in `ETagManager`, or in a
  small module both import; the three classes are separate concerns today and the issue does not
  decide their ownership.
- 不明: is `DocumentStore` intended to own its connection (drop the per-call `db` parameter), or
  is the per-call parameter deliberate because the store is passed a transaction-scoped handle?
- 不明: is the `is_file_url` parameter kept as an intentional test seam?

## AI Implementation Instruction
Do not change skip/replace outcomes or guard rules. Consolidate the reads first, then delete the
dead parameter, dead field, and injected lambda. Keep every read inside the commit transaction
where it currently sits. Add the statement-count test after the consolidation, not before.

## Traceability
- **Workflow phase**: `python-code-review` (scripts/rag/ingestion ingester review) → `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-215047
- **Related target files**: `scripts/rag/ingestion/document_manager.py`, `scripts/rag/ingestion/document_persistence.py`, `scripts/rag/ingestion/etag_manager.py`, `scripts/rag/ingestion/transaction_commit.py`, `tests/rag/ingestion/test_ingestion_freshness.py`
