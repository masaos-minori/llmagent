# The commit contract duplicates the document decision and carries values no caller can observe

## Priority
Medium

## Summary
`TransactionManager.commit` re-decides what `DocumentStore.get_or_create` already decided, states
that its return value has the "same contract" as that method while its positions mean different
things, never returns the third position as `True`, and takes a `prepared_paths` argument it never
reads. The pair of APIs should be restated so each decision has one owner and each returned or
accepted value is observable by a caller.

## Background
The ingestion path asks two collaborators about the same document, in that order:

1. `scripts/rag/ingestion/document_persistence.py:36-81` - `DocumentStore.get_or_create(db, url,
   title, lang, force, ...)` looks up `SELECT doc_id FROM documents WHERE url = ?` (`:61-64`),
   delegates to `DocumentManager.handle_existing_document` (`:67-75`), and returns one of four
   shapes documented at `:51-55`: `(None, False, False)` "not registered yet (the caller inserts
   it)", `(None, True, False)` "registered and no re-ingestion is needed", `(doc_id, False, True)`
   "must be replaced", `(doc_id, False, False)` "reused as-is".
2. `scripts/rag/ingestion/transaction_commit.py:39-107` - `TransactionManager.commit(..., doc_id,
   ..., replace, ...)` opens `BEGIN IMMEDIATE` (`:59`) and re-tests the decision with
   `if doc_id is None or replace:` (`:61`): delete the old row (`:76`), insert a new one
   (`:85-94`), and rewrite each `PreparedChunk.doc_id` with the new row id
   (`dataclasses_replace`, `:98-101`).

Both are driven from `scripts/rag/ingestion/ingester.py:385-425`: the caller keeps the values it
already had and consumes only the middle position of the commit result (`_, skipped, _ =
commit_result`, `:434`). `commit_url_group` (`ingester.py:471-523`) is a thin wrapper that passes
14 arguments through to `commit` and returns its tuple unchanged.

Verified 2026-12-14:

- `commit` returns `(doc_id, True, False)` at `transaction_commit.py:73` (the stale-replace abort)
  and `(doc_id, False, False)` at `:107` (every successful commit). The third position is `False`
  in both returns, so `replace` is an input the result never reflects.
- The docstring at `transaction_commit.py:57` says "Returns (doc_id, skip, replace) - same contract
  as `DocumentStore.get_or_create()`", but the middle position answers a different question in each
  method: in `get_or_create` it means "already registered, nothing to do", in `commit` it means
  "the replace you asked for was aborted as stale".
- `transaction_commit.py:44` declares `prepared_paths: list[Path]`; the name appears nowhere else
  in the file. It is threaded from `ingester.py:416` through `commit_url_group` (`:479`, `:504`).
- `DocumentStore` is named for creating a document but never inserts one: its only `INSERT` is a
  separate method, `insert` (`document_persistence.py:83-101`), which the caller reaches only
  through `commit` (`:85`).
- `get_or_create` declares `chunking_strategy: str = "text"` (`document_persistence.py:46`). The
  only production call site passes the value from the artifact (`ingester.py:393`), and the seven
  test call sites in `tests/rag/ingestion/test_ingestion_freshness.py` (`:173,195,218,239,259`, and
  two more) all omit it, so the `"text"` default is exercised only by tests.
- For a newly registered URL the caller uses `-1` as a placeholder doc id
  (`ingester.py:401`), passes it to `ChunkFactory.prepare` (`:403-406`), and logs it
  (`ingester.py:449-456`, which writes `extra={"doc_id": ...}` through
  `IngestUrlResult.log_ingestion_result`, `:89-108`), while the real row id computed inside the
  transaction (`transaction_commit.py:95-101`) is discarded at `ingester.py:434`. So for every
  newly created document the structured ingestion log records `doc_id=-1`.

## Problem
- One decision, two owners: `get_or_create` decides "replace" and `commit` re-tests it. The second
  test is where the stale guard lives, so the pair is not redundant - but the code does not say
  which method owns which part, and the docstring claims they are interchangeable contracts.
