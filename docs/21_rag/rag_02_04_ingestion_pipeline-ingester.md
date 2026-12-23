---
title: "RagIngester Detail"
area: rag
tags:
  - ingester
  - embedding
  - sqlite
  - etag-manager
  - rag
related:
  - rag_00_document-guide.md
  - rag_01_system_overview.md
  - rag_02_01_ingestion_pipeline-overview.md
  - rag_02_02_ingestion_pipeline-crawler.md
  - rag_02_03_ingestion_pipeline-chunksplitter.md
  - rag_02_07_ingestion_pipeline-utils.md
  - rag_02_05_ingestion_pipeline-document-manager.md
  - rag_02_06_ingestion_pipeline-supporting-components.md
  - rag_05_01-configuration-reference.md
  - adr_02_06_005_rag-source-derived-index-relationships.md
  - db_08_active_databases.md
  - rag_05_04-error-handling-reference.md
---


# RAG Ingestion Pipeline

- System Overview → [rag_01_system_overview.md](rag_01_system_overview.md)
- Configuration → [rag_05_01-configuration-reference.md](rag_05_01-configuration-reference.md)

---

## 4. RagIngester (`scripts/rag/ingestion/ingester.py`)

### 4.1 Class Overview

`RagIngester` reads chunk files, generates embeddings via `embed-llm`, and upserts them into SQLite (`documents` / `chunks` / `chunks_vec`). Processed chunks are moved to `rag-src/registered/`.


`read_chunk_json()` (`scripts/rag/ingestion/pipeline_utils.py`) is the canonical
reader for chunk-stage JSON artifacts. It validates the envelope and rejects a crawl artifact or
an unsupported `schema_version`. `ingest_all` resolves the chunk files through
`select_active_chunk_files()`: only the active generation of each source document (named by its
`{stem}.active` pointer) is ingested, and a stale generation is left in place. The grouping key
(`ChunkGeneration`) has no `chunk_type` and carries `generation_id`, so the text and code chunks
of one generation form one group. Within one `ingest_all` run the grouping
stage, the group check, the embedding step, and the failure-sidecar writer read
each chunk file through one run-scoped read memo (`ChunkReadCache`,
`scripts/rag/ingestion/pipeline_utils.py`), so each file is validated once per
run. A missing required key or invalid field
type raises `ChunkFormatError` — see [rag_05_04-error-handling-reference.md](rag_05_04-error-handling-reference.md)
and the canonical field-contract table in
[rag_02_03_ingestion_pipeline-chunksplitter.md](rag_02_03_ingestion_pipeline-chunksplitter.md).

### 4.2 Detailed Behavior

- **Embedding Input:** The original chunk `content` is embedded as-is; no `passage:` / `query:` prefix is added (`scripts/rag/ingestion/embedding.py`).
- **Vector Encoding:** Uses `struct.pack(f"<{N}f", *values)` → Little-endian float32 BLOB.
- **Parallel Embedding:** Embedding runs in `embed_workers` threads per URL group (`scripts/rag/ingestion/embedding.py`). The thread count is owned by `ChunkFactory` in that module, the only collaborator that receives `embed_workers`; the embedding service does not hold it. Embedding threads perform no DB access; DB writes happen afterwards.
- **WAL Mode:** Uses `PRAGMA journal_mode=WAL` for concurrent read/write safety.
- **Upsert (`--force`):** Deletes `chunks_vec` rows explicitly, then `documents` (rows in `chunks` are removed by `ON DELETE CASCADE`), then re-inserts. The original `chunking_strategy` value from the source file is preserved.

### 4.2.1 Immutable Deletion Order

The following deletion order is a design invariant and must be maintained in all code paths that delete document records.

``` text
chunks_vec (explicitly deleted) → documents (deleting documents triggers cascading deletion of chunks via ON DELETE CASCADE)
```

**Reason:** `chunks_vec` is a `sqlite-vec` virtual table and does not have a foreign key constraint pointing to `chunks`. Therefore, only `chunks_vec` requires explicit deletion; no explicit `DELETE` statement exists for `chunks` itself (it relies on the `CASCADE` from deleting `documents`). The `chunks_vec_ad` trigger on `chunks` also deletes the matching `chunks_vec` row, including on that cascade, but only as a backstop; the explicit deletion remains the invariant.

1. Explicitly delete rows in `chunks_vec` corresponding to the document's `chunk_ids`.
2. Delete the row in `documents` (`ON DELETE CASCADE` cascades the deletion to `chunks`, which fires the `chunks_ad` (FTS5 sync) and `chunks_vec_ad` (vector backstop) triggers).

