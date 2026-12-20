# Decide whether db.store_impl and its storage protocols stay

## Priority
Medium

## Summary

`scripts/db/store_impl.py`'s `SQLiteDocumentStore` and `SQLiteVectorStore`, and the `DocumentStore`/`VectorStore` protocols they implement, have no consumer outside `scripts/db` itself — only the package re-export and their own tests — while RAG ingestion maintains a second, live `DocumentStore` for the same `documents`/`chunks` responsibility.

## Background

`rg "db\.store_impl"` across `scripts/` and `tests/` matches only `scripts/db/__init__.py` (re-export); `rg "SQLiteVectorStore|SQLiteDocumentStore"` matches only `scripts/db/store_impl.py` (166 lines) and `tests/db/test_db_store_impl.py` (817 lines). Production imports from `db.store_protocols` are limited to the embedding helpers `get_embedding_dims` and `validate_embedding_blob` (`scripts/agent/memory/mapper.py`, `scripts/agent/memory/embedding_client.py`, `scripts/agent/factory.py`, `scripts/rag/llm_client.py`, `scripts/rag/ingestion/embedding.py`); no production or test site imports the `DocumentStore` or `VectorStore` protocols as contracts. Meanwhile `scripts/rag/ingestion/document_manager.py` defines its own `DocumentStore` class, constructed per-ingest in `scripts/rag/ingestion/ingester.py` and used by `scripts/rag/ingestion/transaction_commit.py`, which performs the real documents/chunks writes and FTS/vector maintenance for the RAG pipeline. `store_protocols.chunk_insert` carries the note "Field set matches the chunk INSERT of the RAG ingestion transaction commit ... keep the two in sync" — a manual obligation with no automated check. `docs/41_db/db_04` section 1a states the import rule "Contracts and helpers come from `db.store_protocols`; SQLite implementations come from `db.store_impl`" and `docs/41_db/db_01` section 3 repeats it. The unused `SQLiteDocumentStore.doc_delete` additionally relies on `ON DELETE CASCADE` behavior, which only a `write_mode=True` open enables (`PRAGMA foreign_keys=ON`), so even its test-guarded behavior is mode-dependent.

## Problem

Two parallel storage surfaces for one responsibility are maintained: 166 implementation lines plus an 817-line test file guarding a class nothing in production constructs, and a standing drift risk against the live RAG write path that the docstring note asks humans to police. For a memo whose scope is refactoring considerations for the DB layer, this is the package's main candidate.

## Reason for Change

`docs/41_db/db_04` section 1a records that the `db/store.py` re-export facade was deleted on 2026-11-07 and must not be reintroduced; the split that removed the facade left `store_impl.py` in place, and the subsequent RAG ingestion work built its own store instead of consuming it. The package now carries a contract surface with no recorded consumer.

## Implementation Intent

Make the ownership decision explicit and record it. If `store_impl.py` is a reserved surface for a planned consumer, name that consumer in `db_04` and replace the "keep the two in sync" note with a test that compares the chunk-INSERT field sets of `store_protocols.chunk_insert` and `scripts/rag/ingestion/transaction_commit.py`. If it is residue of the facade split, delete `scripts/db/store_impl.py`, the `DocumentStore`/`VectorStore` protocol bodies from `store_protocols.py` (keeping the embedding helpers, which are widely used), `tests/db/test_db_store_impl.py`, the `scripts/db/__init__.py` re-exports and `__all__` entries, and the import-rule rows in `db_01` and `db_04`.

## Target Files or Areas

- `scripts/db/store_impl.py`
- `scripts/db/store_protocols.py` (`DocumentStore`, `VectorStore`, `chunk_insert` note)
- `scripts/db/__init__.py` (re-exports and `__all__`)
- `tests/db/test_db_store_impl.py`
- `docs/41_db/db_01_architecture_and_schema-overview-and-config.md`, `docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md`
- `scripts/rag/ingestion/transaction_commit.py` (only under the field-set-test route)

## Required Changes

- Either a named consumer plus a field-set drift test, or the deletion list above with the docs rows updated to the remaining import rule (contracts and helpers from `db.store_protocols`).
- No import-rule text continues to direct callers to a module with no consumers.

## Constraints

- The embedding helpers (`get_embedding_dims`, `get_embedding_bytes`, `validate_embedding_blob`) and the `shared/vector_validation` contract they delegate to are heavily consumed and stay either way.
- `scripts/rag/ingestion/document_manager.py`'s `DocumentStore` is the live path and is not changed by this issue.
- `db` must not import `rag` (kept `lint-imports` contract), so a field-set test lives under `tests/`, not in the db layer.
- `issues/20261221-055133_dbrev005_store-protocols-stale-docstring.md` (the stale `store_protocols.py` docstring line) resolves under both routes.

## Acceptance Criteria

- `rg "SQLiteDocumentStore|SQLiteVectorStore|db\.store_impl"` yields either production call sites or nothing at all.
- Under the keep route: a test fails when the two chunk-INSERT field sets diverge.

## Testing Expectations

Targeted pytest on `tests/db/`; `PYTHONPATH=scripts uv run lint-imports` once if the import-rule surface changes. No full-suite run.

## Documentation Impact

`db_01` section 3 and `db_04` section 1a import-boundary text.

## Out of Scope

- The RAG ingestion store's own design.
- `issues/20261221-055133_dbrev005_store-protocols-stale-docstring.md`'s docstring line, tracked separately.
- The `scripts/db/__init__.py` public-API contract tests beyond the removed names.

## Dependencies

- `implementations/done/20261107-091221_01_scripts_db_store.py.md` (landed) — the facade deletion whose split left this surface.
- `plans/done/20261207-065349_ragrem009_rag-embedding-validation.md` (landed) — moved the embedding contract to `shared/vector_validation`, which is the part of `store_protocols` that stays.
- `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` — this is a deletion decision, not a sub-2 KB merge: no module in `scripts/db` is under 2 KB, so ADR-019's candidate rule does not apply (its governed trees are `scripts/agent` and `scripts/mcp_servers`; even as analogy no row would match).

## Unresolved Questions

- Is `db.store_impl` a reserved contract surface for a future consumer or residue of the 2026-11-07 facade split (`Needs confirmation`, owner decision)? The answer selects delete-versus-keep and decides whether `db_04` section 1a's implementation import rule survives.

## AI Implementation Instruction

Do not start with deletion: obtain the keep-or-remove decision first, then execute exactly one route.

## Traceability

- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-055132
- **Related target files**: `scripts/db/store_impl.py`, `scripts/db/store_protocols.py`
