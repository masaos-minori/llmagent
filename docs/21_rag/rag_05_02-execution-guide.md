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

> **Exit status:** `chunk_splitter.py` exits non-zero when any source file fails (see [rag_05_04](rag_05_04-error-handling-reference.md#chunk-stage-exit-status)). This does **not** stop `Step 3`, which processes whatever chunks were produced, so inspect the exit code and the logged `ERROR` first. `Step 3` returns `0` only when every group succeeded, the verification state is verified, and no move failed; otherwise `1` (a rejected group, unavailable or failed verification, a confirmed inconsistency, or a routing failure, and also a run that processes nothing). The run summary and log distinguish these cases. A move failure appears in the run result and in `journal.jsonl` under `rag-src/` (see [rag_02_04](rag_02_04_ingestion_pipeline-ingester.md)), and a retried run completes the routing without duplicate DB rows.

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

`check_rag_consistency` (`scripts/db/rag_consistency.py`) detects synchronization failures and orphaned records. Run it after bulk ingestion, after a forced re-registration, or during diagnostics, with `/session rag-consistency`. `ingester.py` also runs it, non-blocking, after `ingest_all()`. Details: [RAG Index Consistency Checks](rag_05_07-rag-index-consistency-checks.md).

### Additional Options for `crawler.py`

- `--targets-file PATH`: Specifies a TOML file in the `[[url, lang], ...]` format, overriding the `target_urls` in the configuration file (`config/crawler.toml`). Cannot be used with `--url` (exits with `parser.error`).

---


## Keywords

- configuration