- The claimed shared contract is misleading in a way a caller can be hurt by: a caller that reads
  the third position of `commit`'s result to learn "this document was replaced" always gets False,
  and a caller that reads the middle position of `get_or_create` and `commit` identically confuses
  "already registered" with "aborted because stale".
- A dead parameter (`prepared_paths`) and a test-only default (`chunking_strategy="text"`) keep the
  signatures wider than the behavior, the same class of defect already filed on the query side
  (`issues/20261214-204004_piprev004_drop-unused-rag-vocabulary.md`).
- The `-1` placeholder is invisible in the log: `doc_id=-1` is written for every new document, so
  the ingestion log cannot be joined to the `documents` row it created.

## Reason for Change
- The commit path is the transactional core of ingestion (`transaction_commit.py:6-8` calls itself
  "the single source of truth for commit integrity"); its contract should not be the least clear
  part of the pipeline.
- The 3-tuple is the shape `issues/20261214-215047_ingestrev003_freshness-query-duplication.md`
  must reason about: that issue has to preserve the skip/replace outcomes, and it is easier to
  preserve them when each position has one documented meaning.
- `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md` documents the commit
  transaction's behavior; a contract restatement lands there rather than in code comments.

## Implementation Intent
- Name one owner for each decision: `get_or_create` (or a renamed lookup method) decides
  "registered? skip? replace?"; `commit` executes that decision and owns only the in-transaction
  abort (the stale guard). State it in both docstrings.
- Replace the shared 3-tuple with distinct, honestly named results, or keep the tuple and document
  each position per method. For example: `commit` returning a small result type with
  `doc_id`, `aborted_stale: bool`, and the inserted row count makes both observable values
  explicit and removes the meaningless third position.
- Delete `prepared_paths` from `TransactionManager.commit` and from `commit_url_group`, or make the
  commit actually use it (routing decisions are made in `commit_url_group` after commit success,
  `ingester.py:522`), and state which.
- Make the new row id observable to the caller (return it, or log it inside the transaction
  boundary) so `doc_id=-1` no longer appears in the ingestion log for created documents, or state
  in `docs/21_rag/rag_05_03-logging.md` that `doc_id` is deliberately `-1` before the row exists.
- Decide whether `get_or_create`'s name should change (it never creates) as part of the same
  restatement.

Sequence the rename after the freshness consolidation in
`issues/20261214-215047_ingestrev003_freshness-query-duplication.md`, so only one issue moves the
freshness plumbing.

## Target Files or Areas
- `scripts/rag/ingestion/transaction_commit.py`
- `scripts/rag/ingestion/document_persistence.py`
- `scripts/rag/ingestion/ingester.py` (`ingest_url_group`, `commit_url_group`)
- `tests/rag/ingestion/test_ingestion_freshness.py`, `tests/rag/ingestion/test_rag_ingestion_pipeline.py`
- `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md`

## Required Changes
- Remove `prepared_paths` from `commit` (and from `commit_url_group` if it stays unused), or use it.
- Restate both return contracts in docstrings so no docstring claims a shared meaning the
  implementations do not share.
- Make the commit result's third position meaningful or remove it from the signature.
- Record the created `doc_id` where a caller or the log can see it, or document the `-1` behavior.
- Resolve `chunking_strategy="text"`: keep the default only if a documented caller may omit the
  value, otherwise require it.

## Constraints
- The four documented `get_or_create` return meanings and the skip/replace outcomes must stay
  identical; `docs/21_rag/rag_02_05_ingestion_pipeline-document-manager.md` and
  `docs/21_rag/rag_05_06_local-file-re-ingestion.md` describe them.
- The stale abort must remain inside `BEGIN IMMEDIATE` (`transaction_commit.py:59-73`): the current
  placement is deliberate ("the decision is race-consistent inside this transaction", `:63-65`).
- `sqlite3.IntegrityError` handling (`ingester.py:490-497,514-521`) - route the group to `failed/`
  with `STORAGE_FAILED`, count rolled-back chunks, return `None` - must not change.