**Affected Code Paths:**
- `DocumentManager.delete_existing_document()` (`scripts/rag/ingestion/document_manager.py`) — ingestion pipeline path. Internally calls shared helper `delete_document_chain()`.
- `DocumentManager.delete_document(url)` (`scripts/mcp_servers/rag_pipeline/document_manager.py`) — MCP tool (`rag_delete_document`) path. Calls the same shared helper.
- `delete_document_chain()` is the single implementation of this deletion order: neither `delete_existing_document()` nor the MCP `delete_document()` issues its own `DELETE` statements, so both paths enforce the order identically (see [ADR-005](../10_adr/adr_02_06_005_rag-source-derived-index-relationships.md) for details).
- **Idempotency:** If the URL already exists in `documents`, this storage-layer path skips processing. Whether a changed source is re-ingested is decided earlier by `DocumentManager` through the ETag / Last-Modified (or content hash) comparison described in `rag_02_05`; a changed source reaches this path only after the stale document has been replaced. However, due to the freshness guard described below, `etag`/`last_modified` may still be updated. When skipped, `chunking_strategy` is NOT updated.
- **Freshness Guard for Skip Path:** Compares the input `fetched_at` (from the chunk payload) with the stored `documents.fetched_at`. If the input is older, the update is skipped (ensures newer crawls take precedence over older ones overwriting metadata). `fetched_at` is always provided by callers; there is no fallback path for missing timestamps. For the full set of edge cases (invalid timestamps, equal timestamps, missing stored timestamp) and error conditions, see [rag_02_06_ingestion_pipeline-supporting-components.md section 4.9.1](rag_02_06_ingestion_pipeline-supporting-components.md#491-freshness-comparison-edge-cases-and-error-handling).
- **Embedding Failure Tracking:** `n_embed_failed` counts failures specific to embedding, separate from parsing/DB errors.

### 4.3 CLI Arguments

Run `uv run python scripts/rag/ingestion/ingester.py --help` for the current argument
list.

### 4.4 Embedding API

``` http
POST {embed_url}   # configured in config/ingester.toml
Content-Type: application/json

{"content": "{text}"}
```

Response: either the object `{"embedding": [float, ...]}` or a list of exactly one such object whose `embedding` is a flat vector or holds exactly one inner vector (the endpoint returned `[{"index": 0, "embedding": [[float, ...]]}]` when last probed on 2026-12-21); any other shape is a failed attempt. The vector length must equal the fixed code-level dimension constant (see below), and every element must be a finite number (a boolean, string, or null is rejected) within the float32 range. The element rules are the shared contract in `scripts/shared/vector_validation.py`; a response that breaks them is retried and ends as `embedding_failed`. A chunk whose content is whitespace-only never reaches the endpoint: it is reported as a validation failure with no request attempted, while an exhausted retry stays an embedding failure

- Embedding dimension: fixed code-level constant returned by
  `scripts/shared/vector_validation.py::get_embedding_dims()`, not a
  `config/ingester.toml` key.

### 4.5 Database Updates

Current DB schema definition → [rag.sqlite schema](../41_db/db_08_active_databases.md)

### 4.6 Error Handling

See `scripts/rag/ingestion/ingester.py` for the exact raise/catch sites covering:
embedding API retry, per-chunk embedding retry-limit handling, invalid `lang` value,
`chunks_vec` deletion-order and embedding-dimension checks,
`IngestUrlResult.validation_failure()` (artifact validation failure — the whole URL's
chunk group fails and is routed to `failed/`, with a `.error.json` file naming the failure
reason — group signature mismatch or parse failure — written for every file the group
routes, with keys taken from the payload present only when the payload is readable, and
is not counted toward `n_embed_failed`), chunk files rejected during grouping reach
`failed/` the same way, and the per-file routing result for every move attempt.
`FileRouter.route()` returns one result per attempted file with its source, destination,
failure reason, sidecar-write outcome, and one of the statuses `moved`, `failed`, `skipped_conflict`, or
`db_committed_routing_pending`; `shutil.move` stays the mechanism, and
`db_committed_routing_pending` marks a file whose transaction committed before its move
failed, so the file is still pending routing while its rows are already in the DB. A
stale-aborted group's chunk files, conversely, still route to `registered/` with status
`moved` while the group reports a plain skip, so a `moved` journal entry is not by itself
evidence that chunks were inserted for that generation. When the
`.error.json` write fails for a failed file, the failure text is on that file's result, the
file still moves, routing continues, and the process exit status is unchanged.

Each move attempt appends one line to the append-only `journal.jsonl` under `rag-src/`;
the field names are the ones `scripts/rag/ingestion/file_routing.py` writes, and a journal
write failure is logged without stopping routing. When the sidecar write for a failed file
failed, the line also carries the sidecar-write failure text; the field is absent when no
write failed. An attempt already recorded as `moved` is
not re-attempted, so a retried run reports the recorded status without appending a new line
and finishes routing without duplicate DB rows. The journal is read once per run: the run's
first routing decision loads the recorded moves, and moves recorded during the run are
honored without a re-read. A line that cannot be parsed is skipped and reported with one
warning for that load, and routing proceeds on the lines that parsed. The journal is never
deleted by the pipeline code and has no automated retention; an operator may truncate or
archive it only when `chunk/` holds no file an earlier run reported as moved, normally
after a run that left `chunk/` empty, and edits belong between runs.

Destination conflict rule: when the destination name already exists the existing file is
kept, the attempt is recorded as `skipped_conflict`, and the incoming file stays where it is.
A conflict is not a failed move, so it does not change the process exit status
(see [rag_05_02-execution-guide.md](rag_05_02-execution-guide.md)).

Deterministic integrity and validation failures quarantine the whole group in `failed/`:
a wrong-dimension embedding BLOB (zero bytes, a size that is not a multiple of four, or an
unexpected size) is rejected before the transaction (reason `validation_failed`, checked in
`scripts/rag/ingestion/embedding.py` through `validate_embedding_blob()`, with no retry), an out-of-schema
`chunk_type` is rejected at read time (`parse_failed`), and a `sqlite3.IntegrityError`
from `TransactionManager.commit` routes the group to `failed/` (`storage_failed`) with
the transaction rolled back and no partial rows. Every other `sqlite3.Error` (for example
a lock `OperationalError`) is treated as possibly transient: the files stay in `chunk/`
for the next run. Reason values are the `scripts/rag/enums.py`
`IngestionFailureReason` values (`parse_failed`, `validation_failed`,
`embedding_failed`, `storage_failed`, `unexpected_failure`,
`group_validation_failed`, `embedding_partial_failure`). Exception messages are not
reasons: they are recorded in a dedicated `detail` field, present in every
`.error.json` sidecar and in journal lines when the failure carries message text.
URL acceptance is one shared decision: a url passes when it satisfies the shared http/https rule or the
shared local-file rule in the RAG utilities, rather than each stage restating the scheme test.

### 4.7 Logging

- **File:** ingest log file (path set by the logging setup) + stderr
- **Format:** `%(asctime)s %(levelname)s [%(funcName)s] %(message)s`
- Detailed log message formats → `scripts/rag/ingestion/ingester.py`

Detailed ETagManager info → [rag_02_06_ingestion_pipeline-supporting-components.md section 4.9](rag_02_06_ingestion_pipeline-supporting-components.md)
Configuration details → [rag_02_06_ingestion_pipeline-supporting-components.md section 4.10](rag_02_06_ingestion_pipeline-supporting-components.md)

### 4.8 Module-Size Sweep Record

The ingestrev012 review swept `scripts/rag/ingestion` for small modules that split one concern across two files with a one-way import. Two merges landed:

- `ChunkFactory` moved from the chunk-preparation module into `scripts/rag/ingestion/embedding.py` (6147 B + 3342 B before the merge; 8712 B after): the factory exists to dispatch `EmbeddingService` work in parallel, and the one-statement pass-through wrapper it held was deleted in the move.
- `DocumentStore` moved from the document-persistence module into `scripts/rag/ingestion/document_manager.py` (6339 B + 3235 B before the merge; 9373 B after): the store's decision tuple delegates to `DocumentManager.handle_existing_document()` and neither class decides the registered/skip/replace outcome without the other.

Both merged modules stay far under the existing 32768 B module-size limit (`tools/check_module_size.py`). The sweep recorded measurements only; it proposes no minimum-size threshold.

Rejected merge candidates, each with its reason: the package `__init__.py` marker (90 B; package identity, the `-m rag.ingestion.ingester` entry point and patch targets depend on it); `etag_manager.py` into `document_manager.py` (ETag decision surface versus document lifecycle — the shared freshness read already has one owner, which is the fix); `chunk_grouping.py` into `transaction_commit.py` (pre-commit pure transformation versus the transaction boundary); `pipeline_utils.py` (chunk-generation vocabulary under separate review; a validation owner several freshness fixes depend on staying stable); and the crawler allocation's small pair `content_extractor.py` + `language_resolver.py` (measured and judged in the crawler batch, not here).

---

## Keywords

- ingester
- embedding
- sqlite
- rag
