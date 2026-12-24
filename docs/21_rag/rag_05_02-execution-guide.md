---
title: "Execution Guide"
area: rag
tags:
  - rag
  - configuration
related:
  - rag_00_document-guide.md
  - rag_05_01-configuration-reference.md
  - rag_02_01_ingestion_pipeline-overview.md
---


# Execution Guide

## Prerequisites

```bash
# Ensure embed-llm is running
curl -s http://127.0.0.1:<PORT>/health

# Verify configuration files exist (defines rag_src_dir)
ls -la config/crawler.toml config/chunk_splitter.toml config/ingester.toml
```

## Step 1: Crawling

```bash
# Crawl all URLs specified in crawler.toml
uv run python scripts/rag/ingestion/crawler.py

# Crawl a single URL
uv run python scripts/rag/ingestion/crawler.py --url "https://example.com/" --lang en
```

## Step 2: Chunk Splitting

```bash
# Split sources without a complete active generation (ingested ones in registered/ are skipped)
uv run python scripts/rag/ingestion/chunk_splitter.py

# Regenerate existing chunks
uv run python scripts/rag/ingestion/chunk_splitter.py --force
```

> **Exit status:** A non-zero exit code from `chunk_splitter.py` means one or more source files failed (including an unreadable or invalid crawl JSON); `run_all()` exposes the `processed`/`skipped`/`failed` aggregate and each failure maps to an `IngestionFailureReason` (see [rag_05_04-error-handling-reference.md](rag_05_04-error-handling-reference.md)). Because the stages run as separate commands, a non-zero chunk-stage exit does **not** stop `Step 3` from running: the ingester processes whatever chunks were produced and does not auto-abort, so inspect the exit code and the logged `ERROR` before proceeding. `Step 3` reports its own run-level status with the same `0`/`1` convention described in [rag_05_04-error-handling-reference.md](rag_05_04-error-handling-reference.md): it returns `0` only when every group succeeded, the verification state is verified, and no move failed, and `1` otherwise — a rejected group, unavailable or failed verification, a confirmed inconsistency, or a routing failure each return `1`, including a run that processes nothing. A run that processes nothing cannot verify anything, so it reports `1` rather than a success. The failed-verification and confirmed-inconsistency cases share `1`; the distinction stays observable in the run summary and the log. A move failure appears in the run result and in `journal.jsonl` under `rag-src/` (see [rag_02_04_ingestion_pipeline-ingester.md](rag_02_04_ingestion_pipeline-ingester.md)), and a retried run completes the routing for those files without duplicate DB rows.

## Step 3: Embedding and Storage

```bash
# Embed and save to DB
uv run python scripts/rag/ingestion/ingester.py

# Force re-registration
uv run python scripts/rag/ingestion/ingester.py --force
```

### `--force` Behavior

- `crawler.py`: Not applicable (idempotent).
- `chunk_splitter.py`: Re-chunks every source; use it to regenerate `chunk/` for ingested sources, because a run without `--force` skips them. A rebuild of identical content that is already the active generation writes nothing; otherwise the new generation becomes the active one.
- `ingester.py`: Deletes `chunks_vec` rows and then the `documents` row (rows in `chunks` are removed by `ON DELETE CASCADE`) for the target URL, then re-inserts them.

### RAG Consistency Check (`db/rag_consistency.py`)

The check is implemented by `check_rag_consistency` in `scripts/db/rag_consistency.py`. Use it to detect trigger-based synchronization failures or orphaned records. Run this after bulk ingestion, after a forced re-registration, or during diagnostics.

**CLI:** `/session rag-consistency` runs the same check from the REPL and displays issues.

**Post-Ingestion Warning:** After `ingest_all()` completes, `ingester.py` runs a non-blocking consistency check via `DocumentManager.check_consistency()` (`scripts/rag/ingestion/document_manager.py`). Warnings are logged, but the ingestion process itself is not interrupted. If the check fails with `sqlite3.OperationalError`, `sqlite3.DatabaseError`, or `ValueError`, it returns `None` and the exception is not re-raised.

**Notes:**
- `fts` is read from `chunks_fts_docsize` (FTS5 shadow table), not `chunks_fts`. This provides an accurate count of FTS5 indexed documents without depending on joins with the backing table.
- `orphan_vec_count > 0` means `chunks_vec` holds rows with no matching `chunks` row (the `chunks_vec_ad` trigger normally removes them). `/session rag-prune-vec` removes all such rows; it takes no URL argument.
- This function is read-only and does not repair inconsistencies.
- Performance: The `NOT IN` subquery for orphan detection is O(vec × chunks). For large datasets, run this during maintenance windows.

### Additional Options for `crawler.py`

- `--targets-file PATH`: Specifies a TOML file in the `[[url, lang], ...]` format, overriding the `target_urls` in the configuration file (`config/crawler.toml`). Cannot be used with `--url` (exits with `parser.error`).

---


## Keywords

- configuration