- The `PreparedChunk.doc_id` rewrite (`transaction_commit.py:98-100`) must keep producing the real
  row id in `chunks.doc_id`; the `-1` placeholder is a logging question, not a data question.
- No `scripts/db/` schema change; the UNIQUE constraint on `documents.url` (`:74-76` comment) stays
  the reason the delete precedes the insert.

## Acceptance Criteria
- No declared parameter or return position exists that no caller reads or no implementation sets.
- Both docstrings state, per position, what their method returns; no "same contract as" claim
  across methods with different meanings.
- Either the ingestion log no longer records `doc_id=-1` for a created document, or the behavior is
  documented in `docs/21_rag/rag_05_03-logging.md`.
- `uv run pytest tests/rag/ingestion -q`, `uv run ruff check`, and `uv run mypy` are clean.

## Testing Expectations
- Characterization tests that pin all four `get_or_create` shapes and both `commit` outcomes before
  and after the change (same inputs, same outcomes), so the restatement is provably behavior-free.
- Add a test that a created document's `chunks.doc_id` equals the `documents` row id, and that the
  ingestion log's `doc_id` field is either that id or the documented placeholder.
- Mutation check: removing the `or replace` term (`transaction_commit.py:61`) or flipping the stale
  guard must fail existing tests; both are currently caught only indirectly.
- Keep `tests/rag/ingestion/test_rag_ingestion_pipeline.py` mock-based pipeline tests green,
  adapting them to the new return shape.

## Documentation Impact
- `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md`: the commit contract, the
  single owner of each decision, and the abort case.
- `docs/21_rag/rag_02_05_ingestion_pipeline-document-manager.md`: which method decides
  skip/replace and which executes it.
- `docs/21_rag/rag_05_03-logging.md`: the `doc_id` field's meaning on the ingestion path.
- No new documentation files; no config changes.

## Out of Scope
- The freshness read consolidation and the dead `fetched_at` / `self._db` fields - tracked in
  `issues/20261214-215047_ingestrev003_freshness-query-duplication.md`.
- The `file://` predicate copies - tracked in
  `issues/20261214-215048_ingestrev004_file-url-predicate-sites.md`.
- Chunk insert shape (`chunks`, `chunks_vec`) and any `scripts/db/` schema work.
- File routing after commit (`scripts/rag/ingestion/file_routing.py`) beyond keeping its call
  sites working.

## Dependencies
- Sequence after `issues/20261214-215047_ingestrev003_freshness-query-duplication.md`.
- Related to `issues/20261214-215046_ingestrev002_etagmanager-update-unreachable.md`: the stale
  guard `commit` calls is the live `ETagManager` API that issue keeps.
- Related pattern: `issues/20261214-204005_piprev005_unconsumed-repository-api.md` (an API whose
  outputs no caller consumes).

## Unresolved Questions
- 不明: is `commit`'s third return position intended for a future caller that needs to know a
  replace happened, or is it a copy of `get_or_create`'s shape? Not determinable from the source.
- 不明: is `doc_id=-1` in the ingestion log an accepted convention (the row does not exist yet when
  `ChunkFactory` runs) or an oversight? No document states either.
- 不明: should `commit_url_group` remain a public method of `RagIngester`, given its only caller is
  `ingest_url_group` in the same class (`ingester.py:409`)?

## AI Implementation Instruction
Do not change when ingestion skips, replaces, or aborts; change only who owns the statement of that
decision and which values are visible. Keep the stale guard inside the transaction. Delete the dead
parameter only after confirming no test calls `commit` with it as a positional argument. Add the
characterization tests before the signature changes.

## Traceability
- **Workflow phase**: `python-code-review` (scripts/rag/ingestion ingester review) -> `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-215051
- **Related target files**: `scripts/rag/ingestion/transaction_commit.py`, `scripts/rag/ingestion/document_persistence.py`, `scripts/rag/ingestion/ingester.py`, `tests/rag/ingestion/test_ingestion_freshness.py`, `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md`
