# The `file://` scheme rule is re-implemented at five ingestion sites with no shared definition

## Priority
Medium

## Summary
There is no named helper for "this URL is a local file URL". Every stage that needs the rule
writes its own `startswith("file://")`, and one of them injects that inline lambda as a
parameter into another class. Define the scheme rule once, with its scheme literal and its path
extraction, and make the ingestion sites use it.

## Background
The URL vocabulary of the RAG side lives in `scripts/rag/utils.py`: `validate_url`
(`scripts/rag/utils.py:171-174`) returns True only for `http`/`https` with a non-empty netloc.
Local-file ingestion was added on top of that rule, so every consumer of a URL must restate the
exception. `docs/21_rag/rag_05_06_local-file-re-ingestion.md` documents the behavior, and
`docs/21_rag/rag_02_05_ingestion_pipeline-document-manager.md:35` documents the `file://`
hash comparison that depends on it.

Verified 2026-12-14, the rule appears as a literal in these production sites:

- `scripts/rag/ingestion/chunk_grouping.py:102` — `if not validate_url(url) and not
  url.startswith("file://")`, with the comment at `:101` ("Accept file:// URLs from local file
  ingestion in addition to http/https").
- `scripts/rag/ingestion/document_persistence.py:74` — `lambda u: u.startswith("file://")`
  passed as the `is_file_url` argument of `DocumentManager.handle_existing_document`
  (`scripts/rag/ingestion/document_manager.py:55,67`).
- `scripts/rag/ingestion/transaction_commit.py:68` — `and not url.startswith("file://")` (skip
  the stale-replace guard for local files).
- `scripts/rag/ingestion/transaction_commit.py:81` — `if not (url.startswith("file://") or
  force)` (local files always write incoming metadata).
- `scripts/rag/ingestion/ingester.py:99` — `src_type = "file" if url.startswith("file://")
  else "http"` (log field selection).
- `scripts/rag/ingestion/crawler.py:138-139` — dispatch and prefix stripping
  (`Path(url[len("file://") :])`), and the producer side `scripts/rag/ingestion/crawl_persister.py:82`
  (`url = f"file://{path.resolve()}"`).

No `is_file_url` function exists anywhere in the repository: the name occurs only as the
parameter of `handle_existing_document`.

## Problem
- Five ingestion sites, plus the crawler's two, independently encode one scheme rule. A change
  (for example accepting `file:` without slashes, or rejecting `file://` URLs with an empty
  path) has to be found and repeated in each.
- The predicate is passed across a class boundary as an anonymous lambda, so the dependency of
  the skip/replace decision on the scheme rule is invisible in the signature
  (`document_manager.py:55`).
- The literal is doing double duty as a scheme test and as a path extractor
  (`crawler.py:139` slices the literal's length), which are two different operations.
- Assumption, not yet verified as reachable in production: a URL that is exactly `file://`
  passes every `startswith` test and yields an empty path after slicing, so the ingestion path
  would treat it as a local file with no path. The current code has no place where a shared rule
  could state the rejection.

## Reason for Change
- Single-source rule: the query side already consolidates its URL rule in `rag/utils.py`, and
  the ingestion side restates it five times.
- The same duplication class was already filed for the RAG pipeline's config and stage-name
  vocabulary (`issues/20261214-204007_piprev007_single-source-rrf-k.md`,
  `issues/20261214-204010_piprev010_stage-name-vocabulary-mix.md`).
- Making the rule named and testable is also the precondition for the freshness consolidation in
  `issues/20261214-215047_ingestrev003_freshness-query-duplication.md`, which currently has to
  carry the injected predicate.

## Implementation Intent
- Option A (preferred shape to evaluate): add a named local-file URL rule to `scripts/rag/utils.py`,
  next to `validate_url`, as a pair of small functions: one predicate and one that returns the
  local path (or `None`). `rag/utils.py` already owns the `http`/`https` half of the vocabulary,
  so both halves stay in one module.
- Option B: keep a module-private constant (the scheme literal) in the ingestion package and a
  single predicate there, if the query-side module is not the agreed owner.
- Replace all five ingestion literals with the named rule, and pass the rule as a dependency
  only if a real seam is needed; otherwise call it directly.
- Keep `validate_url`'s semantics unchanged: it is the http/https validator, and the new rule is
  a separate question.
- Decide explicitly whether an empty-path `file://` URL is rejected, and put that decision in the
  one rule plus a test.

## Target Files or Areas
- `scripts/rag/utils.py` (Option A) or `scripts/rag/ingestion/` package-local helper (Option B)
- `scripts/rag/ingestion/chunk_grouping.py`
- `scripts/rag/ingestion/document_manager.py`
- `scripts/rag/ingestion/document_persistence.py`
- `scripts/rag/ingestion/transaction_commit.py`
- `scripts/rag/ingestion/ingester.py`
- `scripts/rag/ingestion/crawler.py` and `scripts/rag/ingestion/crawl_persister.py` (reference;
  owned by the crawler review batch)

## Required Changes
- One named predicate and one named path extractor for local-file URLs, with the scheme literal
  written once.
- All five ingestion call sites use them; the inline lambda at `document_persistence.py:74`
  disappears together with the `is_file_url` parameter.
- `crawler.py:139`'s manual prefix slice replaced by the shared path extractor.
- One documented decision about `file://` URLs with an empty or invalid path.

## Constraints
- `validate_url`'s behavior and its existing tests (`tests/rag/test_rag_utils.py`) must not
  change.
- Stored values must not change: `documents.url` keeps holding the full `file://...` string as
  produced by `crawl_persister.py:82`.
- The log field selection at `ingester.py:99` must keep producing `source_type` values `file`
  and `http`, which the logging contract in `docs/21_rag/rag_05_03-logging.md` depends on.
- The crawler files are listed for reference only; changing them requires the crawler review
  batch's approval because that review owns their scope.
- No `scripts/shared/` change is proposed; if the rule is moved there instead, that is a layer
  change that needs explicit approval before implementation.

## Acceptance Criteria
- `rg "startswith\\(\"file://" scripts` returns no production hit.
- The scheme literal occurs exactly once in the production tree.
- No signature takes a URL predicate as a callable argument.
- A test asserts the chosen behavior for `file://`, `file:///path`, and a non-local scheme.
- `uv run pytest tests/rag -q` passes with the existing local-file re-ingestion tests green.

## Testing Expectations
- Unit tests for the new rule: `file:///abs/path`, `file://` (empty path), `file://host/path`,
  `http://host/path`, and a relative path.
- Keep `tests/rag/ingestion/test_ingestion_freshness.py` local-file cases and
  `tests/rag/ingestion/test_crawler_targets_file.py` green.
- Regression: a `file://` document that was re-ingested unchanged still skips
  (`document_manager.py:74-88`) after the refactor.

## Documentation Impact
- `docs/21_rag/rag_05_06_local-file-re-ingestion.md`: name the single rule the pipeline uses and
  record the empty-path decision.
- `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`: one line stating the ingestion path
  asks one shared URL rule instead of restating the scheme.
- If the empty-path case is rejected, add it to the invalid-input wording of the same document
  rather than to a new file.

## Out of Scope
- Accepting other schemes (`file:` without slashes, Windows paths, `s3://`).
- The lang whitelist and user-agent literals, which are separate duplicated vocabularies owned by
  the crawler review batch.
- `DocumentManager`'s duplicated freshness reads — tracked in
  `issues/20261214-215047_ingestrev003_freshness-query-duplication.md`.
- Crawler dispatch behavior in `crawler.py` beyond replacing the prefix test and slice.

## Dependencies
- Pairs with `issues/20261214-215047_ingestrev003_freshness-query-duplication.md`: the injected
  predicate is removed by one of the two, not by both.
- Depends on the crawler review batch for the `crawler.py` and `crawl_persister.py` call sites.
- No dependency on `scripts/db/`, `scripts/shared/`, or `scripts/mcp_servers/` changes.

## Unresolved Questions
- 不明: which module owns the rule — `scripts/rag/utils.py`, a `scripts/rag/ingestion/` helper, or
  `scripts/shared/` (the last option crosses the import-layer boundary and needs approval).
- 不明: is a `file://` URL with an empty path currently accepted by design anywhere, or is the
  empty-path case a defect to reject? Not verifiable from the current source.
- 不明: is the `is_file_url` callable parameter kept as an intentional test seam after the shared
  rule exists?

## AI Implementation Instruction
Introduce the rule first, then replace the five ingestion literals; do not change any decision
logic while doing so. Do not modify `validate_url`. Leave the crawler call sites to the crawler
batch unless the user explicitly approves touching them here.

## Traceability
- **Workflow phase**: `python-code-review` (scripts/rag/ingestion ingester review) → `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-215048
- **Related target files**: `scripts/rag/utils.py`, `scripts/rag/ingestion/chunk_grouping.py`, `scripts/rag/ingestion/document_manager.py`, `scripts/rag/ingestion/document_persistence.py`, `scripts/rag/ingestion/transaction_commit.py`, `scripts/rag/ingestion/ingester.py`
